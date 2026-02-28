"""Power management and overload alert system for HackGrid"""

import os
from typing import List, Literal
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from backend.services.firestore import get_collection


class Alert(BaseModel):
    """Schema for a power alert"""

    outlet_id: str = Field(..., description="Outlet ID")
    outlet_name: str = Field(..., description="Outlet name for display")
    level: Literal["warning", "critical"] = Field(
        ..., description="Alert severity: warning (80%+) or critical (100%+)"
    )
    message: str = Field(..., description="Alert message in Korean")
    utilization: float = Field(
        ..., ge=0, description="Current utilization as decimal (0.0-1.0+)"
    )
    current_watts: int = Field(..., description="Current power consumption")
    max_watts: int = Field(..., description="Maximum capacity")
    timestamp: str = Field(..., description="ISO 8601 timestamp of alert")


class PowerAlertsResponse(BaseModel):
    """Schema for power alerts response"""

    alerts: List[Alert] = Field(
        default_factory=list, description="List of active power alerts"
    )
    has_warnings: bool = Field(
        ..., description="True if any warning-level alerts exist"
    )
    has_critical: bool = Field(
        ..., description="True if any critical-level alerts exist"
    )


async def get_power_alerts() -> PowerAlertsResponse:
    """
    Get all current power alerts by checking outlet utilization.

    Thresholds:
    - Warning: utilization >= 0.8 (80%)
    - Critical: utilization >= 1.0 (100%)

    Returns:
        PowerAlertsResponse: List of alerts + summary flags

    Raises:
        Exception: If Firestore query fails
    """
    alerts = []
    has_warnings = False
    has_critical = False

    try:
        # Get all outlets
        outlets_collection = get_collection("outlets")
        outlets_docs = outlets_collection.stream()

        for outlet_doc in outlets_docs:
            outlet_data = outlet_doc.to_dict()
            outlet_id = outlet_doc.id
            outlet_name = outlet_data.get("name", outlet_id)
            max_watts = outlet_data.get("max_watts", 0)

            # Get all devices for this outlet
            devices_collection = get_collection("devices")
            devices_query = devices_collection.where("outlet_id", "==", outlet_id)
            devices_docs = devices_query.stream()

            current_watts = 0
            for device_doc in devices_docs:
                device_data = device_doc.to_dict()
                current_watts += device_data.get("watts", 0)

            # Calculate utilization
            if max_watts > 0:
                utilization = current_watts / max_watts
            else:
                utilization = 0.0

            # Generate alerts based on thresholds
            timestamp = datetime.now(timezone.utc).isoformat() + "Z"

            # Check for critical alert first (highest priority)
            if utilization >= 1.0:
                alerts.append(
                    Alert(
                        outlet_id=outlet_id,
                        outlet_name=outlet_name,
                        level="critical",
                        message=f"⚠️ 과부하! {outlet_name}이(가) 초과 사용 중입니다. 즉시 기기를 분산하세요. ({current_watts}W / {max_watts}W)",
                        utilization=utilization,
                        current_watts=current_watts,
                        max_watts=max_watts,
                        timestamp=timestamp,
                    )
                )
                has_critical = True
            # Check for warning alert
            elif utilization >= 0.8:
                alerts.append(
                    Alert(
                        outlet_id=outlet_id,
                        outlet_name=outlet_name,
                        level="warning",
                        message=f"⚠️ 경고: {outlet_name}의 사용량이 {utilization * 100:.0f}%에 도달했습니다. 주의하세요.",
                        utilization=utilization,
                        current_watts=current_watts,
                        max_watts=max_watts,
                        timestamp=timestamp,
                    )
                )
                has_warnings = True

        return PowerAlertsResponse(
            alerts=alerts, has_warnings=has_warnings, has_critical=has_critical
        )

    except Exception as e:
        raise Exception(f"Failed to retrieve power alerts: {str(e)}") from e
