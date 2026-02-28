"""Gemini AI service for power distribution recommendations"""

import json
import os
from typing import List

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from backend.services.firestore import get_collection, get_document


class PowerRecommendation(BaseModel):
    """Schema for Gemini power distribution recommendation"""

    recommendations: List[str] = Field(
        ...,
        description="List of specific power redistribution recommendations in Korean",
    )
    explanation: str = Field(
        ..., description="Overall explanation of the recommendation strategy in Korean"
    )


def _get_gemini_client() -> genai.Client:
    """Initialize and return Gemini client.

    Returns:
        genai.Client: Initialized Gemini client

    Raises:
        ValueError: If GEMINI_API_KEY is not set
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "GEMINI_API_KEY 환경 변수가 설정되지 않았습니다. "
            "https://aistudio.google.com/app/apikey 에서 API 키를 발급받으세요."
        )
    return genai.Client(api_key=api_key)


def _gather_outlet_context(outlet_id: str) -> tuple[dict, list[dict]]:
    """Gather outlet and its connected devices from Firestore.

    Args:
        outlet_id: Firestore document ID for the outlet

    Returns:
        Tuple of (outlet_data, devices_list)

    Raises:
        ValueError: If outlet not found
    """
    outlet_data = get_document("outlets", outlet_id)
    if not outlet_data:
        raise ValueError(f"콘센트 '{outlet_id}'를 찾을 수 없습니다.")
    outlet_data["id"] = outlet_id

    # Get devices connected to this outlet
    devices_collection = get_collection("devices")
    devices_query = devices_collection.where("outlet_id", "==", outlet_id)
    devices_docs = devices_query.stream()

    devices = []
    for doc in devices_docs:
        device_dict = doc.to_dict() or {}
        device_dict["id"] = doc.id
        devices.append(device_dict)

    return outlet_data, devices


def _gather_all_outlets_context() -> tuple[list[dict], list[dict]]:
    """Gather all outlets and devices for full context.

    Returns:
        Tuple of (all_outlets, all_devices)
    """
    outlets_collection = get_collection("outlets")
    outlets_docs = outlets_collection.stream()

    all_outlets = []
    for doc in outlets_docs:
        outlet_dict = doc.to_dict() or {}
        outlet_dict["id"] = doc.id
        all_outlets.append(outlet_dict)

    devices_collection = get_collection("devices")
    devices_docs = devices_collection.stream()

    all_devices = []
    for doc in devices_docs:
        device_dict = doc.to_dict() or {}
        device_dict["id"] = doc.id
        all_devices.append(device_dict)

    return all_outlets, all_devices


async def get_power_recommendation(outlet_id: str) -> PowerRecommendation:
    """Get Gemini-powered recommendation for power redistribution.

    Gathers context about the specified outlet and all other outlets,
    then asks Gemini to recommend optimal device redistribution.

    Args:
        outlet_id: Firestore document ID for the target outlet

    Returns:
        PowerRecommendation: Structured recommendations in Korean

    Raises:
        ValueError: If GEMINI_API_KEY not set or outlet not found
        Exception: If Gemini API call fails
    """
    client = _get_gemini_client()

    # Gather context
    target_outlet, target_devices = _gather_outlet_context(outlet_id)
    all_outlets, all_devices = _gather_all_outlets_context()

    # Calculate current watts for target
    target_current_watts = sum(d.get("watts", 0) for d in target_devices)
    target_max_watts = target_outlet.get("max_watts", 0)

    # Build per-outlet summary for context
    outlet_summaries = []
    for outlet in all_outlets:
        oid = outlet.get("id", "")
        connected = [d for d in all_devices if d.get("outlet_id") == oid]
        used = sum(d.get("watts", 0) for d in connected)
        max_w = outlet.get("max_watts", 0)
        util = (used / max_w * 100) if max_w > 0 else 0
        outlet_summaries.append(
            {
                "id": oid,
                "name": outlet.get("name", oid),
                "zone": outlet.get("zone", ""),
                "current_watts": used,
                "max_watts": max_w,
                "utilization_pct": round(util, 1),
                "device_count": len(connected),
                "devices": [
                    {
                        "name": d.get("name", ""),
                        "type": d.get("type", ""),
                        "watts": d.get("watts", 0),
                    }
                    for d in connected
                ],
            }
        )

    prompt = f"""당신은 해커톤 현장의 전력 관리 AI 전문가입니다.

아래는 해커톤 현장의 콘센트 및 기기 현황입니다.

## 대상 콘센트 (과부하 또는 점검 대상)
- 이름: {target_outlet.get("name", outlet_id)}
- 구역: {target_outlet.get("zone", "N/A")}
- 현재 사용량: {target_current_watts}W / {target_max_watts}W ({(target_current_watts / target_max_watts * 100) if target_max_watts > 0 else 0:.0f}%)
- 연결된 기기 수: {len(target_devices)}개

## 전체 콘센트 현황
{json.dumps(outlet_summaries, ensure_ascii=False, indent=2)}

## 요청
위 콘센트 현황을 분석하여, 대상 콘센트의 전력 부하를 최적화하기 위한 구체적인 기기 재배치 추천을 해주세요.

규칙:
1. 각 추천은 구체적으로 "어떤 기기를" "어디로" 옮길지 명시하세요.
2. 여유 용량이 있는 콘센트로 재배치를 추천하세요.
3. 같은 구역 내 이동을 우선하세요.
4. 모든 응답은 한국어로 작성하세요.
5. 추천 사항은 최소 1개 이상 제공하세요."""

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=PowerRecommendation,
        ),
    )

    if not response.text:
        raise RuntimeError("Gemini API 응답이 비어있습니다.")

    result = PowerRecommendation.model_validate_json(response.text)
    return result
