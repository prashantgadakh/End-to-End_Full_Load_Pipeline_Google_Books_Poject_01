"""Offline mock tests: no requests, boto3 dependency, credentials or network needed."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = {"kind": "books#volumes", "totalItems": 1, "items": [
    {"id": "sample-id", "volumeInfo": {"title": "Sample teaching record"}}]}


def module(file, name, dependency, fake):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    obj = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {dependency: fake}):
        spec.loader.exec_module(obj)
    return obj


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.requests = types.ModuleType("requests")
        self.requests.get = MagicMock()
        self.requests.RequestException = type("RequestException", (Exception,), {})
        self.extraction = module("extract.py", "extract_test", "requests", self.requests)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.output = Path(self.directory.name) / "live_books.json"

    def invoke(self, payload=FIXTURE, status=200):
        resp = MagicMock(status_code=status)
        resp.json.return_value = payload
        self.requests.get.return_value = resp
        with patch.dict(os.environ, {"GOOGLE_BOOKS_API_KEY": "test-placeholder"}):
            with patch.object(sys, "argv", ["extract.py", "--output", str(self.output)]):
                self.extraction.main()

    def test_valid_response(self):
        self.invoke()
        self.assertEqual(json.loads(self.output.read_text()), FIXTURE)
        params = self.requests.get.call_args.kwargs["params"]
        self.assertEqual(params["startIndex"], 0)
        self.assertEqual(params["maxResults"], 20)
        self.assertEqual(params["key"], "test-placeholder")

    def test_invalid_preserves_existing_snapshot(self):
        for invalid in ([], {}, {"items":[]}, {"items":[None]}):
            with self.subTest(invalid=invalid):
                self.output.write_text("keep-me")
                with self.assertRaises(SystemExit):
                    self.invoke(invalid)
                self.assertEqual(self.output.read_text(), "keep-me")

    def test_http_failure_preserves_existing_snapshot(self):
        self.output.write_text("keep-me")
        with self.assertRaises(SystemExit):
            self.invoke(status=403)
        self.assertEqual(self.output.read_text(), "keep-me")


class UploadTests(unittest.TestCase):
    def setUp(self):
        boto = types.ModuleType("boto3")
        boto.Session = MagicMock()
        self.s3 = boto.Session.return_value.client.return_value
        self.upload = module("load_s3.py", "upload_test", "boto3", boto)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.file = Path(self.directory.name) / "snapshot.json"

    def invoke(self):
        with patch.object(sys, "argv", ["load_s3.py", "--bucket", "demo-bucket",
                                        "--file", str(self.file)]):
            self.upload.main()

    def test_valid_upload(self):
        self.file.write_text(json.dumps(FIXTURE))
        self.invoke()
        self.s3.upload_file.assert_called_once_with(
            str(self.file), "demo-bucket", "bronze/google_books/books.json",
            ExtraArgs={"ContentType": "application/json"})

    def test_invalid_upload_is_blocked(self):
        for text in ("not JSON", "[]", '{"items":[]}', '{"items":[null]}'):
            with self.subTest(text=text):
                self.file.write_text(text)
                with self.assertRaises(SystemExit):
                    self.invoke()
        self.s3.upload_file.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
