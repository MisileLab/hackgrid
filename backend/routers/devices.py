"""Device registration and management API for HackGrid"""

from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, status
from backend.services.firestore import (
    add_document,
    get_collection,
    get_document,
    delete_document,
)


# Pydantic Models
class DeviceCreate(BaseModel):
    """Schema for creating a new device"""

    name: str = Field(
        ..., min_length=1, description="Device name (e.g., 'MacBook Pro')"
    )
    type: str = Field(
        ..., description="Device type: laptop, monitor, charger, desktop, or other"
    )
    watts: int = Field(..., gt=0, description="Power consumption in watts")
    outlet_id: str = Field(..., description="Outlet ID where device is connected")


class DeviceResponse(BaseModel):
    """Schema for device response"""

    id: str = Field(..., description="Device ID")
    name: str
    type: str
    watts: int
    outlet_id: str
    created_at: Optional[str] = None


class DeviceListResponse(BaseModel):
    """Schema for device list response"""

    devices: List[DeviceResponse]
    total: int = Field(..., description="Total number of devices")
    total_watts: int = Field(0, description="Total watts across all devices")


# Router
router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("/", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def register_device(device: DeviceCreate) -> DeviceResponse:
    """
    Register a new device.

    Args:
        device: Device registration data

    Returns:
        Created device with ID

    Raises:
        HTTPException: If device creation fails
    """
    try:
        device_data = {
            "name": device.name,
            "type": device.type,
            "watts": device.watts,
            "outlet_id": device.outlet_id,
            "created_at": datetime.now(timezone.utc).isoformat() + "Z",
        }
        device_id = add_document("devices", device_data)
        return DeviceResponse(
            id=device_id,
            name=device.name,
            type=device.type,
            watts=device.watts,
            outlet_id=device.outlet_id,
            created_at=device_data["created_at"],
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register device: {str(e)}",
        )


@router.get("/", response_model=DeviceListResponse)
async def list_devices() -> DeviceListResponse:
    """
    Get list of all registered devices.

    Returns:
        List of devices with total count and watts
    """
    try:
        collection = get_collection("devices")
        docs = collection.stream()

        devices = []
        total_watts = 0
        for doc in docs:
            device_dict = doc.to_dict() or {}
            device_dict["id"] = doc.id
            devices.append(DeviceResponse(**device_dict))
            total_watts += device_dict.get("watts", 0)

        return DeviceListResponse(
            devices=devices,
            total=len(devices),
            total_watts=total_watts,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve devices: {str(e)}",
        )


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: str) -> DeviceResponse:
    """
    Get a specific device by ID.

    Args:
        device_id: Device ID

    Returns:
        Device details

    Raises:
        HTTPException: 404 if device not found, 500 if retrieval fails
    """
    try:
        device_dict = get_document("devices", device_id)
        if not device_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device '{device_id}' not found",
            )
        device_dict["id"] = device_id
        return DeviceResponse(**device_dict)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve device: {str(e)}",
        )


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device(device_id: str):
    """
    Delete a device by ID.

    Args:
        device_id: Device ID

    Raises:
        HTTPException: 404 if device not found, 500 if deletion fails
    """
    try:
        device_dict = get_document("devices", device_id)
        if not device_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device '{device_id}' not found",
            )
        delete_document("devices", device_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete device: {str(e)}",
        )
