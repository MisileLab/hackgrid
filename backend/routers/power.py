"""Power management API endpoints for HackGrid"""

from fastapi import APIRouter, HTTPException, status
from backend.services.power import get_power_alerts, PowerAlertsResponse


# Router
router = APIRouter(prefix="/power", tags=["power"])


@router.get("/alerts", response_model=PowerAlertsResponse)
async def get_alerts() -> PowerAlertsResponse:
    """
    Get all current power alerts.

    Checks all outlets and returns alerts for those exceeding thresholds:
    - Warning: utilization >= 80%
    - Critical: utilization >= 100%

    Returns:
        PowerAlertsResponse: List of alerts + summary flags

    Raises:
        HTTPException: If power alert retrieval fails
    """
    try:
        return await get_power_alerts()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve power alerts: {str(e)}",
        )
