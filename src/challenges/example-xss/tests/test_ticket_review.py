import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


source = Path(__file__).resolve().parents[1] / "src" / "app.py"
spec = importlib.util.spec_from_file_location("ticket_review_app", source)
module = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {spec.name: module}):
    spec.loader.exec_module(module)

ANSWERS = {"line": "3", "fix": "text-content"}


class TicketReviewTests(unittest.TestCase):
    def setUp(self):
        self.client = module.app.test_client()

    def test_ticket_lookup_displays_default_and_escapes_user_text(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<strong>TKT-001</strong>", response.data)
        self.assertIn(b'href="/support"', response.data)

        response = self.client.get("/", query_string={"ticket_id": "<em>TKT & 23</em>"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"&lt;em&gt;TKT &amp; 23&lt;/em&gt;", response.data)
        self.assertNotIn(b"<em>TKT & 23</em>", response.data)

    def test_support_presents_review_without_flag(self):
        with patch.dict(os.environ, {"FLAG": "ticket-fixture"}):
            response = self.client.get("/support")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'name="line"', response.data)
        self.assertIn(b'name="fix"', response.data)
        self.assertNotIn(b"ticket-fixture", response.data)

    def test_incomplete_or_obsolete_submissions_return_bad_request(self):
        with patch.dict(os.environ, {"FLAG": "ticket-fixture"}):
            for fields in ({}, {"fix": "text-content"}, {"line": "3"}, {"url": "https://example.invalid/"}):
                with self.subTest(fields=fields):
                    response = self.client.post("/support", data=fields)
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(b"Choose a line", response.data)
                    self.assertNotIn(b"ticket-fixture", response.data)

    def test_review_checks_both_answers_before_showing_the_flag(self):
        with patch.dict(os.environ, {"FLAG": "ticket-fixture"}):
            for fields in (dict(ANSWERS, line="1"), dict(ANSWERS, fix="trim")):
                with self.subTest(fields=fields):
                    response = self.client.post("/support", data=fields)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(b"literal text", response.data)
                    self.assertNotIn(b"ticket-fixture", response.data)

    def test_accepted_review_displays_this_instance_flag(self):
        for fixture in ("first-ticket-flag", "second-ticket-flag"):
            with self.subTest(fixture=fixture), patch.dict(os.environ, {"FLAG": fixture}):
                response = self.client.post("/support", data=ANSWERS)
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'<code id="instance-flag">{fixture}</code>'.encode(), response.data)
                self.assertTrue(response.cache_control.no_store)

    def test_accepted_review_with_missing_flag_reports_service_error(self):
        with patch.dict(os.environ):
            os.environ.pop("FLAG", None)
            response = self.client.post("/support", data=ANSWERS)
        self.assertEqual(response.status_code, 503)
        self.assertIn(b"instance flag is unavailable", response.data)
        self.assertNotIn(b'id="instance-flag"', response.data)
