"""Participant profile registration and management API for HackGrid"""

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
from backend.services.matching import MatchingResponse, get_participant_matches


# Pydantic Models
class ParticipantCreate(BaseModel):
    """Schema for creating a new participant"""

    name: str = Field(..., min_length=1, description="Participant name")
    role: str = Field(
        ..., description="Role: developer, designer, pm, hardware, ai, other"
    )
    skills: List[str] = Field(
        default_factory=list, description="List of technical skills"
    )
    interests: List[str] = Field(
        default_factory=list, description="List of interests/domains"
    )
    looking_for: List[str] = Field(
        default_factory=list, description="Looking for teammates with these skills"
    )


class ParticipantResponse(BaseModel):
    """Schema for participant response"""

    id: str = Field(..., description="Participant ID")
    name: str
    role: str
    skills: List[str]
    interests: List[str]
    looking_for: List[str]
    created_at: Optional[str] = None


class ParticipantListResponse(BaseModel):
    """Schema for participant list response"""

    participants: List[ParticipantResponse]
    total: int = Field(..., description="Total number of participants")


# Router
router = APIRouter(prefix="/participants", tags=["participants"])


@router.post(
    "/", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED
)
async def register_participant(participant: ParticipantCreate) -> ParticipantResponse:
    """
    Register a new participant.

    Args:
        participant: Participant registration data

    Returns:
        Created participant with ID

    Raises:
        HTTPException: If participant creation fails
    """
    try:
        participant_data = {
            "name": participant.name,
            "role": participant.role,
            "skills": participant.skills,
            "interests": participant.interests,
            "looking_for": participant.looking_for,
            "created_at": datetime.now(timezone.utc).isoformat() + "Z",
        }
        participant_id = add_document("participants", participant_data)
        return ParticipantResponse(
            id=participant_id,
            name=participant.name,
            role=participant.role,
            skills=participant.skills,
            interests=participant.interests,
            looking_for=participant.looking_for,
            created_at=participant_data["created_at"],
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register participant: {str(e)}",
        )


@router.get("/", response_model=ParticipantListResponse)
async def list_participants() -> ParticipantListResponse:
    """
    Get list of all registered participants.

    Returns:
        List of participants with total count
    """
    try:
        collection = get_collection("participants")
        docs = collection.stream()

        participants = []
        for doc in docs:
            participant_dict = doc.to_dict() or {}
            participant_dict["id"] = doc.id
            # Normalize looking_for: convert string to list, handle missing/null
            looking_for = participant_dict.get("looking_for")
            if isinstance(looking_for, str):
                participant_dict["looking_for"] = [looking_for] if looking_for else []
            elif looking_for is None:
                participant_dict["looking_for"] = []
            participants.append(ParticipantResponse(**participant_dict))

        return ParticipantListResponse(
            participants=participants,
            total=len(participants),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve participants: {str(e)}",
        )


@router.get("/{participant_id}", response_model=ParticipantResponse)
async def get_participant(participant_id: str) -> ParticipantResponse:
    """
    Get a specific participant by ID.

    Args:
        participant_id: Participant ID

    Returns:
        Participant details

    Raises:
        HTTPException: 404 if participant not found, 500 if retrieval fails
    """
    try:
        participant_dict = get_document("participants", participant_id)
        if not participant_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Participant '{participant_id}' not found",
            )
        participant_dict["id"] = participant_id
        # Normalize looking_for: convert string to list, handle missing/null
        looking_for = participant_dict.get("looking_for")
        if isinstance(looking_for, str):
            participant_dict["looking_for"] = [looking_for] if looking_for else []
        elif looking_for is None:
            participant_dict["looking_for"] = []
        return ParticipantResponse(**participant_dict)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve participant: {str(e)}",
        )


@router.delete("/{participant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_participant(participant_id: str):
    """
    Delete a participant by ID.

    Args:
        participant_id: Participant ID

    Raises:
        HTTPException: 404 if participant not found, 500 if deletion fails
    """
    try:
        participant_dict = get_document("participants", participant_id)
        if not participant_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Participant '{participant_id}' not found",
            )
        delete_document("participants", participant_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete participant: {str(e)}",
        )


@router.get("/{participant_id}/matches", response_model=MatchingResponse)
async def get_matches(participant_id: str) -> MatchingResponse:
    """
    Get Top 3 matching recommendations for a participant using Gemini AI.

    Args:
        participant_id: Participant ID

    Returns:
        Top 3 matches with scores and Korean explanations

    Raises:
        HTTPException: 404 if participant not found, 400 if API key missing, 500 if analysis fails
    """
    try:
        result = await get_participant_matches(participant_id)
        return result
    except ValueError as e:
        error_msg = str(e)
        if "찾을 수 없습니다" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_msg,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"매칭 분석 중 오류가 발생했습니다: {str(e)}",
        )
