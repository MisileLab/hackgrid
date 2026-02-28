"""Emergency power response service with linear prediction engine"""

from collections import deque
from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field
import numpy as np


class PredictionResult(BaseModel):
    """Schema for power prediction output"""

    predicted_watts: float = Field(
        ..., description="Predicted power consumption at next measurement"
    )
    breach_minutes: int | None = Field(
        ...,
        description="Minutes until breach (max_watts exceeded) if positive trend, None otherwise",
    )
    trend: Literal["increasing", "stable", "decreasing"] = Field(
        ..., description="Trend direction based on linear fit slope"
    )


class EmergencyAction(BaseModel):
    device_name: str = Field(..., description="Device to relocate")
    current_outlet_id: str = Field(..., description="Current outlet ID")
    target_outlet_id: str = Field(..., description="Target outlet ID")
    reason: str = Field(..., description="Reason for action")
    inconvenience_score: int = Field(..., ge=0, le=100)


class EmergencyAnalysis(BaseModel):
    actions: list[EmergencyAction] = Field(default_factory=list)
    summary: str = Field(..., description="Human-readable emergency summary")
    severity: Literal["low", "medium", "high", "critical"]
    estimated_resolution_minutes: int = Field(..., ge=0)


def _parse_timestamp_to_epoch(timestamp_val) -> float | None:
    """
    Parse timestamp to epoch seconds.
    Supports ISO 8601 strings and epoch floats.
    """
    if isinstance(timestamp_val, (int, float)):
        return float(timestamp_val)

    if isinstance(timestamp_val, str):
        try:
            dt = datetime.fromisoformat(timestamp_val.replace("Z", "+00:00"))
            return dt.timestamp()
        except ValueError, AttributeError:
            return None

    return None


def predict_breach(
    outlet_id: str, history: deque, max_watts: float = 1000.0
) -> PredictionResult:
    """
    Predict power breach using linear regression on recent sensor data.

    Args:
        outlet_id: Outlet identifier (for logging/debugging)
        history: Deque of sensor readings, each dict with keys:
                 - timestamp (ISO 8601 string) OR timestamp_epoch (float)
                 - current_watts (float)
                 - max_watts (float, optional)
        max_watts: Maximum outlet capacity (default 1000.0)

    Returns:
        PredictionResult: predicted_watts, breach_minutes (if increasing), and trend direction

    Behavior:
        - Requires minimum 5 valid data points; returns safe defaults if insufficient
        - Uses numpy.polyfit(timestamps, watts, 1) for linear regression
        - Timestamps normalized to relative minutes from first reading
        - Classifies trend as:
          - "increasing" if slope > 10 watts/minute
          - "stable" if |slope| <= 10 watts/minute
          - "decreasing" if slope < -10 watts/minute
        - breach_minutes calculated only when trend is "increasing"
          Formula: (max_watts - predicted_watts) / slope (in minutes)
    """
    if len(history) < 5:
        return PredictionResult(
            predicted_watts=0.0, breach_minutes=None, trend="stable"
        )

    try:
        # Extract valid timestamps and watts from history
        timestamps = []
        watts_list = []

        for entry in history:
            # Parse timestamp: prefer timestamp_epoch, fall back to timestamp ISO string
            ts_epoch = entry.get("timestamp_epoch")
            if ts_epoch is None:
                ts_epoch = _parse_timestamp_to_epoch(entry.get("timestamp"))

            if ts_epoch is None:
                continue  # Skip invalid entries

            current_watts = entry.get("current_watts")
            if current_watts is None:
                continue  # Skip entries without watts

            timestamps.append(float(ts_epoch))
            watts_list.append(float(current_watts))

        if len(timestamps) < 5:
            return PredictionResult(
                predicted_watts=0.0, breach_minutes=None, trend="stable"
            )

        # Normalize timestamps to relative minutes from first reading
        min_timestamp = timestamps[0]
        relative_minutes = [(t - min_timestamp) / 60.0 for t in timestamps]

        # Use numpy.polyfit for linear regression (degree=1, slope in watts/minute)
        coeffs = np.polyfit(relative_minutes, watts_list, 1)
        slope = float(coeffs[0])
        intercept = float(coeffs[1])

        # Predict at next measurement time (1 minute in future from last reading)
        next_relative_minute = relative_minutes[-1] + 1.0
        predicted_watts = float(slope * next_relative_minute + intercept)

        if predicted_watts < 0:
            predicted_watts = 0.0

        # Determine trend based on slope (watts/minute)
        slope_threshold = 10.0
        if slope > slope_threshold:
            trend = "increasing"
        elif slope < -slope_threshold:
            trend = "decreasing"
        else:
            trend = "stable"

        # Calculate breach_minutes only if trend is increasing
        breach_minutes = None
        if trend == "increasing" and slope > 0:
            minutes_to_breach = (max_watts - predicted_watts) / slope
            if minutes_to_breach > 0:
                breach_minutes = int(round(minutes_to_breach))

        return PredictionResult(
            predicted_watts=round(predicted_watts, 1),
            breach_minutes=breach_minutes,
            trend=trend,
        )

    except Exception:
        return PredictionResult(
            predicted_watts=0.0, breach_minutes=None, trend="stable"
        )


async def analyze_emergency_action(
    outlet_id: str,
    current_watts: float,
    max_watts: float,
    participant_context: str | None = None,
) -> EmergencyAnalysis:
    utilization = (current_watts / max_watts * 100.0) if max_watts > 0 else 0.0

    if utilization >= 95:
        severity = "critical"
        minutes = 3
    elif utilization >= 85:
        severity = "high"
        minutes = 8
    elif utilization >= 70:
        severity = "medium"
        minutes = 15
    else:
        severity = "low"
        minutes = 30

    actions: list[EmergencyAction] = []
    if utilization >= 70:
        actions.append(
            EmergencyAction(
                device_name="high-draw-device-1",
                current_outlet_id=outlet_id,
                target_outlet_id="alternate-outlet-a",
                reason="Reduce overload risk by moving one high-draw device.",
                inconvenience_score=35,
            )
        )
    if utilization >= 85:
        actions.append(
            EmergencyAction(
                device_name="high-draw-device-2",
                current_outlet_id=outlet_id,
                target_outlet_id="alternate-outlet-b",
                reason="Second move to quickly drop utilization under safe threshold.",
                inconvenience_score=55,
            )
        )

    context_note = f" Context: {participant_context}" if participant_context else ""
    summary = (
        f"Outlet {outlet_id} is at {utilization:.1f}% utilization and needs "
        f"{len(actions)} mitigation action(s)." + context_note
    )

    return EmergencyAnalysis(
        actions=actions,
        summary=summary,
        severity=severity,
        estimated_resolution_minutes=minutes,
    )
