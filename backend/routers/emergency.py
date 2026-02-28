from collections import deque
from datetime import datetime
from typing import Optional
from uuid import uuid4
import json
import math

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from backend.services.emergency import analyze_emergency_action, predict_breach
from backend.services.firestore import get_collection


class SensorPayload(BaseModel):
    outlet_id: str = Field(..., description="Outlet ID sending sensor data")
    current_watts: float = Field(
        ..., gt=0, description="Current power consumption in watts"
    )
    max_watts: float = Field(..., gt=0, description="Maximum outlet capacity in watts")
    timestamp: str = Field(..., description="ISO 8601 timestamp of measurement")


class AnalyzeRequestPayload(BaseModel):
    outlet_id: str = Field(..., description="Outlet ID to analyze")
    participant_context: Optional[str] = Field(
        None, description="Optional participant context"
    )


class SensorResponse(BaseModel):
    status: str = Field(..., description="Status of message receipt")


class OutletState(BaseModel):
    outlet_id: str = Field(..., description="Outlet identifier")
    current_watts: float = Field(..., description="Current power consumption in watts")
    max_watts: float = Field(..., description="Maximum outlet capacity in watts")
    utilization: float = Field(..., description="Utilization percentage (0-100)")
    predicted_breach_minutes: Optional[int] = Field(
        None, description="Minutes until breach"
    )
    trend: str = Field(..., description="Trend direction")
    last_update: str = Field(..., description="Latest reading timestamp")
    has_alert: bool = Field(..., description="Current outlet alert state")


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
alert_state: dict[str, bool] = {}
pending_actions: dict[str, dict] = {}
router = APIRouter(prefix="/emergency", tags=["emergency"])


def _get_or_create_buffer(outlet_id: str) -> deque:
    if outlet_id not in sensor_buffer:
        sensor_buffer[outlet_id] = deque(maxlen=30)
    return sensor_buffer[outlet_id]


def _get_alert_state(outlet_id: str, utilization: float) -> bool:
    current_state = alert_state.get(outlet_id, False)
    if current_state:
        if utilization <= 70:
            alert_state[outlet_id] = False
            return False
        return True

    if utilization >= 80:
        alert_state[outlet_id] = True
        return True
    return False


def _get_outlet_status(outlet_id: str) -> Optional[dict]:
    buffer = sensor_buffer.get(outlet_id)
    if not buffer:
        return None

    latest = buffer[-1]
    current_watts = latest["current_watts"]
    max_watts = latest["max_watts"]
    utilization = round((current_watts / max_watts) * 100, 1)
    prediction = predict_breach(outlet_id, buffer, max_watts)
    has_alert = _get_alert_state(outlet_id, utilization)

    return {
        "outlet_id": outlet_id,
        "current_watts": current_watts,
        "max_watts": max_watts,
        "utilization": utilization,
        "predicted_breach_minutes": prediction.breach_minutes,
        "trend": prediction.trend,
        "last_update": latest["timestamp"],
        "has_alert": has_alert,
    }


def _is_recent_sensor_data(buffer: deque, window_seconds: int = 20) -> bool:
    if not buffer:
        return False
    latest = buffer[-1]
    if latest.get("source") != "sensor":
        return False

    timestamp = latest.get("timestamp")
    if not isinstance(timestamp, str):
        return False

    try:
        latest_dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return False

    now = datetime.now(latest_dt.tzinfo) if latest_dt.tzinfo else datetime.now()
    return (now - latest_dt).total_seconds() <= window_seconds


def _apply_simulator_drift(outlet_id: str, base_watts: float) -> float:
    if base_watts <= 0:
        return 0.0

    phase = (sum(ord(c) for c in outlet_id) % 360) * (math.pi / 180)
    wave = math.sin((datetime.now().timestamp() / 6.0) + phase)
    amplitude = max(base_watts * 0.07, 6.0)
    drifted = base_watts + (amplitude * wave)
    return round(max(drifted, 0.0), 1)


