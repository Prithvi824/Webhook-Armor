"""POST /scenarios/start-scenario — trigger simulation scenarios."""

# 1st party imports
from typing import Dict

# 3rd party imports
from fastapi import APIRouter, Query

# local imports
from app.core.config import get_settings
from app.core.constants import ScenarioType
from app.services.scenario_service import ScenarioService

router = APIRouter()


@router.post("/start-scenario")
async def start_scenario(
    scenario: ScenarioType = Query(..., description="Scenario to simulate"),
) -> Dict:
    """
    Trigger a named simulation scenario by firing real HTTP webhooks.

    Args:
        scenario: The scenario type to run (duplicate, dead_letter, etc.).

    Returns:
        Dict with scenario name, events_fired count, and description.
    """
    settings = get_settings()
    svc = ScenarioService(
        base_url=settings.webhook_base_url,
        secret=settings.webhook_secret,
    )
    return await svc.run(scenario)
