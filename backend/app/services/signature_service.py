"""HMAC-SHA256 webhook signature generation and verification."""

# 1st party imports
import hmac
import hashlib

# local imports
from app.core.exceptions import SignatureError


class SignatureService:
    """Generates and verifies HMAC-SHA256 signatures for webhook payloads."""

    def __init__(self, secret: str) -> None:
        """
        Initialize with the shared HMAC secret.

        Args:
            secret: Shared HMAC secret string.
        """
        self._secret = secret.encode()

    def generate(self, body: bytes) -> str:
        """
        Sign a request body with HMAC-SHA256.

        Args:
            body: Raw request bytes.

        Returns:
            Signature string in the form 'sha256=<hex>'.
        """
        digest = hmac.new(self._secret, body, hashlib.sha256).hexdigest()
        return f"sha256={digest}"

    def verify(self, body: bytes, signature: str) -> None:
        """
        Verify a signature, raising SignatureError on mismatch.

        Args:
            body: Raw request bytes.
            signature: Expected 'sha256=<hex>' signature string.

        Raises:
            SignatureError: If prefix is missing or signature doesn't match.
        """
        if not signature.startswith("sha256="):
            raise SignatureError("Missing sha256= prefix")
        expected = self.generate(body)
        if not hmac.compare_digest(expected, signature):
            raise SignatureError("Signature mismatch")
