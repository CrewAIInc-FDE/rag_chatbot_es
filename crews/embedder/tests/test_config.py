import unittest

from embedder.config import resolve_kickoff_inputs


class ResolveKickoffInputsTest(unittest.TestCase):
    def test_requires_mongo_target(self):
        with self.assertRaisesRegex(ValueError, "EMBEDDER_DB_NAME"):
            resolve_kickoff_inputs(env={})

    def test_env_overrides_mongo_target(self):
        self.assertEqual(
            resolve_kickoff_inputs(
                env={
                    "EMBEDDER_DB_NAME": "custom_db",
                    "EMBEDDER_COLLECTION_NAME": "custom_collection",
                }
            ),
            {
                "data_dir": "data",
                "db_name": "custom_db",
                "collection_name": "custom_collection",
            },
        )

    def test_data_dir_is_not_configurable_via_env(self):
        self.assertEqual(
            resolve_kickoff_inputs(
                env={
                    "EMBEDDER_DATA_DIR": "../custom/pdfs",
                    "EMBEDDER_DB_NAME": "custom_db",
                    "EMBEDDER_COLLECTION_NAME": "custom_collection",
                }
            ),
            {
                "data_dir": "data",
                "db_name": "custom_db",
                "collection_name": "custom_collection",
            },
        )

    def test_explicit_inputs_override_env(self):
        self.assertEqual(
            resolve_kickoff_inputs(
                inputs={"db_name": "manual_db", "collection_name": "manual_collection"},
                env={"EMBEDDER_COLLECTION_NAME": "env_collection"},
            ),
            {
                "data_dir": "data",
                "db_name": "manual_db",
                "collection_name": "manual_collection",
            },
        )


if __name__ == "__main__":
    unittest.main()
