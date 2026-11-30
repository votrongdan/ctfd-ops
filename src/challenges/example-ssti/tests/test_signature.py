import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {name: module}):
        spec.loader.exec_module(module)
    return module


app = load("signature_app", "src/app.py").app
PreviewParser = load("signature_client", "solution/solve.py").PreviewParser


class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post(self, signature):
        return self.client.post("/", data={"signature_text": signature})

    def read_preview(self, signature):
        response = self.post(signature)
        self.assertEqual(response.status_code, 200)
        parser = PreviewParser()
        parser.feed(response.get_data(as_text=True))
        self.assertTrue(parser.parts or signature == "")
        return "".join(parser.parts)

    def test_form_and_empty_submission(self):
        with patch.dict(os.environ, {"FLAG": "instance-only"}):
            form = self.client.get("/")
            self.assertEqual(form.status_code, 200)
            self.assertNotIn(b"instance-only", form.data)
            self.assertEqual(self.read_preview(""), "")

    def test_ordinary_text_and_named_fields(self):
        self.assertEqual(self.read_preview("Thân gửi\n{{display_name}}, {{ department }}"),
                         "Thân gửi\nGuest, Helpdesk")

    def test_only_named_fields_expand(self):
        text = "{{ unknown }} {{ 5 + 4 }} <b>literal</b>"
        self.assertEqual(self.read_preview(text), text)
        self.assertNotIn(b"<b>literal</b>", self.post(text).data)

    def test_instance_stamp_and_single_pass_escaping(self):
        for stamp in ("first-stamp", "<b>{{ department }}</b>"):
            with self.subTest(stamp=stamp), patch.dict(os.environ, {"FLAG": stamp}):
                self.assertEqual(self.read_preview("{{ verification_stamp }}"), stamp)

    def test_missing_stamp_does_not_look_like_success(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(self.post("{{ verification_stamp }}").status_code, 503)
            self.assertEqual(self.read_preview("hello"), "hello")

    def test_large_submission_is_rejected(self):
        self.assertEqual(self.post("x" * 32768).status_code, 413)
