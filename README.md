# Policy RAG Chatbot

CrewAI webinar demo for embedding synthetic policy PDFs into MongoDB Atlas Vector Search and chatting over them with a deployed CrewAI Flow.

All PDFs are read recursively from `crews/embedder/data/` and embedded into one
explicit MongoDB collection.

## Requirements

- Python >=3.10, <3.14
- `uv`
- MongoDB Atlas connection string
- OpenAI API key

## Setup

Copy `.env.example` to either `../.env` or `.env` and fill in the values:

```bash
cp .env.example .env
```

```bash
MONGODB_CONNECTION_STRING=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/
OPENAI_API_KEY=sk-...

# Required MongoDB target for ingestion.
EMBEDDER_DB_NAME=webinar_policies
EMBEDDER_COLLECTION_NAME=documents_rag

# Required MongoDB target for the chat flow. Use the same values above
# unless you intentionally query a different collection.
RAG_DB_NAME=webinar_policies
RAG_COLLECTION_NAME=documents_rag
```

Install dependencies:

```bash
uv sync
```

## Usage

Run from the repository root. All PDFs found recursively under
`crews/embedder/data/` are embedded:

```bash
uv run crewai run
```

## MongoDB Target

Set the MongoDB target without editing code. The data folder is fixed:

```bash
EMBEDDER_DB_NAME=webinar_policies \
EMBEDDER_COLLECTION_NAME=documents_rag \
uv run crewai run
```

Direct Python usage still works:

```python
from embedder.main import PdfEmbeddingFlow

PdfEmbeddingFlow().kickoff(inputs={
    "db_name": "webinar_policies",
    "collection_name": "documents_rag",
})
```

## Output Shape

Each chunk is stored as:

```json
{
  "_id": "<page_hash>:<chunk_index>",
  "text": "...",
  "embedding": [0.0],
  "metadata": {
    "file_name": "...",
    "file_path": "...",
    "file_md5": "...",
    "page": 1,
    "total_pages": 3,
    "page_hash": "...",
    "chunk_index": 0,
    "page_chunk_count": 2,
    "title": "politica_garantias",
    "category": "policies",
    "source_dir": "/absolute/path/to/data/policies"
  }
}
```

The Flow creates a MongoDB Atlas vector search index named `vector_index` on the
`embedding` field.

## Implementation Notes

- Embedding model: `text-embedding-3-large`
- Vector dimensions: 3072
- Similarity: cosine
- Chunking: `semchunk` + `tiktoken`, 512 tokens, 20% overlap
- Idempotency: unchanged PDF pages are skipped using deterministic page hashes
