#!/usr/bin/env python3
"""Validate a tessl.json configuration file.

Usage: python3 tools/config_validator/validate.py <CONFIG_PATH>

Exit codes:
  0  valid config, prints VALID to stdout
  1  valid JSON that fails schema validation, prints each error to stderr
  2  missing or unreadable file, or invalid JSON, prints the error to stderr
"""

import json
import re
import sys

NAME_PATTERN = re.compile(r"[^/\s]+/[^/\s]+")
MODES = ("vendored", "managed")


def validate_config(data):
    """Return a list of validation errors for data; an empty list means valid."""
    if not isinstance(data, dict):
        return ["config must be a JSON object, got %s" % type(data).__name__]

    errors = []

    if "name" not in data:
        errors.append("name: required key is missing")
    else:
        name = data["name"]
        if not isinstance(name, str):
            errors.append("name: must be a string, got %s" % type(name).__name__)
        elif name == "":
            errors.append("name: must not be empty")
        elif not NAME_PATTERN.fullmatch(name):
            errors.append(
                "name: %r must be in owner/repo format with no whitespace" % name
            )

    if "mode" not in data:
        errors.append("mode: required key is missing")
    else:
        mode = data["mode"]
        if not isinstance(mode, str):
            errors.append("mode: must be a string, got %s" % type(mode).__name__)
        elif mode not in MODES:
            errors.append(
                "mode: %r must be one of %s"
                % (mode, ", ".join('"%s"' % m for m in MODES))
            )

    if "dependencies" not in data:
        errors.append("dependencies: required key is missing")
    else:
        dependencies = data["dependencies"]
        if not isinstance(dependencies, dict):
            errors.append(
                "dependencies: must be an object, got %s"
                % type(dependencies).__name__
            )
        else:
            for key, value in dependencies.items():
                if not isinstance(key, str) or key.strip() == "":
                    errors.append("dependencies: keys must be non-empty strings")
                if not isinstance(value, str):
                    errors.append(
                        "dependencies[%r]: must be a string, got %s"
                        % (key, type(value).__name__)
                    )
                elif value.strip() == "":
                    errors.append("dependencies[%r]: must be a non-empty string" % key)

    return errors


def main(argv):
    if len(argv) != 2:
        print("usage: validate.py <CONFIG_PATH>", file=sys.stderr)
        return 2

    path = argv[1]
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, UnicodeDecodeError) as e:
        print("error: cannot read %s: %s" % (path, e), file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print("error: invalid JSON in %s: %s" % (path, e), file=sys.stderr)
        return 2

    errors = validate_config(data)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1

    print("VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
