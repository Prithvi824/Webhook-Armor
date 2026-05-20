"""Replay attack prevention via timestamp window validation."""

# 1st party imports
import time

# local imports
from app.core.exceptions import ReplayError


class ReplayGuard:
    """Rejects webhook payloads whose timestamps fall outside a validity window."""

    def __init__(self, max_age_seconds: int) -> None:
        """
        Initialize with the allowed replay window.

        Args:
            max_age_seconds: Maximum allowed age of a timestamp in seconds.
        """
        self._max_age = max_age_seconds

    def validate(self, timestamp_str: str) -> None:
        """
        Assert that a UNIX timestamp string is within the replay window.

        Args:
            timestamp_str: String representation of a UNIX epoch timestamp.

        Raises:
            ReplayError: If timestamp is non-numeric, stale, or too far in future.
        """
        try:
            ts = int(timestamp_str)
        except (ValueError, TypeError) as exc:
            raise ReplayError(f"Invalid timestamp: {timestamp_str!r}") from exc
        age = time.time() - ts
        if abs(age) >= self._max_age:
            raise ReplayError(
                f"Timestamp age {age:.0f}s exceeds allowed window {self._max_age}s"
            )
