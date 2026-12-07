import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from trialguard import cli


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_home = os.environ.get("TRIALGUARD_HOME")
        os.environ["TRIALGUARD_HOME"] = self.tmp.name

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("TRIALGUARD_HOME", None)
        else:
            os.environ["TRIALGUARD_HOME"] = self.old_home
        self.tmp.cleanup()

    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(args))
        return code, buf.getvalue()

    def add(self, email="a@example.com", start="2026-12-07", months="6"):
        return self.run_cli("add", "--email", email, "--start", start,
                            "--months", months, "--price", "309000")

    def test_add_and_list_json(self):
        code, out = self.add()
        self.assertEqual(code, 0)
        self.assertIn("added", out)
        code, out = self.run_cli("list", "--json")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["email"], "a@example.com")
        self.assertEqual(rows[0]["months"], 6)

    def test_duplicate_is_ignored(self):
        self.add()
        code, out = self.add()
        self.assertEqual(code, 0)
        self.assertIn("already tracked", out)
        _, out = self.run_cli("list", "--json")
        self.assertEqual(len(json.loads(out)), 1)

    def test_check_due_exit_code(self):
        self.add(start="2026-12-07", months="6")
        code, out = self.run_cli("--today", "2027-05-31", "check")
        self.assertEqual(code, 1)
        self.assertIn("REMIND", out)
        code, out = self.run_cli("--today", "2027-05-30", "check")
        self.assertEqual(code, 0)

    def test_cancel_marks_record(self):
        self.add()
        code, out = self.run_cli("cancel", "--email", "a@example.com")
        self.assertEqual(code, 0)
        _, out = self.run_cli("list", "--json")
        self.assertTrue(json.loads(out)[0]["canceled"])
        code, _ = self.run_cli("--today", "2027-05-31", "check")
        self.assertEqual(code, 0)

    def test_remove(self):
        self.add()
        code, out = self.run_cli("remove", "--email", "a@example.com")
        self.assertEqual(code, 0)
        _, out = self.run_cli("list")
        self.assertIn("No trials tracked", out)

    def test_remove_missing(self):
        code, _ = self.run_cli("remove", "--email", "nope@example.com")
        self.assertEqual(code, 2)

    def test_doctor(self):
        code, out = self.run_cli("doctor")
        self.assertEqual(code, 0)
        self.assertIn("store", out)

    def test_export_import(self):
        self.add()
        target = Path(self.tmp.name) / "backup.json"
        code, _ = self.run_cli("export", "--out", str(target))
        self.assertEqual(code, 0)
        self.assertTrue(target.is_file())

        self.run_cli("remove", "--email", "a@example.com")
        code, out = self.run_cli("import", "--file", str(target))
        self.assertEqual(code, 0)
        self.assertIn("imported 1", out)

    def test_invalid_date(self):
        code, out = self.run_cli("add", "--email", "a@example.com",
                                 "--start", "07-12-2026", "--months", "6")
        self.assertEqual(code, 2)
        self.assertIn("[X]", out)

    def test_empty_list_message(self):
        code, out = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No trials tracked", out)


if __name__ == "__main__":
    unittest.main()
