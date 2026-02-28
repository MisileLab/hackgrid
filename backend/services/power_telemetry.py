"""Power telemetry storage and query service for HackGrid

Handles minute-level power consumption data logging and retrieval with
1-hour rolling window retention.
"""

from datetime import datetime, timezone, timedelta
from typing import List
from pydantic import BaseModel, Field
from backend.services.firestore import get_collection


class PowerReading(BaseModel):
    """Schema for a power reading snapshot"""

    outlet_id: str = Field(..., description="Outlet ID")
    timestamp: str = Field(
        ..., description="ISO 8601 UTC timestamp when reading was taken"
    )
    current_watts: int = Field(..., ge=0, description="Current power consumption")
    max_watts: int = Field(..., gt=0, description="Maximum capacity")
    utilization: float = Field(
        ..., ge=0, description="Utilization as decimal (0.0-1.0+)"
    )
    devices_count: int = Field(..., ge=0, description="Number of connected devices")


def log_power_reading(
    outlet_id: str, current_watts: int, max_watts: int, devices_count: int = 0
) -> str:
    """
    Log a power reading snapshot to the power_history collection.

    Stores a minute-level telemetry entry with current consumption and capacity.

    Args:
        outlet_id: Outlet ID to log for
        current_watts: Current power consumption in watts
        max_watts: Maximum capacity in watts
        devices_count: Number of connected devices (optional)

    Returns:
        str: Document ID of the logged reading

    Raises:
        ValueError: If max_watts <= 0
        Exception: If Firestore write fails
    """
    if max_watts <= 0:
        raise ValueError(f"max_watts must be positive, got {max_watts}")

    # Calculate utilization safely
    utilization = current_watts / max_watts if max_watts > 0 else 0.0

    timestamp = datetime.now(timezone.utc).isoformat() + "Z"

    reading_data = {
        "outlet_id": outlet_id,
        "timestamp": timestamp,
        "current_watts": current_watts,
        "max_watts": max_watts,
        "utilization": utilization,
        "devices_count": devices_count,
    }

    try:
        collection = get_collection("power_history")
        _, doc_ref = collection.add(reading_data)
        return doc_ref.id
    except Exception as e:
        raise Exception(f"Failed to log power reading: {str(e)}") from e


def get_power_range(outlet_id: str, minutes: int = 60) -> List[PowerReading]:
    """
    Query power history for an outlet over the last N minutes.

    Returns readings ordered by timestamp descending (most recent first).

    Args:
        outlet_id: Outlet ID to query
        minutes: Time window in minutes (default: 60)

    Returns:
        List[PowerReading]: Readings ordered by timestamp DESC, empty list if none found

    Raises:
        Exception: If Firestore query fails
    """
    try:
        collection = get_collection("power_history")

        # Query: outlet_id == outlet_id, timestamp >= cutoff_time
        cutoff_time = (
            datetime.now(timezone.utc) - timedelta(minutes=minutes)
        ).isoformat() + "Z"

        query = collection.where("outlet_id", "==", outlet_id).where(
            "timestamp", ">=", cutoff_time
        )

        docs = query.order_by("timestamp", direction="DESCENDING").stream()

        readings = []
        for doc in docs:
            data = doc.to_dict()
            if data:
                readings.append(PowerReading(**data))

        return readings

    except Exception as e:
        raise Exception(f"Failed to query power range: {str(e)}") from e


def cleanup_old_readings(hours: int = 1) -> int:
    """
    Delete power history records older than N hours.

    Implements query-based cleanup for 1-hour rolling retention.
    Firestore TTL has 24-72 hour lag, so we use explicit deletion.

    Args:
        hours: Age threshold in hours (default: 1)

    Returns:
        int: Number of documents deleted

    Raises:
        Exception: If Firestore operations fail
    """
    try:
        collection = get_collection("power_history")

        # Calculate cutoff timestamp
        cutoff_time = (
            datetime.now(timezone.utc) - timedelta(hours=hours)
        ).isoformat() + "Z"

        # Query all documents older than cutoff
        query = collection.where("timestamp", "<", cutoff_time)
        docs = query.stream()

        deleted_count = 0
        for doc in docs:
            doc.reference.delete()
            deleted_count += 1

        return deleted_count

    except Exception as e:
        raise Exception(f"Failed to cleanup old readings: {str(e)}") from e
