"""Scenario simulation: fires real HTTP webhooks to demonstrate failure modes."""

# 1st party imports
import json
import time
import uuid
import asyncio
from typing import Dict, Optional, Tuple

# 3rd party imports
import httpx
import structlog

# local imports
from app.core.constants import ScenarioType
from app.services.signature_service import SignatureService

log = structlog.get_logger()


class ScenarioService:
    """Generates and sends webhook payloads for each simulation scenario via httpx."""

    def __init__(self, base_url: str, secret: str) -> None:
        """
        Initialize with the webhook base URL and HMAC secret.

        Args:
            base_url: Base URL of the webhook API (e.g. 'http://api:8000').
            secret: HMAC secret for signing payloads.
        """
        self._base_url = base_url
        self._sig = SignatureService(secret)

    def _build_payload(self, scenario: str, simulate_failure: bool = False) -> Dict:
        """Build a webhook payload dict for the given scenario."""
        return {
            "event_id": f"{scenario}_{uuid.uuid4().hex[:12]}",
            "timestamp": str(int(time.time())),
            "scenario_type": scenario,
            "payload": {"simulate_failure": simulate_failure},
        }

    def _headers(self, body: bytes) -> Dict:
        """Return request headers with HMAC signature."""
        return {
            "Content-Type": "application/json",
            "X-Hub-Signature-256": self._sig.generate(body),
        }

    async def _post(
        self,
        client: httpx.AsyncClient,
        payload: Dict,
        headers: Optional[Dict] = None,
    ) -> None:
        """Send a single webhook POST request."""
        body = json.dumps(payload).encode()
        h = headers or self._headers(body)
        await client.post(f"{self._base_url}/webhook", content=body, headers=h)

    async def run(self, scenario: ScenarioType) -> Dict:
        """
        Execute the named scenario and return a summary.

        Args:
            scenario: The ScenarioType to simulate.

        Returns:
            Dict with scenario name, events_fired count, and description.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            count, description = await self._dispatch(client, scenario)
        log.info("scenario_complete", scenario=scenario.value, events_fired=count)
        return {
            "scenario": scenario.value,
            "events_fired": count,
            "description": description,
        }

    async def _dispatch(
        self, client: httpx.AsyncClient, scenario: ScenarioType
    ) -> Tuple[int, str]:
        """Route scenario to its implementation. Returns (events_fired, description)."""
        if scenario == ScenarioType.DUPLICATE:
            payload = self._build_payload(scenario.value)
            await self._post(client, payload)
            await self._post(client, payload)  # same event_id — silently dropped
            return (
                2,
                "Sent same event_id twice. Second delivery silently dropped (idempotency).",
            )

        if scenario == ScenarioType.DEAD_LETTER:
            payload = self._build_payload(scenario.value, simulate_failure=True)
            await self._post(client, payload)
            return (
                1,
                "Sent event with simulate_failure=True. Worker retries 3x then dead-letters.",
            )

        if scenario == ScenarioType.SIGNATURE_ATTACK:
            payload = self._build_payload(scenario.value)
            body = json.dumps(payload).encode()
            bad_headers = {
                "Content-Type": "application/json",
                "X-Hub-Signature-256": "sha256=badsignature",
            }
            await self._post(client, payload, bad_headers)
            return (
                1,
                "Sent event with invalid HMAC signature. Silently rejected — no 4xx exposed.",
            )

        if scenario == ScenarioType.CAMPAIGN_BLAST:

            async def fire() -> None:
                p = self._build_payload(scenario.value)
                b = json.dumps(p).encode()
                await self._post(client, p, self._headers(b))

            await asyncio.gather(*[fire() for _ in range(50)])
            return (
                50,
                "Fired 50 concurrent events. Celery queue processes them asynchronously.",
            )

        return 0, "Unknown scenario"
