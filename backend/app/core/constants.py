"""Application-wide enumerations and constants."""

# 3rd party imports
from enum import Enum


class EventStatus(str, Enum):
    """Event lifecycle states."""

    RECEIVED = "RECEIVED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    RETRYING = "RETRYING"
    FAILED = "FAILED"
    DEAD_LETTERED = "DEAD_LETTERED"


class ScenarioType(str, Enum):
    """Supported simulation scenarios."""

    DUPLICATE = "duplicate"
    DEAD_LETTER = "dead_letter"
    CAMPAIGN_BLAST = "campaign_blast"
    SIGNATURE_ATTACK = "signature_attack"


IDEMPOTENCY_KEY_TTL = 86400  # 24 hours in seconds
DEAD_LETTER_QUEUE_KEY = "dead_letter_queue"
REDIS_WS_CHANNEL = "ws:events"


class MetricKey(str, Enum):
    """Redis keys for event processing counters."""

    RECEIVED = "metrics:received"
    PROCESSED = "metrics:processed"
    RETRIED = "metrics:retried"
    DEAD_LETTERED = "metrics:dead_lettered"
    FAILED = "metrics:failed"
