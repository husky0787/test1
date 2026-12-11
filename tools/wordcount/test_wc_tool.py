import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wc_tool import count_text, main

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wc_tool.py")


def run(argv, stdin_text=""):
    out, err = io.StringIO(), io.StringIO()
    code = main(argv, stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


class CountTextTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(count_text(""), {"lines": 0, "words": 0, "chars": 0})

    def test_line_rules(self):
        self.assertEqual(count_text("a\nb")["lines"], 2)
        self.assertEqual(count_text("a\n")["lines"], 1)

    def test_multiline_utf8(self):
        text = "héllo wörld\nこんにちは 世界\n"
        self.assertEqual(count_text(text), {"lines": 2, "words": 4, "chars": len(text)})
        self.assertEqual(len(text), 21)


class CliTest(unittest.TestCase):
    def test_stdin_all_metrics(self):
        self.assertEqual(run([], "hello world\nsecond line\n"), (0, "2 4 24\n", ""))

    def test_dash_reads_stdin(self):
        self.assertEqual(run(["-", "--words"], "a b c"), (0, "3\n", ""))

    def test_empty_stdin(self):
        self.assertEqual(run([], ""), (0, "0 0 0\n", ""))

    def test_file_path_utf8(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as f:
            f.write("ünï cödé\nline two\n")
        self.addCleanup(os.remove, f.name)
        self.assertEqual(run([f.name]), (0, "2 4 18\n", ""))

    def test_individual_flags(self):
        text = "one two\nthree\n"
        self.assertEqual(run(["--lines"], text)[1], "2\n")
        self.assertEqual(run(["--words"], text)[1], "3\n")
        self.assertEqual(run(["--chars"], text)[1], "14\n")
        self.assertEqual(run(["--chars", "--lines"], text)[1], "2 14\n")

    def test_json_all(self):
        code, out, _ = run(["--json"], "hello world\nsecond line\n")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"lines": 2, "words": 4, "chars": 24})
        self.assertEqual(list(json.loads(out)), ["lines", "words", "chars"])

    def test_json_selected(self):
        code, out, _ = run(["--json", "--words"], "a b\n")
        self.assertEqual(json.loads(out), {"words": 2})

    def test_missing_file(self):
        code, out, err = run(["/nonexistent/file.txt"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertTrue(err)

    def test_script_stdin_and_missing_file(self):
        ok = subprocess.run(
            [sys.executable, SCRIPT, "--json"],
            input="hello world\nsecond line\n".encode(),
            capture_output=True,
        )
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout), {"lines": 2, "words": 4, "chars": 24})
        bad = subprocess.run([sys.executable, SCRIPT, "/nonexistent/file.txt"], capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertTrue(bad.stderr)


if __name__ == "__main__":
    unittest.main()
