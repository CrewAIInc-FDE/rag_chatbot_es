import os
import unittest
from unittest.mock import patch

from embedder.services.pdf_embedding_service import PdfEmbeddingService


class PdfEmbeddingServiceTest(unittest.TestCase):
    def test_constructor_requires_explicit_db_name(self):
        with patch.dict(
            os.environ,
            {
                "MONGODB_CONNECTION_STRING": "mongodb://example",
                "OPENAI_API_KEY": "sk-test",
            },
            clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "db_name"):
                PdfEmbeddingService(collection_name="documents")


if __name__ == "__main__":
    unittest.main()
