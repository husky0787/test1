import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from validate import validate_config  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate.py")


def valid_config(**overrides):
    config = {
        "name": "owner/repo",
        "mode": "vendored",
        "dependencies": {"tessl/some-tile": "1.0.0"},
    }
    config.update(overrides)
    return config


class ValidateConfigTest(unittest.TestCase):
    def test_valid_config(self):
        self.assertEqual(validate_config(valid_config()), [])
        self.assertEqual(validate_config(valid_config(mode="managed")), [])
        self.assertEqual(validate_config(valid_config(dependencies={})), [])

    def test_non_dict_config(self):
        for data in ([], "x", 1, None, True):
            with self.subTest(data=data):
                self.assertEqual(len(validate_config(data)), 1)

    def test_missing_required_keys(self):
        for key in ("name", "mode", "dependencies"):
            with self.subTest(key=key):
                config = valid_config()
                del config[key]
                errors = validate_config(config)
                self.assertEqual(len(errors), 1)
                self.assertIn(key, errors[0])

    def test_all_keys_missing(self):
        self.assertEqual(len(validate_config({})), 3)

    def test_invalid_name(self):
        for name in (
            "",
            "repo",
            "owner/",
            "/repo",
            "owner/repo/extra",
            "own er/repo",
            "owner/re po",
            "owner/repo\n",
            " owner/repo",
            123,
            None,
        ):
            with self.subTest(name=name):
                errors = validate_config(valid_config(name=name))
                self.assertEqual(len(errors), 1)
                self.assertIn("name", errors[0])

    def test_invalid_mode(self):
        for mode in ("", "Vendored", "other", 1, None):
            with self.subTest(mode=mode):
                errors = validate_config(valid_config(mode=mode))
                self.assertEqual(len(errors), 1)
                self.assertIn("mode", errors[0])

    def test_dependencies_not_dict(self):
        for deps in ([], "a", 1, None):
            with self.subTest(deps=deps):
                errors = validate_config(valid_config(dependencies=deps))
                self.assertEqual(len(errors), 1)
                self.assertIn("dependencies", errors[0])

    def test_dependencies_invalid_entries(self):
        for deps in (
            {"": "1.0.0"},
            {"   ": "1.0.0"},
            {"a": ""},
            {"a": "  "},
            {"a": 1},
            {"a": None},
            {"a": {"version": "1"}},
            {1: "1.0.0"},
        ):
            with self.subTest(deps=deps):
                errors = validate_config(valid_config(dependencies=deps))
                self.assertEqual(len(errors), 1)
                self.assertIn("dependencies", errors[0])

    def test_reports_every_error(self):
        errors = validate_config({"name": "bad", "mode": "x", "dependencies": []})
        self.assertEqual(len(errors), 3)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)

    def write(self, text):
        path = os.path.join(self.tmpdir.name, "tessl.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, SCRIPT, *args], capture_output=True, text=True
        )

    def test_valid_config_exits_0(self):
        result = self.run_cli(self.write(json.dumps(valid_config())))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "VALID")
        self.assertEqual(result.stderr, "")

    def test_schema_errors_exit_1(self):
        path = self.write(json.dumps({"name": "bad", "mode": "x"}))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        lines = result.stderr.strip().splitlines()
        self.assertEqual(len(lines), 3)

    def test_non_object_json_exits_1(self):
        result = self.run_cli(self.write("[1, 2]"))
        self.assertEqual(result.returncode, 1)

    def test_invalid_json_exits_2(self):
        result = self.run_cli(self.write('{"name": "owner/repo",'))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid JSON", result.stderr)

    def test_missing_file_exits_2(self):
        missing = os.path.join(self.tmpdir.name, "missing.json")
        result = self.run_cli(missing)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("cannot read", result.stderr)

    def test_directory_exits_2(self):
        result = self.run_cli(self.tmpdir.name)
        self.assertEqual(result.returncode, 2)

    def test_no_argument_exits_2(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
