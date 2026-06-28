import re
import unittest
from pathlib import Path


class FrontendPolicyMetadataTest(unittest.TestCase):
    def test_tool_results_use_generic_policy_metadata(self):
        app_js = Path("ui_policy_chat/static/js/app.js").read_text()

        self.assertIn("meta.title", app_js)
        self.assertIn("meta.category", app_js)
        self.assertNotRegex(app_js, re.compile(r"do_issue|edition_date|Di[aá]rio|Recife"))


if __name__ == "__main__":
    unittest.main()
