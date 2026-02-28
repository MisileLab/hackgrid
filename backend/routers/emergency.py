from collections import deque
from datetime import datetime
from typing import Optional
import json

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from backend.services.emergency import predict_breach


class SensorPayload(BaseModel):
    outlet_id: str = Field(..., description="Outlet ID sending sensor data")
    current_watts: float = Field(
        ..., gt=0, description="Current power consumption in watts"
    )
    max_watts: float = Field(..., gt=0, description="Maximum outlet capacity in watts")
    timestamp: str = Field(..., description="ISO 8601 timestamp of measurement")


class SensorResponse(BaseModel):
    status: str = Field(..., description="Status of message receipt")


class OutletState(BaseModel):
    outlet_id: str = Field(..., description="Outlet identifier")
    current_watts: float = Field(..., description="Current power consumption in watts")
    max_watts: float = Field(..., description="Maximum outlet capacity in watts")
    utilization: float = Field(..., description="Utilization percentage (0-100)")
    predicted_breach_minutes: Optional[int] = Field(
        None, description="Minutes until breach, if increasing trend"
    )
    trend: str = Field(
        ..., description="Trend direction: increasing, stable, or decreasing"
    )
    last_update: str = Field(..., description="ISO 8601 timestamp of latest reading")


class StatusResponse(BaseModel):
    outlets: list[OutletState] = Field(..., description="List of all outlet states")
    timestamp: str = Field(..., description="Response generation timestamp")


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


connection_manager = ConnectionManager()
sensor_buffer: dict[str, deque] = {}
router = APIRouter(prefix="/emergency", tags=["emergency"])


def _get_or_create_buffer(outlet_id: str) -> deque:
    if outlet_id not in sensor_buffer:
        sensor_buffer[outlet_id] = deque(maxlen=30)
    return sensor_buffer[outlet_id]


async def trigger_dashboard_broadcast(
    outlet_id: str, current_watts: float, max_watts: float
):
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
    await connection_manager.connect(websocket)
    try:
        for outlet_id, buffer in sensor_buffer.items():
            if buffer:
                latest = buffer[-1]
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

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
    except Exception:
        connection_manager.disconnect(websocket)


@router.get("/status", response_model=StatusResponse)
async def get_status():
    outlets_list = []

    for outlet_id, buffer in sensor_buffer.items():
        if not buffer:
            continue

        latest = buffer[-1]
        current_watts = latest["current_watts"]
        max_watts = latest["max_watts"]
        timestamp = latest["timestamp"]
        utilization = round((current_watts / max_watts) * 100, 1)
        prediction = predict_breach(outlet_id, buffer, max_watts)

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

    return StatusResponse(outlets=outlets_list, timestamp=datetime.now().isoformat())


@router.get("/outlets/{outlet_id}", response_model=OutletState)
async def get_outlet_status(outlet_id: str):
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
    utilization = round((current_watts / max_watts) * 100, 1)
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
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()

            try:
                payload_dict = json.loads(data)
                payload = SensorPayload(**payload_dict)

                buffer = _get_or_create_buffer(payload.outlet_id)
                buffer.append(
                    {
                        "timestamp": payload.timestamp,
                        "current_watts": payload.current_watts,
                        "max_watts": payload.max_watts,
                    }
                )

                await trigger_dashboard_broadcast(
                    payload.outlet_id, payload.current_watts, payload.max_watts
                )

                response = SensorResponse(status="received")
                await websocket.send_json(response.model_dump())

            except json.JSONDecodeError as e:
                await websocket.send_json(
                    {"status": "error", "detail": f"Invalid JSON: {str(e)}"}
                )
            except ValueError as e:
                await websocket.send_json(
                    {
                        "status": "error",
                        "detail": f"Validation error: {str(e)}",
                    }
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json(
                {"status": "error", "detail": f"Server error: {str(e)}"}
            )
        except Exception:
            pass
