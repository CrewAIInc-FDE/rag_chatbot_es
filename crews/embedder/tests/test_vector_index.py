import unittest

from embedder.services.pdf_embedding_service import PdfEmbeddingService


class FakeDatabase:
    def __init__(self):
        self.commands = []

    def command(self, command):
        self.commands.append(command)
        return {"ok": 1}


class FakeCollection:
    name = "policies_rag_enriched"

    def __init__(self):
        self.database = FakeDatabase()
        self.aggregate_calls = 0

    def aggregate(self, pipeline):
        self.aggregate_calls += 1
        if self.aggregate_calls == 1:
            return []
        return [{"name": "vector_index", "status": "READY"}]


class FakePyMongo3Collection(FakeCollection):
    def __getattr__(self, name):
        if name == "list_search_indexes":
            return self
        raise AttributeError(name)

    def __call__(self, *args, **kwargs):
        raise TypeError("'Collection' object is not callable")


class VectorIndexTest(unittest.TestCase):
    def test_ensure_vector_index_uses_atlas_command(self):
        service = PdfEmbeddingService.__new__(PdfEmbeddingService)
        collection = FakeCollection()

        service._ensure_vector_index(collection)

        self.assertEqual(
            collection.database.commands,
            [{
                "createSearchIndexes": "policies_rag_enriched",
                "indexes": [{
                    "name": "vector_index",
                    "type": "vectorSearch",
                    "definition": {
                        "fields": [{
                            "path": "embedding",
                            "type": "vector",
                            "numDimensions": 3072,
                            "similarity": "cosine",
                        }]
                    },
                }],
            }],
        )

    def test_ensure_vector_index_ignores_pymongo3_dynamic_attribute(self):
        service = PdfEmbeddingService.__new__(PdfEmbeddingService)
        collection = FakePyMongo3Collection()

        service._ensure_vector_index(collection)

        self.assertEqual(collection.aggregate_calls, 2)
        self.assertEqual(len(collection.database.commands), 1)


if __name__ == "__main__":
    unittest.main()
