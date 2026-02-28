"""Emergency power response WebSocket and REST endpoints for HackGrid"""

from collections import deque
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.responses import JSONResponse
from backend.services.emergency import predict_breach
import json


# Pydantic Models
class SensorPayload(BaseModel):
    """Schema for sensor data received via WebSocket"""

    outlet_id: str = Field(..., description="Outlet ID sending sensor data")
    current_watts: float = Field(
        ..., gt=0, description="Current power consumption in watts"
    )
    max_watts: float = Field(..., gt=0, description="Maximum outlet capacity in watts")
    timestamp: str = Field(..., description="ISO 8601 timestamp of measurement")


class SensorResponse(BaseModel):
    """Schema for sensor WebSocket response"""

    status: str = Field(..., description="Status of message receipt")


class OutletState(BaseModel):
    """Schema for single outlet state response"""

    outlet_id: str = Field(..., description="Outlet identifier")
    current_watts: float = Field(..., description="Current power consumption in watts")
    max_watts: float = Field(..., description="Maximum outlet capacity in watts")
    utilization: float = Field(..., description="Utilization percentage (0-100)")
    predicted_breach_minutes: Optional[int] = Field(
        None, description="Minutes until breach, if increasing trend"
    )
    trend: str = Field(..., description="Trend direction: increasing, stable, or decreasing")
    last_update: str = Field(..., description="ISO 8601 timestamp of latest reading")


class StatusResponse(BaseModel):
    """Schema for /status endpoint"""

    outlets: list[OutletState] = Field(..., description="List of all outlet states")
    timestamp: str = Field(..., description="Response generation timestamp")


class ConnectionManager:
    """Manages WebSocket connections for dashboard broadcast"""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        """Unregister a disconnected WebSocket"""
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected dashboard clients"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                # Connection may have closed; client will reconnect
                pass


# Global state
connection_manager = ConnectionManager()

# In-memory sensor buffer: outlet_id -> deque of (timestamp, current_watts, max_watts)
sensor_buffer: dict[str, deque] = {}

# Router
router = APIRouter(prefix="/emergency", tags=["emergency"])


def _get_or_create_buffer(outlet_id: str) -> deque:
    """Get or create a sensor buffer for an outlet"""
    if outlet_id not in sensor_buffer:
        sensor_buffer[outlet_id] = deque(maxlen=30)
    return sensor_buffer[outlet_id]


