import hashlib
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from queue import Queue

from openai import OpenAI
from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from tqdm import tqdm

from embedder.utils import (
    GenericMetadataParser,
    GenericPdfMeta,
    PdfExtractor,
    TextChunker,
)

_EMBEDDING_MODEL = "text-embedding-3-large"
_EMBEDDING_DIMENSIONS = 3072
_VECTOR_INDEX_NAME = "vector_index"
_VECTOR_INDEX_POLL_INTERVAL = 5
_VECTOR_INDEX_POLL_TIMEOUT = 300
_WHITESPACE_RE = re.compile(r"\s+")
_CHUNK_SIZE = 512
_CHUNK_OVERLAP = 0.2
_MAX_PARALLEL_FILES = 10


class PdfEmbeddingService:
    """Embed PDFs into a single configurable MongoDB Atlas Vector Search collection.

    Uses 512-token chunks with 20% overlap and full metadata. Database name
    and collection name are injected at construction time via Flow state.
    The pipeline is resumable and idempotent: chunk _id is deterministic.
    """

    def __init__(
        self,
        data_dir: str | Path = "data",
        db_name: str = "",
        collection_name: str = "",
        embed_batch_size: int = 32,
    ):
        connection_string = os.getenv("MONGODB_CONNECTION_STRING")
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not connection_string:
            raise ValueError("MONGODB_CONNECTION_STRING env var required")
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY env var required")
        if not db_name:
            raise ValueError("db_name is required")
        if not collection_name:
            raise ValueError("collection_name is required")

        self._data_dir = Path(data_dir)
        self._embed_batch_size = embed_batch_size
        self._mongo_client = MongoClient(connection_string)
        self._db = self._mongo_client[db_name]
        self._openai_client = OpenAI(api_key=openai_api_key)
        self._enriched: Collection = self._db[collection_name]
        self._chunker = TextChunker(chunk_size=_CHUNK_SIZE, overlap=_CHUNK_OVERLAP)

    def call(self) -> dict:
        self._ensure_collection()
        self._ensure_indexes()
        pdf_paths = sorted(self._data_dir.rglob("*.pdf"))
        if not pdf_paths:
            print(f"No PDF files found under '{self._data_dir}'")
            return {"files": 0, "embedded": 0, "skipped": 0}

        embedded, skipped = 0, 0
        slots: Queue = Queue()
        for position in range(_MAX_PARALLEL_FILES):
            slots.put(position)

        with ThreadPoolExecutor(max_workers=_MAX_PARALLEL_FILES) as executor:
            futures = [executor.submit(self._process_pdf, path, slots) for path in pdf_paths]
            for future in as_completed(futures):
                if future.result():
                    embedded += 1
                else:
                    skipped += 1

        print(f"Done. {embedded} embedded/updated, {skipped} skipped, {len(pdf_paths)} total.")
        return {"files": len(pdf_paths), "embedded": embedded, "skipped": skipped}

    def _process_pdf(self, path: Path, slots: "Queue[int]") -> bool:
        extractor = PdfExtractor(path)
        file_md5 = extractor.file_md5()
        file_name = extractor.file_name
        file_path = str(path)
        total_pages = extractor.page_count()
        pdf_meta = GenericMetadataParser(path).parse()

        if self._is_file_complete(file_md5, total_pages):
            tqdm.write(f"Skipping '{file_name}' — already fully embedded")
            return False

        self._delete_stale_versions(file_path, file_md5)
        tqdm.write(
            f"Embedding '{file_name}' ({total_pages} pages) "
            f"[category={pdf_meta.category}]"
        )

        position = slots.get()
        try:
            with tqdm(
                total=total_pages, desc=file_name, unit="page",
                position=position, leave=False,
            ) as pbar:
                for page in extractor.iter_pages():
                    self._process_page(
                        page_number=page.number, page_text=page.text,
                        file_name=file_name, file_path=file_path,
                        file_md5=file_md5, total_pages=total_pages,
                        pdf_meta=pdf_meta,
                    )
                    pbar.update(1)
        finally:
            slots.put(position)
        return True

    def _process_page(
        self,
        page_number: int,
        page_text: str,
        file_name: str,
        file_path: str,
        file_md5: str,
        total_pages: int,
        pdf_meta: GenericPdfMeta,
    ) -> None:
        normalized = _WHITESPACE_RE.sub(" ", page_text).strip()
        if not normalized:
            return
        page_hash = self._page_hash(file_md5, page_number, normalized)
        chunks = self._chunker.chunk_text(page_text)
        if not chunks:
            return
        expected = len(chunks)
        page_filter = {"metadata.page_hash": page_hash}
        existing = self._enriched.count_documents(page_filter)
        if existing == expected:
            return
        if existing:
            self._enriched.delete_many(page_filter)
        embeddings = self._embed_texts(chunks)
        self._enriched.insert_many([
            self._build_document(
                page_hash=page_hash, idx=idx, chunk_text=chunk,
                embedding=emb, file_name=file_name, file_path=file_path,
                file_md5=file_md5, page_number=page_number,
                total_pages=total_pages, expected=expected, pdf_meta=pdf_meta,
            )
            for idx, (chunk, emb) in enumerate(zip(chunks, embeddings))
        ])

    @staticmethod
    def _build_document(
        page_hash: str, idx: int, chunk_text: str, embedding: list[float],
        file_name: str, file_path: str, file_md5: str,
        page_number: int, total_pages: int, expected: int,
        pdf_meta: GenericPdfMeta,
    ) -> dict:
        return {
            "_id": f"{page_hash}:{idx}",
            "text": chunk_text,
            "embedding": list(embedding),
            "metadata": {
                "file_name": file_name,
                "file_path": file_path,
                "file_md5": file_md5,
                "page": page_number,
                "total_pages": total_pages,
                "page_hash": page_hash,
                "chunk_index": idx,
                "page_chunk_count": expected,
                "title": pdf_meta.title,
                "category": pdf_meta.category,
                "source_dir": pdf_meta.source_dir,
            },
        }

    def _is_file_complete(self, file_md5: str, total_pages: int) -> bool:
        pages = self._enriched.distinct("metadata.page", {"metadata.file_md5": file_md5})
        return len(pages) >= total_pages

    def _delete_stale_versions(self, file_path: str, file_md5: str) -> None:
        self._enriched.delete_many({
            "metadata.file_path": file_path,
            "metadata.file_md5": {"$ne": file_md5},
        })

    @staticmethod
    def _page_hash(file_md5: str, page_number: int, normalized_text: str) -> str:
        key = f"{file_md5}:{page_number}:{normalized_text}"
        return hashlib.md5(key.encode("utf-8")).hexdigest()

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        for i in range(0, len(texts), self._embed_batch_size):
            batch = texts[i:i + self._embed_batch_size]
            response = self._openai_client.embeddings.create(
                model=_EMBEDDING_MODEL, input=batch
            )
            embeddings.extend(data.embedding for data in response.data)
        return embeddings

    def _ensure_collection(self) -> None:
        if self._enriched.name not in self._db.list_collection_names():
            self._db.create_collection(self._enriched.name)

    def _ensure_indexes(self) -> None:
        self._enriched.create_index([("metadata.page_hash", ASCENDING)])
        self._enriched.create_index([("metadata.file_md5", ASCENDING)])
        self._enriched.create_index([("metadata.file_path", ASCENDING)])
        self._enriched.create_index([("metadata.page", ASCENDING)])
        self._ensure_vector_index(self._enriched)

    def _list_search_indexes(self, collection: Collection, index_name: str | None = None) -> list[dict]:
        list_search_indexes = getattr(type(collection), "list_search_indexes", None)
        if list_search_indexes is not None:
            if index_name:
                return list(list_search_indexes(collection, index_name))
            return list(list_search_indexes(collection))
        stage = {"$listSearchIndexes": {"name": index_name}} if index_name else {"$listSearchIndexes": {}}
        return list(collection.aggregate([stage]))

    def _ensure_vector_index(self, collection: Collection) -> None:
        existing = {idx["name"] for idx in self._list_search_indexes(collection)}
        if _VECTOR_INDEX_NAME in existing:
            return
        collection.database.command({
            "createSearchIndexes": collection.name,
            "indexes": [{
                "name": _VECTOR_INDEX_NAME,
                "type": "vectorSearch",
                "definition": {"fields": [{
                    "path": "embedding",
                    "type": "vector",
                    "numDimensions": _EMBEDDING_DIMENSIONS,
                    "similarity": "cosine",
                }]},
            }],
        })
        self._wait_for_vector_index(collection)
        print(f"Created vector search index '{_VECTOR_INDEX_NAME}' on '{collection.name}'")

    def _wait_for_vector_index(self, collection: Collection) -> None:
        start = time.time()
        while time.time() - start < _VECTOR_INDEX_POLL_TIMEOUT:
            indexes = self._list_search_indexes(collection, _VECTOR_INDEX_NAME)
            if indexes and indexes[0].get("status") == "READY":
                return
            print(
                f"Waiting for vector search index on '{collection.name}' "
                f"({int(time.time() - start)}s elapsed)..."
            )
            time.sleep(_VECTOR_INDEX_POLL_INTERVAL)
        raise TimeoutError(
            f"Vector search index on '{collection.name}' did not become ready "
            f"within {_VECTOR_INDEX_POLL_TIMEOUT}s"
        )
