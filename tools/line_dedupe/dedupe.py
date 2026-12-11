"""Deduplicate and normalize text lines, preserving first-seen order."""

import argparse
import sys


def dedupe_lines(lines, *, trim=False, ignore_empty=False, sort=False):
    """Return the unique lines in first-seen order, optionally normalized."""
    seen = set()
    result = []
    for line in lines:
        if line.endswith("\r\n"):
            line = line[:-2]
        elif line.endswith("\n"):
            line = line[:-1]
        if trim:
            line = line.strip()
        if ignore_empty and line == "":
            continue
        if line not in seen:
            seen.add(line)
            result.append(line)
    if sort:
        result.sort()
    return result


def split_lines(text):
    """Split text on "\n" only, keeping each line's ending."""
    lines = text.split("\n")
    last = lines.pop()
    lines = [line + "\n" for line in lines]
    if last:
        lines.append(last)
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description="Deduplicate text lines.")
    parser.add_argument("input_file", nargs="?", help="input file (default: stdin)")
    parser.add_argument("--trim", action="store_true", help="strip whitespace from each line")
    parser.add_argument("--ignore-empty", action="store_true", help="drop empty lines")
    parser.add_argument("--sort", action="store_true", help="sort the result")
    parser.add_argument("--output", help="output file (default: stdout)")
    args = parser.parse_args(argv)

    if args.input_file is None:
        lines = split_lines(sys.stdin.buffer.read().decode("utf-8"))
    else:
        try:
            with open(args.input_file, encoding="utf-8", newline="") as f:
                lines = split_lines(f.read())
        except (OSError, UnicodeDecodeError) as exc:
            print(f"error: cannot read {args.input_file}: {exc}", file=sys.stderr)
            return 1

    text = "".join(line + "\n" for line in dedupe_lines(
        lines, trim=args.trim, ignore_empty=args.ignore_empty, sort=args.sort
    ))

    if args.output is None:
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.flush()
    else:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
