"""GitHub-style HMAC-SHA256 webhook signature generator and verifier."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import string
import sys

PREFIX = "sha256="
_HEX_DIGITS = frozenset(string.hexdigits)


def _to_bytes(value: str | bytes) -> bytes:
    if isinstance(value, str):
        return value.encode("utf-8")
    return bytes(value)


def sign_payload(secret: str | bytes, payload: str | bytes) -> str:
    """Return the ``sha256=<hex>`` signature of ``payload`` keyed by ``secret``."""
    digest = hmac.new(_to_bytes(secret), _to_bytes(payload), hashlib.sha256)
    return PREFIX + digest.hexdigest()


def verify_signature(secret: str | bytes, payload: str | bytes, signature_header: str | None) -> bool:
    """Return True when ``signature_header`` is a valid signature of ``payload``."""
    if not isinstance(signature_header, str) or not signature_header.startswith(PREFIX):
        return False
    hex_part = signature_header[len(PREFIX):]
    if len(hex_part) != 64 or not all(c in _HEX_DIGITS for c in hex_part):
        return False
    try:
        expected = sign_payload(secret, payload)
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(expected, PREFIX + hex_part.lower())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a GitHub-style HMAC-SHA256 webhook signature.")
    parser.add_argument("--secret", required=True, help="shared webhook secret")
    parser.add_argument("--signature", required=True, help="signature header, e.g. sha256=<hex>")
    parser.add_argument("file", nargs="?", help="payload file (default: stdin)")
    args = parser.parse_args(argv)

    if args.file:
        with open(args.file, "rb") as f:
            payload = f.read()
    else:
        payload = sys.stdin.buffer.read()

    return 0 if verify_signature(args.secret, payload, args.signature) else 1


if __name__ == "__main__":
    sys.exit(main())
