import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from verifier import sign_payload, verify_signature  # noqa: E402

VERIFIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verifier.py")
SECRET = "It's a Secret to Everybody"
PAYLOAD = "Hello, World!"
# Example from GitHub's "Validating webhook deliveries" documentation.
KNOWN_SIGNATURE = "sha256=757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17"


class SignPayloadTest(unittest.TestCase):
    def test_known_vector(self):
        self.assertEqual(sign_payload(SECRET, PAYLOAD), KNOWN_SIGNATURE)

    def test_str_and_bytes_agree(self):
        self.assertEqual(sign_payload(SECRET, PAYLOAD), sign_payload(SECRET.encode(), PAYLOAD.encode()))

    def test_format(self):
        sig = sign_payload("s", "p")
        self.assertTrue(sig.startswith("sha256="))
        self.assertRegex(sig[len("sha256="):], r"^[0-9a-f]{64}$")


class VerifySignatureTest(unittest.TestCase):
    def test_valid_signature(self):
        self.assertTrue(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE))

    def test_valid_signature_bytes(self):
        self.assertTrue(verify_signature(SECRET.encode(), PAYLOAD.encode(), KNOWN_SIGNATURE))

    def test_tampered_payload(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD + "!", KNOWN_SIGNATURE))

    def test_wrong_secret(self):
        self.assertFalse(verify_signature("wrong", PAYLOAD, KNOWN_SIGNATURE))

    def test_empty_payload(self):
        sig = sign_payload(SECRET, b"")
        self.assertTrue(verify_signature(SECRET, b"", sig))
        self.assertTrue(verify_signature(SECRET, "", sig))
        self.assertFalse(verify_signature(SECRET, b"x", sig))

    def test_none_header(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD, None))

    def test_empty_header(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD, ""))

    def test_missing_prefix(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE[len("sha256="):]))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, "sha1=" + KNOWN_SIGNATURE[len("sha256="):]))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, "SHA256=" + KNOWN_SIGNATURE[len("sha256="):]))

    def test_non_hex_signature(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD, "sha256=" + "g" * 64))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE[:-1] + "z"))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE[:-1] + "١"))

    def test_wrong_length_signature(self):
        self.assertFalse(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE[:-1]))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, KNOWN_SIGNATURE + "0"))
        self.assertFalse(verify_signature(SECRET, PAYLOAD, "sha256="))

    def test_uppercase_hex_accepted(self):
        self.assertTrue(verify_signature(SECRET, PAYLOAD, "sha256=" + KNOWN_SIGNATURE[len("sha256="):].upper()))


class CliTest(unittest.TestCase):
    def run_cli(self, *args, stdin=b""):
        return subprocess.run([sys.executable, VERIFIER, *args], input=stdin, capture_output=True).returncode

    def test_stdin_valid_exits_0(self):
        self.assertEqual(self.run_cli("--secret", SECRET, "--signature", KNOWN_SIGNATURE, stdin=PAYLOAD.encode()), 0)

    def test_stdin_invalid_exits_1(self):
        self.assertEqual(self.run_cli("--secret", SECRET, "--signature", KNOWN_SIGNATURE, stdin=b"tampered"), 1)

    def test_file_valid_and_invalid(self):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(PAYLOAD.encode())
        self.addCleanup(os.unlink, f.name)
        self.assertEqual(self.run_cli("--secret", SECRET, "--signature", KNOWN_SIGNATURE, f.name), 0)
        self.assertEqual(self.run_cli("--secret", "wrong", "--signature", KNOWN_SIGNATURE, f.name), 1)

    def test_malformed_header_exits_1(self):
        self.assertEqual(self.run_cli("--secret", SECRET, "--signature", "bogus", stdin=PAYLOAD.encode()), 1)


if __name__ == "__main__":
    unittest.main()