async def trigger_dashboard_broadcast(
    outlet_id: str, current_watts: float, max_watts: float
):
    """Broadcast sensor data to dashboard WebSocket clients (placeholder for Task 2)"""
    message = {
        "type": "sensor_update",
        "outlet_id": outlet_id,
        "current_watts": current_watts,
        "max_watts": max_watts,
        "utilization": round((current_watts / max_watts) * 100, 1),
        "timestamp": datetime.now().isoformat(),
    }
    await connection_manager.broadcast(message)


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for dashboard clients to receive real-time sensor updates.

    On connect, sends a snapshot of current outlet summary (latest reading from each outlet).
    Then receives broadcasts from sensor ingest (`trigger_dashboard_broadcast()`).

    Message format:
        {
            "type": "sensor_update",
            "outlet_id": "outlet-1",
            "current_watts": 500.5,
            "max_watts": 1000.0,
            "utilization": 50.1,
            "timestamp": "2026-02-28T..."
        }
    """
    await connection_manager.connect(websocket)
    try:
        # Send snapshot of current outlet summary on connect
        for outlet_id, buffer in sensor_buffer.items():
            if buffer:  # Only if buffer has data
                latest = buffer[-1]  # Most recent entry
                snapshot_msg = {
                    "type": "sensor_update",
                    "outlet_id": outlet_id,
                    "current_watts": latest["current_watts"],
                    "max_watts": latest["max_watts"],
                    "utilization": round(
                        (latest["current_watts"] / latest["max_watts"]) * 100, 1
                    ),
                    "timestamp": latest["timestamp"],
                }
                await websocket.send_json(snapshot_msg)

        # Keep connection open to receive broadcasts
        while True:
            # Wait indefinitely for client message or disconnection
            await websocket.receive_text()

    except WebSocketDisconnect:
        # Client closed connection gracefully
        connection_manager.disconnect(websocket)
    except Exception:
        # Client disconnected abruptly or error occurred
        connection_manager.disconnect(websocket)

@router.get("/status", response_model=StatusResponse)
async def get_status():
    """
    GET /api/emergency/status
    
    Returns aggregated status of all outlets with power predictions.
    Each outlet includes: current_watts, max_watts, utilization %, prediction, trend.
    Uses latest sensor buffer entry for current state.
    """
    outlets_list = []
    
    for outlet_id, buffer in sensor_buffer.items():
        if not buffer:
            # Skip outlets with no data
            continue
        
        # Get latest reading from buffer
        latest = buffer[-1]
        current_watts = latest["current_watts"]
        max_watts = latest["max_watts"]
        timestamp = latest["timestamp"]
        
        # Calculate utilization
        utilization = round((current_watts / max_watts) * 100, 1)
        
        # Call predict_breach for this outlet
        prediction = predict_breach(outlet_id, buffer, max_watts)
        
        # Create outlet state
        outlet_state = OutletState(
            outlet_id=outlet_id,
            current_watts=current_watts,
            max_watts=max_watts,
            utilization=utilization,
            predicted_breach_minutes=prediction.breach_minutes,
            trend=prediction.trend,
            last_update=timestamp,
        )
        outlets_list.append(outlet_state)
    
    return StatusResponse(
        outlets=outlets_list,
        timestamp=datetime.now().isoformat(),
    )


@router.get("/outlets/{outlet_id}", response_model=OutletState)
async def get_outlet_status(outlet_id: str):
    """
    GET /api/emergency/outlets/{outlet_id}
    
    Returns state of a single outlet with power prediction.
    Raises 404 if outlet_id not found in sensor buffer.
    """
    if outlet_id not in sensor_buffer or not sensor_buffer[outlet_id]:
        raise HTTPException(
            status_code=404,
            detail=f"Outlet '{outlet_id}' not found or has no data",
        )
    
    buffer = sensor_buffer[outlet_id]
    latest = buffer[-1]
    current_watts = latest["current_watts"]
    max_watts = latest["max_watts"]
    timestamp = latest["timestamp"]
    
    # Calculate utilization
    utilization = round((current_watts / max_watts) * 100, 1)
    
    # Call predict_breach for this outlet
    prediction = predict_breach(outlet_id, buffer, max_watts)
    
    return OutletState(
        outlet_id=outlet_id,
        current_watts=current_watts,
        max_watts=max_watts,
        utilization=utilization,
        predicted_breach_minutes=prediction.breach_minutes,
        trend=prediction.trend,
        last_update=timestamp,
    )

@router.websocket("/ws/sensor")
async def sensor_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for receiving real-time sensor data.

    Accepts JSON payloads with fields: outlet_id, current_watts, max_watts, timestamp.
    Stores data in in-memory buffer and triggers dashboard broadcast.

    Responses:
        - Success: {"status": "received"}
        - Validation Error: {"status": "error", "detail": "..."}
    """
    await websocket.accept()
    try:
        while True:
            # Receive raw message as text
            data = await websocket.receive_text()

            try:
                # Parse and validate JSON
                payload_dict = json.loads(data)
                payload = SensorPayload(**payload_dict)

                # Store in buffer
                buffer = _get_or_create_buffer(payload.outlet_id)
                buffer.append(
                    {
                        "timestamp": payload.timestamp,
                        "current_watts": payload.current_watts,
                        "max_watts": payload.max_watts,
                    }
                )

                # Trigger dashboard broadcast
                await trigger_dashboard_broadcast(
                    payload.outlet_id, payload.current_watts, payload.max_watts
                )

                # Acknowledge receipt
                response = SensorResponse(status="received")
                await websocket.send_json(response.model_dump())

            except json.JSONDecodeError as e:
                # Invalid JSON
                await websocket.send_json(
                    {"status": "error", "detail": f"Invalid JSON: {str(e)}"}
                )
            except ValueError as e:
                # Validation error from Pydantic
                await websocket.send_json(
                    {
                        "status": "error",
                        "detail": f"Validation error: {str(e)}",
                    }
                )

    except WebSocketDisconnect:
        # Client closed connection gracefully
        pass
    except Exception as e:
        # Unexpected error
        try:
            await websocket.send_json(
                {"status": "error", "detail": f"Server error: {str(e)}"}
            )
        except Exception:
            pass
