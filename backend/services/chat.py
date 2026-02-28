"""Chat service for HackGrid networking"""

from datetime import datetime, timezone
from typing import List, Optional
import uuid
from pydantic import BaseModel, Field
from firebase_admin import firestore

class MessageResponse(BaseModel):
    """Message response schema"""
    id: str
    room_id: str
    sender_id: str
    sender_name: str
    content: str
    created_at: str

class RoomResponse(BaseModel):
    """Chat room response schema"""
    id: str
    participants: List[str]
    created_at: str
    last_message: Optional[str] = None
    last_message_at: Optional[str] = None

async def create_chat_room(participant1_id: str, participant2_id: str) -> RoomResponse:
    """Create or get existing chat room between two participants"""
    db = firestore.client()
    
    # Check if room already exists
    query = db.collection("chat_rooms").where(
        "participants", "==", [participant1_id, participant2_id]
    ).stream()
    
    for doc in query:
        return RoomResponse(
            id=doc.id,
            participants=doc.get("participants"),
            created_at=doc.get("created_at"),
            last_message=doc.get("last_message"),
            last_message_at=doc.get("last_message_at")
        )
    
    # Also check reverse order
    query = db.collection("chat_rooms").where(
        "participants", "==", [participant2_id, participant1_id]
    ).stream()
    
    for doc in query:
        return RoomResponse(
            id=doc.id,
            participants=doc.get("participants"),
            created_at=doc.get("created_at"),
            last_message=doc.get("last_message"),
            last_message_at=doc.get("last_message_at")
        )
    
    # Create new room
    now = datetime.now(timezone.utc).isoformat() + "Z"
    room_data = {
        "participants": [participant1_id, participant2_id],
        "created_at": now,
        "last_message": None,
        "last_message_at": None
    }
    
    _, doc_ref = db.collection("chat_rooms").add(room_data)
    
    return RoomResponse(
        id=doc_ref.id,
        participants=[participant1_id, participant2_id],
        created_at=now,
        last_message=None,
        last_message_at=None
    )

async def get_chat_room(room_id: str) -> Optional[RoomResponse]:
    """Get chat room details"""
    db = firestore.client()
    doc = db.collection("chat_rooms").document(room_id).get()
    
    if not doc.exists:
        return None
    
    data = doc.to_dict()
    return RoomResponse(
        id=doc.id,
        participants=data.get("participants", []),
        created_at=data.get("created_at"),
        last_message=data.get("last_message"),
        last_message_at=data.get("last_message_at")
    )

async def get_user_chat_rooms(user_id: str) -> List[RoomResponse]:
    """Get all chat rooms for a user"""
    db = firestore.client()
    
    query = db.collection("chat_rooms").where(
        "participants", "array-contains", user_id
    ).stream()
    
    rooms = []
    for doc in query:
        data = doc.to_dict()
        rooms.append(RoomResponse(
            id=doc.id,
            participants=data.get("participants", []),
            created_at=data.get("created_at"),
            last_message=data.get("last_message"),
            last_message_at=data.get("last_message_at")
        ))
    
    return rooms

async def save_message(
    room_id: str,
    sender_id: str,
    sender_name: str,
    content: str
) -> MessageResponse:
    """Save a message to a chat room"""
    db = firestore.client()
    now = datetime.now(timezone.utc).isoformat() + "Z"
    
    message_data = {
        "room_id": room_id,
        "sender_id": sender_id,
        "sender_name": sender_name,
        "content": content,
        "created_at": now
    }
    
    _, doc_ref = db.collection("chat_rooms").document(room_id).collection("messages").add(message_data)
    
    # Update room's last message
    db.collection("chat_rooms").document(room_id).update({
        "last_message": content,
        "last_message_at": now
    })
    
    return MessageResponse(
        id=doc_ref.id,
        room_id=room_id,
        sender_id=sender_id,
        sender_name=sender_name,
        content=content,
        created_at=now
    )

async def get_messages(room_id: str, limit: int = 50) -> List[MessageResponse]:
    """Get messages from a chat room"""
    db = firestore.client()
    
    query = db.collection("chat_rooms").document(room_id).collection("messages").order_by(
        "created_at", direction="ASCENDING"
    ).limit(limit).stream()
    
    messages = []
    for doc in query:
        data = doc.to_dict()
        messages.append(MessageResponse(
            id=doc.id,
            room_id=data.get("room_id"),
            sender_id=data.get("sender_id"),
            sender_name=data.get("sender_name"),
            content=data.get("content"),
            created_at=data.get("created_at")
        ))
    
    return messages
