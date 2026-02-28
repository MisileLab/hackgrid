"""Power management API endpoints for HackGrid"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from backend.services.gemini import PowerRecommendation, get_power_recommendation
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


class PowerRecommendRequest(BaseModel):
    """Request body for power recommendation endpoint"""

    outlet_id: str = Field(..., description="Target outlet ID for recommendation")


@router.post("/recommend", response_model=PowerRecommendation)
async def recommend_power_distribution(
    request: PowerRecommendRequest,
) -> PowerRecommendation:
    """
    Get AI-powered power distribution recommendations.

    Analyzes the specified outlet and all other outlets,
    then returns Gemini-generated redistribution recommendations in Korean.

    Args:
        request: Request body containing target outlet_id

    Returns:
        PowerRecommendation: recommendations list + explanation in Korean

    Raises:
        HTTPException: On missing API key (400), outlet not found (404), or server error (500)
    """
    try:
        return await get_power_recommendation(request.outlet_id)
    except ValueError as e:
        error_msg = str(e)
        if "찾을 수 없습니다" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_msg,
            )
        # Missing API key or other config error
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"전력 배치 추천 생성 실패: {str(e)}",
        )
