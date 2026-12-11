"""Count lines, words and characters in a file or stdin."""

import argparse
import json
import sys

METRICS = ("lines", "words", "chars")


def count_text(text: str) -> dict[str, int]:
    return {
        "lines": len(text.splitlines()),
        "words": len(text.split()),
        "chars": len(text),
    }


def main(argv=None, stdin=None, stdout=None, stderr=None) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    stderr = stderr if stderr is not None else sys.stderr

    parser = argparse.ArgumentParser(
        description="Count lines, words and characters."
    )
    parser.add_argument("file", nargs="?", help="file to read; '-' or omitted reads stdin")
    parser.add_argument("--lines", action="store_true", help="print the line count")
    parser.add_argument("--words", action="store_true", help="print the word count")
    parser.add_argument("--chars", action="store_true", help="print the character count")
    parser.add_argument("--json", action="store_true", help="print a JSON object")
    args = parser.parse_args(argv)

    if args.file is None or args.file == "-":
        text = stdin.read()
    else:
        try:
            with open(args.file, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            print(f"wc_tool: {args.file}: {e}", file=stderr)
            return 1

    selected = [m for m in METRICS if getattr(args, m)] or list(METRICS)
    counts = count_text(text)
    if args.json:
        print(json.dumps({m: counts[m] for m in selected}), file=stdout)
    else:
        print(" ".join(str(counts[m]) for m in selected), file=stdout)
    return 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.exit(main())
