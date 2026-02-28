"""Outlet management and circuit API for HackGrid"""

from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, status
from backend.services.firestore import (
    add_document,
    get_collection,
    get_document,
    update_document,
)


# Pydantic Models
class OutletCreate(BaseModel):
    """Schema for creating a new outlet"""

    name: str = Field(
        ..., min_length=1, description="Outlet name (e.g., 'A구역 1번 콘센트')"
    )
    zone: str = Field(..., min_length=1, description="Zone identifier (e.g., 'A', 'B')")
    max_watts: int = Field(..., gt=0, description="Maximum wattage capacity")


class OutletResponse(BaseModel):
    """Schema for outlet response"""

    id: str = Field(..., description="Outlet ID")
    name: str
    zone: str
    max_watts: int
    created_at: Optional[str] = None


class OutletListResponse(BaseModel):
    """Schema for outlet list response"""

    outlets: List[OutletResponse]
    total: int = Field(..., description="Total number of outlets")


class DeviceStatus(BaseModel):
    """Schema for device status in outlet"""

    id: str
    name: str
    type: str
    watts: int


class OutletStatusResponse(BaseModel):
    """Schema for outlet status response"""

    outlet_id: str = Field(..., description="Outlet ID")
    current_watts: int = Field(..., description="Current power consumption in watts")
    max_watts: int = Field(..., description="Maximum capacity in watts")
    utilization: float = Field(
        ...,
        ge=0,
        description="Utilization percentage (0.0 to 1.0+). Values >1.0 indicate overload",
    )
    is_overloaded: bool = Field(..., description="True if current_watts > max_watts")
    devices: List[DeviceStatus] = Field(
        default_factory=list, description="List of connected devices"
    )


# Router
router = APIRouter(prefix="/outlets", tags=["outlets"])


@router.post("/", response_model=OutletResponse, status_code=status.HTTP_201_CREATED)
async def create_outlet(outlet: OutletCreate) -> OutletResponse:
    """
    Create a new outlet with capacity.

    Args:
        outlet: Outlet creation data

    Returns:
        Created outlet with ID

    Raises:
        HTTPException: If outlet creation fails
    """
    try:
        outlet_data = {
            "name": outlet.name,
            "zone": outlet.zone,
            "max_watts": outlet.max_watts,
            "created_at": datetime.now(timezone.utc).isoformat() + "Z",
        }
        outlet_id = add_document("outlets", outlet_data)
        return OutletResponse(
            id=outlet_id,
            name=outlet.name,
            zone=outlet.zone,
            max_watts=outlet.max_watts,
            created_at=outlet_data["created_at"],
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create outlet: {str(e)}",
        )


@router.get("/", response_model=OutletListResponse)
async def list_outlets() -> OutletListResponse:
    """
    Get list of all outlets.

    Returns:
        List of outlets with total count
    """
    try:
        collection = get_collection("outlets")
        docs = collection.stream()

        outlets = []
        for doc in docs:
            outlet_dict = doc.to_dict() or {}
            outlet_dict["id"] = doc.id
            outlets.append(OutletResponse(**outlet_dict))

        return OutletListResponse(
            outlets=outlets,
            total=len(outlets),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve outlets: {str(e)}",
        )


@router.get("/{outlet_id}/status", response_model=OutletStatusResponse)
async def get_outlet_status(outlet_id: str) -> OutletStatusResponse:
    """
    Get current power usage status of an outlet.

    Aggregates power consumption from all connected devices.

    Args:
        outlet_id: Outlet ID

    Returns:
        Outlet status including current watts, utilization, and connected devices

    Raises:
        HTTPException: 404 if outlet not found, 500 if retrieval fails
    """
    try:
        # Get outlet
        outlet_dict = get_document("outlets", outlet_id)
        if not outlet_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Outlet '{outlet_id}' not found",
            )

        # Get all devices for this outlet
        devices_collection = get_collection("devices")
        query = devices_collection.where("outlet_id", "==", outlet_id)
        docs = query.stream()

        current_watts = 0
        connected_devices = []

        for doc in docs:
            device_dict = doc.to_dict() or {}
            device_id = doc.id

            # Accumulate watts
            watts = device_dict.get("watts", 0)
            current_watts += watts

            # Build device status
            connected_devices.append(
                DeviceStatus(
                    id=device_id,
                    name=device_dict.get("name", "Unknown"),
                    type=device_dict.get("type", "unknown"),
                    watts=watts,
                )
            )

        # Calculate utilization
        max_watts = outlet_dict.get("max_watts", 1)
        utilization = current_watts / max_watts if max_watts > 0 else 0

        return OutletStatusResponse(
            outlet_id=outlet_id,
            current_watts=current_watts,
            max_watts=max_watts,
            utilization=utilization,
            is_overloaded=current_watts > max_watts,
            devices=connected_devices,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve outlet status: {str(e)}",
        )
