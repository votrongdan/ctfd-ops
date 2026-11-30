import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import archive
from provision import provision


class ArchiveTest(unittest.TestCase):
    def test_read_only_download(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            filename = "backup_creds.txt"
            fixture = b"harmless test handoff\n"
            (root / filename).write_bytes(fixture)
            (root / "unlisted.txt").write_text("private fixture")
            with patch.object(archive, "ARCHIVE_DIRECTORY", root):
                client = archive.app.test_client()
                self.assertIn(filename.encode(), client.get("/").data)
                with client.get("/" + filename) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.data, fixture)
                    self.assertTrue(response.cache_control.no_store)
                with client.head("/" + filename) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.content_length, len(fixture))
                    self.assertIn(filename, response.headers["Content-Disposition"])
                    self.assertEqual(response.data, b"")

                for path in ["/unlisted.txt", "/static/unlisted.txt", "/unknown"]:
                    self.assertEqual(client.get(path).status_code, 404)
                for method in ["POST", "PUT", "DELETE"]:
                    self.assertEqual(client.open("/" + filename, method=method).status_code, 405)
                (root / filename).unlink()
                self.assertEqual(client.get("/" + filename).status_code, 404)

    @patch("provision.subprocess.run")
    def test_instance_password_matches_account_and_survives_restart(self, change_password):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            passwords = []
            for directory in (first, second):
                handoff = Path(directory, "backup_creds.txt")
                provision(handoff)
                username, password = handoff.read_text().splitlines()
                self.assertEqual(username, "SSH_USER=trinity")
                password = password.removeprefix("SSH_PASS=")
                self.assertTrue(len(password) == 43)
                self.assertTrue(change_password.call_args.kwargs["input"] == f"trinity:{password}\n")
                self.assertEqual(handoff.stat().st_mode & 0o777, 0o440)
                before = handoff.read_bytes()
                provision(handoff)
                self.assertTrue(change_password.call_args.kwargs["input"] == f"trinity:{password}\n")
                self.assertTrue(handoff.read_bytes() == before)
                passwords.append(password)
            self.assertTrue(passwords[0] != passwords[1])

    @patch("provision.subprocess.run", side_effect=RuntimeError("account update failed"))
    def test_failed_account_update_leaves_no_new_handoff(self, change_password):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "account update failed"):
                provision(Path(directory, "backup_creds.txt"))
            self.assertEqual(list(Path(directory).iterdir()), [])
