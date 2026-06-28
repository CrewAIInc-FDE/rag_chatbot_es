import os
import unittest
from unittest.mock import patch

from policy_rag_chat_flow.config import resolve_vector_store_config


class VectorStoreConfigTest(unittest.TestCase):
    def test_requires_explicit_mongo_target(self):
        with patch.dict(os.environ, {"MONGODB_CONNECTION_STRING": "mongodb://example"}, clear=True):
            with self.assertRaisesRegex(ValueError, "RAG_DB_NAME"):
                resolve_vector_store_config()

    def test_reads_mongo_target_from_env(self):
        with patch.dict(
            os.environ,
            {
                "MONGODB_CONNECTION_STRING": "mongodb://example",
                "RAG_DB_NAME": "webinar",
                "RAG_COLLECTION_NAME": "policies",
            },
            clear=True,
        ):
            config = resolve_vector_store_config()

        self.assertEqual(config.connection_string, "mongodb://example")
        self.assertEqual(config.database_name, "webinar")
        self.assertEqual(config.collection_name, "policies")


if __name__ == "__main__":
    unittest.main()