def _sync_buffers_from_outlets() -> None:
    outlets = get_collection("outlets").stream()
    now_ts = datetime.now().isoformat()

    for outlet_doc in outlets:
        outlet_id = outlet_doc.id
        outlet_data = outlet_doc.to_dict() or {}
        max_watts = float(outlet_data.get("max_watts", 0) or 0)
        if max_watts <= 0:
            continue

        devices_query = get_collection("devices").where("outlet_id", "==", outlet_id)
        current_watts = 0.0
        for device_doc in devices_query.stream():
            device_data = device_doc.to_dict() or {}
            current_watts += float(device_data.get("watts", 0) or 0)

        buffer = _get_or_create_buffer(outlet_id)
        if _is_recent_sensor_data(buffer):
            continue

        simulated_watts = _apply_simulator_drift(outlet_id, current_watts)

        buffer.append(
            {
                "timestamp": now_ts,
                "current_watts": simulated_watts,
                "max_watts": max_watts,
                "source": "simulator",
            }
        )


async def trigger_dashboard_broadcast(
    outlet_id: str, current_watts: float, max_watts: float
):
    utilization = round((current_watts / max_watts) * 100, 1)
    message = {
        "type": "update",
        "outlet_id": outlet_id,
        "current_watts": current_watts,
        "max_watts": max_watts,
        "utilization": utilization,
        "timestamp": datetime.now().isoformat(),
        "has_alert": _get_alert_state(outlet_id, utilization),
    }
    await connection_manager.broadcast(message)


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    _sync_buffers_from_outlets()
    await connection_manager.connect(websocket)
    try:
        outlets = {}
        for outlet_id in sensor_buffer.keys():
            status_obj = _get_outlet_status(outlet_id)
            if status_obj:
                outlets[outlet_id] = status_obj
        await websocket.send_json(
            {
                "type": "initial",
                "outlets": outlets,
                "timestamp": datetime.now().isoformat(),
            }
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
    except Exception:
        connection_manager.disconnect(websocket)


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
                        "source": "sensor",
                    }
                )

                await trigger_dashboard_broadcast(
                    payload.outlet_id, payload.current_watts, payload.max_watts
                )
                await websocket.send_json(
                    SensorResponse(status="received").model_dump()
                )
            except json.JSONDecodeError as e:
                await websocket.send_json(
                    {"status": "error", "detail": f"Invalid JSON: {str(e)}"}
                )
            except ValueError as e:
                await websocket.send_json(
                    {"status": "error", "detail": f"Validation error: {str(e)}"}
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


@router.get("/status")
async def get_emergency_status():
    _sync_buffers_from_outlets()
    outlets = []
    has_alerts = False
    for outlet_id in sensor_buffer.keys():
        status_obj = _get_outlet_status(outlet_id)
        if not status_obj:
            continue
        outlets.append(status_obj)
        if status_obj["has_alert"]:
            has_alerts = True

    outlets.sort(key=lambda x: x["outlet_id"])
    return {"has_alerts": has_alerts, "outlets": outlets}


@router.get("/outlets/{outlet_id}", response_model=OutletState)
async def get_outlet_status(outlet_id: str):
    _sync_buffers_from_outlets()
    status_obj = _get_outlet_status(outlet_id)
    if not status_obj:
        raise HTTPException(status_code=404, detail=f"Outlet {outlet_id} not found")
    return status_obj


@router.post("/analyze")
async def post_analyze_emergency(request: AnalyzeRequestPayload):
    _sync_buffers_from_outlets()
    outlet_status = _get_outlet_status(request.outlet_id)
    if not outlet_status:
        raise HTTPException(
            status_code=404, detail=f"Outlet {request.outlet_id} not found"
        )

    analysis = await analyze_emergency_action(
        outlet_id=request.outlet_id,
        current_watts=outlet_status["current_watts"],
        max_watts=outlet_status["max_watts"],
        participant_context=request.participant_context,
    )

    created_at = datetime.now().isoformat()
    actions_payload = []
    for action in analysis.actions:
        action_id = str(uuid4())
        item = {
            "action_id": action_id,
            "outlet_id": request.outlet_id,
            "device_name": action.device_name,
            "current_outlet_id": action.current_outlet_id,
            "target_outlet_id": action.target_outlet_id,
            "reason": action.reason,
            "inconvenience_score": action.inconvenience_score,
            "created_at": created_at,
        }
        pending_actions[action_id] = item
        actions_payload.append(item)

    return {
        "outlet_id": request.outlet_id,
        "actions_count": len(actions_payload),
        "actions": actions_payload,
        "summary": analysis.summary,
        "severity": analysis.severity,
        "estimated_resolution_minutes": analysis.estimated_resolution_minutes,
    }


@router.get("/pending")
async def get_pending_actions():
    actions_list = list(pending_actions.values())
    actions_list.sort(key=lambda x: (x["created_at"], x["action_id"]))
    return {"count": len(actions_list), "actions": actions_list}
