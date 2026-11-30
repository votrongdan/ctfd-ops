import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[name]
    return module


app = load_module("greeting_app", "src/app.py").app
FlagParser = load_module("greeting_solution", "solution/solve.py").FlagParser
ANSWERS = {"source": "query-name", "rendering": "autoescape"}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_greeting_displays_markup_as_text_and_links_to_review(self):
        response = self.client.get("/", query_string={"name": "<b>Mai</b>"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"&lt;b&gt;Mai&lt;/b&gt;", response.data)
        self.assertNotIn(b"<b>Mai</b>", response.data)
        self.assertIn(b'href="/report"', response.data)

    def test_report_shows_archived_template_as_source(self):
        response = self.client.get("/report")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"&lt;p&gt;Hello, {{ name | safe }}!&lt;/p&gt;", response.data)
        self.assertNotIn(b'id="instance-flag"', response.data)

    def test_only_complete_review_gets_flag(self):
        with patch.dict(os.environ, {"FLAG": "test-instance-flag"}):
            for fields in ({}, {"url": "https://invalid.example/"}, {"source": "query-name"},
                           {"rendering": "autoescape"}, dict(ANSWERS, source="template-path"),
                           dict(ANSWERS, rendering="encode-url")):
                with self.subTest(fields=fields):
                    response = self.client.post("/report", data=fields)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(b"Check your review", response.data)
                    self.assertNotIn(b"test-instance-flag", response.data)
                    self.assertNotIn("Set-Cookie", response.headers)

    def test_success_renders_only_this_instances_escaped_flag(self):
        for flag in ("first-instance", "<b>second & third</b>"):
            with self.subTest(flag=flag), patch.dict(os.environ, {"FLAG": flag}):
                response = self.client.post("/report", data=ANSWERS)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.cache_control.no_store)
                self.assertNotIn("Set-Cookie", response.headers)
                self.assertNotIn(b"<b>", response.data)
                result = FlagParser()
                result.feed(response.get_data(as_text=True))
                self.assertEqual("".join(result.parts), flag)

    def test_missing_flag_reports_service_error(self):
        with patch.dict(os.environ, {"FLAG": ""}):
            response = self.client.post("/report", data=ANSWERS)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b'id="instance-flag"', response.data)


if __name__ == "__main__":
    unittest.main()
