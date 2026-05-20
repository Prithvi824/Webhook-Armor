"""Domain-specific exceptions for webhook processing."""


class SignatureError(ValueError):
    """Raised when HMAC signature validation fails."""


class ReplayError(ValueError):
    """Raised when webhook timestamp is outside the allowed replay window."""


class IdempotencyError(ValueError):
    """Raised when an event_id has already been processed (duplicate delivery)."""
