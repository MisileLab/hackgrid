"""Emergency power response WebSocket endpoint for HackGrid"""

import json
from collections import deque
from typing import Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, validator

sensor_buffer: Dict[str, deque] = {}


class SensorPayload(BaseModel):
    """Sensor data payload validation schema"""

    outlet_id: str = Field(..., description="Unique outlet identifier")
    current_watts: float = Field(..., description="Current power draw in watts", gt=0)
    max_watts: float = Field(..., description="Maximum capacity in watts", gt=0)
    timestamp: str = Field(..., description="ISO 8601 timestamp")

    @validator("current_watts", "max_watts")
    def validate_positive(cls, v):
        """Ensure power values are positive"""
        if v <= 0:
            raise ValueError("Power values must be positive")
        return v


class ConnectionManager:
    """Manages WebSocket connections for dashboard clients"""

    def __init__(self):
        """Initialize connection manager with empty active connections"""
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """
        Register a new WebSocket connection.

        Args:
            websocket: The WebSocket connection to register
        """
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        """
        Unregister a WebSocket connection.

        Args:
            websocket: The WebSocket connection to remove
        """
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """
        Broadcast message to all connected dashboard clients.

        Args:
            message: Dictionary to send to all active connections
        """
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


connection_manager = ConnectionManager()

router = APIRouter(prefix="/emergency", tags=["emergency"])


def trigger_dashboard_broadcast(
    outlet_id: str, current_watts: float, max_watts: float, timestamp: str
):
    """
    Trigger a broadcast to all dashboard clients with sensor data.

    Args:
        outlet_id: Outlet identifier
        current_watts: Current power draw
        max_watts: Maximum capacity
        timestamp: Timestamp of reading
    """
    utilization = (current_watts / max_watts * 100) if max_watts > 0 else 0
    message = {
        "type": "sensor_update",
        "outlet_id": outlet_id,
        "current_watts": current_watts,
        "max_watts": max_watts,
        "utilization": utilization,
        "timestamp": timestamp,
    }

    import asyncio

    try:
        asyncio.create_task(connection_manager.broadcast(message))
    except RuntimeError:
        pass


@router.websocket("/ws/sensor")
async def sensor_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for sensor data ingestion.

    Accepts sensor payloads with outlet_id, current_watts, max_watts, and timestamp.
    Stores data in per-outlet circular buffer (maxlen=30).
    Broadcasts valid data to dashboard subscribers.
    Handles validation errors gracefully.

    Args:
        websocket: The WebSocket connection

    Raises:
        WebSocketDisconnect: Normal closure on client disconnect
    """
    await websocket.accept()

    try:
        while True:
            data = await websocket.receive_text()

            try:
                payload_dict = json.loads(data)
            except json.JSONDecodeError as e:
                await websocket.send_json(
                    {"status": "error", "error": f"Invalid JSON: {str(e)}"}
                )
                continue

            try:
                payload = SensorPayload(**payload_dict)
            except ValueError as e:
                await websocket.send_json(
                    {"status": "error", "error": f"Validation error: {str(e)}"}
                )
                continue

            if payload.outlet_id not in sensor_buffer:
                sensor_buffer[payload.outlet_id] = deque(maxlen=30)

            sensor_reading = {
                "timestamp": payload.timestamp,
                "current_watts": payload.current_watts,
                "max_watts": payload.max_watts,
            }
            sensor_buffer[payload.outlet_id].append(sensor_reading)

            await websocket.send_json({"status": "received"})

            trigger_dashboard_broadcast(
                payload.outlet_id,
                payload.current_watts,
                payload.max_watts,
                payload.timestamp,
            )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json(
                {"status": "error", "error": f"Server error: {str(e)}"}
            )
        except Exception:
            pass
