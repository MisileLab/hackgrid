"""Gemini AI service for participant matching analysis"""

import json
import os
from typing import List

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from backend.services.firestore import get_collection, get_document


class MatchResult(BaseModel):
    """Schema for a single match result"""

    participant_id: str = Field(..., description="매칭된 참가자의 ID")
    participant_name: str = Field(..., description="매칭된 참가자의 이름")
    score: int = Field(..., ge=0, le=100, description="매칭 점수 (0-100)")
    explanation: str = Field(..., description="매칭 이유에 대한 한국어 설명")


class MatchingResponse(BaseModel):
    """Schema for Gemini matching analysis response"""

    matches: List[MatchResult] = Field(..., description="Top 3 매칭 결과 리스트")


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


def _gather_target_participant(participant_id: str) -> dict:
    """Gather target participant data from Firestore.

    Args:
        participant_id: Firestore document ID for the participant

    Returns:
        dict: Participant data with id field

    Raises:
        ValueError: If participant not found
    """
    participant_data = get_document("participants", participant_id)
    if not participant_data:
        raise ValueError(f"참가자 '{participant_id}'를 찾을 수 없습니다.")
    participant_data["id"] = participant_id

    # Normalize looking_for to list
    looking_for = participant_data.get("looking_for")
    if isinstance(looking_for, str):
        participant_data["looking_for"] = [looking_for] if looking_for else []
    elif looking_for is None:
        participant_data["looking_for"] = []

    return participant_data


def _gather_candidate_participants(exclude_id: str) -> list[dict]:
    """Gather all participants except the target.

    Args:
        exclude_id: Participant ID to exclude from candidates

    Returns:
        list[dict]: List of candidate participant dicts with id field
    """
    collection = get_collection("participants")
    docs = collection.stream()

    candidates = []
    for doc in docs:
        if doc.id == exclude_id:
            continue
        participant_dict = doc.to_dict() or {}
        participant_dict["id"] = doc.id

        # Normalize looking_for to list
        looking_for = participant_dict.get("looking_for")
        if isinstance(looking_for, str):
            participant_dict["looking_for"] = [looking_for] if looking_for else []
        elif looking_for is None:
            participant_dict["looking_for"] = []

        candidates.append(participant_dict)

    return candidates


async def get_participant_matches(participant_id: str) -> MatchingResponse:
    """Get Gemini-powered Top 3 matching recommendations for a participant.

    Gathers the target participant's profile and all other participants,
    then asks Gemini to analyze and recommend the best 3 matches.

    Args:
        participant_id: Firestore document ID for the target participant

    Returns:
        MatchingResponse: Top 3 matches with scores and Korean explanations

    Raises:
        ValueError: If GEMINI_API_KEY not set or participant not found
        RuntimeError: If Gemini API returns empty response
    """
    client = _get_gemini_client()

    # Gather data
    target = _gather_target_participant(participant_id)
    candidates = _gather_candidate_participants(participant_id)

    if not candidates:
        return MatchingResponse(matches=[])

    # Build candidate summaries for prompt
    candidate_summaries = []
    for c in candidates:
        candidate_summaries.append(
            {
                "id": c.get("id", ""),
                "name": c.get("name", ""),
                "role": c.get("role", ""),
                "skills": c.get("skills", []),
                "interests": c.get("interests", []),
                "looking_for": c.get("looking_for", []),
            }
        )

    prompt = f"""해커톤 참가자 매칭 분석:

대상 참가자: {target.get("name", "")}
- 역할: {target.get("role", "")}
- 스킬: {", ".join(target.get("skills", []))}
- 관심사: {", ".join(target.get("interests", []))}
- 찾는 파트너: {", ".join(target.get("looking_for", []))}

후보 참가자들:
{json.dumps(candidate_summaries, ensure_ascii=False, indent=2)}

위 후보들 중 대상 참가자와 가장 잘 맞는 최대 3명을 선정하고,
각각에 대해 왜 매칭되는지 한국어로 설명해주세요.

매칭 점수는 0-100 사이로, 스킬 보완성과 관심사 유사성을 기준으로 계산하세요.

규칙:
1. 각 매칭 결과에 participant_id, participant_name, score, explanation을 포함하세요.
2. participant_id와 participant_name은 후보 참가자 데이터에서 정확히 가져오세요.
3. score는 0-100 사이 정수입니다.
4. explanation은 한국어로 2-3문장으로 작성하세요.
5. 후보가 3명 미만이면 가능한 만큼만 반환하세요.
6. score가 높은 순서대로 정렬하세요."""

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=MatchingResponse,
        ),
    )

    if not response.text:
        raise RuntimeError("Gemini API 응답이 비어있습니다.")

    result = MatchingResponse.model_validate_json(response.text)
    return result
