import os
import unittest
from unittest.mock import patch

from embedder import main


class KickoffTest(unittest.TestCase):
    def test_kickoff_passes_resolved_inputs_to_flow(self):
        with patch.dict(
            os.environ,
            {"EMBEDDER_DB_NAME": "webinar", "EMBEDDER_COLLECTION_NAME": "custom_rag"},
            clear=True,
        ):
            with patch.object(main, "load_environment"):
                with patch.object(main, "PdfEmbeddingFlow") as flow_cls:
                    main.kickoff()

        flow_cls.return_value.kickoff.assert_called_once_with(
            inputs={
                "data_dir": "data",
                "db_name": "webinar",
                "collection_name": "custom_rag",
            }
        )


if __name__ == "__main__":
    unittest.main()
