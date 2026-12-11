import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dedupe import dedupe_lines  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dedupe.py")


def run_cli(args, stdin=b""):
    return subprocess.run(
        [sys.executable, SCRIPT, *args], input=stdin, capture_output=True
    )


class DedupeLinesTest(unittest.TestCase):
    def test_preserves_first_seen_order(self):
        self.assertEqual(dedupe_lines(["b\n", "a\n", "b\n", "c\n", "a\n"]), ["b", "a", "c"])

    def test_strips_line_endings(self):
        self.assertEqual(dedupe_lines(["a\r\n", "a\n", "a"]), ["a"])

    def test_without_trim_whitespace_differs(self):
        self.assertEqual(dedupe_lines([" a ", "a"]), [" a ", "a"])

    def test_trim(self):
        self.assertEqual(dedupe_lines([" a \n", "a\n", "\tb"], trim=True), ["a", "b"])

    def test_ignore_empty(self):
        self.assertEqual(dedupe_lines(["", "a\n", "\n", "a"], ignore_empty=True), ["a"])

    def test_ignore_empty_after_trim(self):
        self.assertEqual(dedupe_lines(["  \n", "a"], trim=True, ignore_empty=True), ["a"])
        self.assertEqual(dedupe_lines(["  \n", "a"], ignore_empty=True), ["  ", "a"])

    def test_sort(self):
        self.assertEqual(dedupe_lines(["c", "a", "b", "a"], sort=True), ["a", "b", "c"])

    def test_empty_input(self):
        self.assertEqual(dedupe_lines([]), [])


class CliTest(unittest.TestCase):
    def test_stdin_input(self):
        proc = run_cli([], stdin=b"b\na\nb\n")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, b"b\na\n")

    def test_flags(self):
        proc = run_cli(["--trim", "--ignore-empty", "--sort"], stdin=b"b\n a \na\n\nb\n")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, b"a\nb\n")

    def test_trim_and_ignore_empty_smoke(self):
        proc = run_cli(["--trim", "--ignore-empty"], stdin=b"b\n a \na\n\nb\n")
        self.assertEqual(proc.stdout, b"b\na\n")

    def test_splits_only_on_newline(self):
        proc = run_cli([], stdin=b"a\x0bb\nc\rd\na\x0bb")
        self.assertEqual(proc.stdout, b"a\x0bb\nc\rd\n")

    def test_empty_input_writes_nothing(self):
        proc = run_cli([], stdin=b"")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, b"")

    def test_input_file_and_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "in.txt")
            dst = os.path.join(tmp, "out.txt")
            with open(src, "wb") as f:
                f.write("é\r\nx\né\n".encode("utf-8"))
            proc = run_cli([src, "--output", dst])
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, b"")
            with open(dst, "rb") as f:
                self.assertEqual(f.read(), "é\nx\n".encode("utf-8"))

    def test_empty_result_writes_empty_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, "out.txt")
            proc = run_cli(["--ignore-empty", "--output", dst], stdin=b"\n\n")
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(os.path.getsize(dst), 0)

    def test_missing_input_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli([os.path.join(tmp, "missing.txt")])
            self.assertEqual(proc.returncode, 1)
            self.assertNotEqual(proc.stderr, b"")
            self.assertEqual(proc.stdout, b"")


if __name__ == "__main__":
    unittest.main()
