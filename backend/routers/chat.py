"""Chat room and messaging API for HackGrid networking"""

from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from backend.services.chat import (
    create_chat_room,
    get_chat_room,
    get_user_chat_rooms,
    save_message,
    get_messages,
)

# Pydantic Models
class CreateRoomRequest(BaseModel):
    """Request to create a chat room"""
    participant1_id: str = Field(..., description="First participant ID")
    participant2_id: str = Field(..., description="Second participant ID")

class SendMessageRequest(BaseModel):
    """Request to send a message"""
    sender_id: str = Field(..., description="Sender user ID")
    sender_name: str = Field(..., description="Sender display name")
    content: str = Field(..., min_length=1, description="Message content")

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

class RoomListResponse(BaseModel):
    """Chat rooms list response"""
    rooms: List[RoomResponse]

class MessageListResponse(BaseModel):
    """Messages list response"""
    messages: List[MessageResponse]

# Connection Manager for WebSocket
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, websocket: WebSocket, room_id: str):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, room_id: str):
        if room_id in self.active_connections:
            self.active_connections[room_id].remove(websocket)
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]
    
    async def broadcast(self, room_id: str, message: dict):
        if room_id in self.active_connections:
            for connection in self.active_connections[room_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass

manager = ConnectionManager()

# Router
router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/rooms", response_model=RoomResponse)
async def create_room(request: CreateRoomRequest):
    """Create or get existing chat room between two participants"""
    room = await create_chat_room(request.participant1_id, request.participant2_id)
    return room

@router.get("/rooms/{room_id}", response_model=RoomResponse)
async def get_room(room_id: str):
    """Get chat room details"""
    room = await get_chat_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room

@router.get("/rooms/user/{user_id}", response_model=RoomListResponse)
async def get_user_rooms(user_id: str):
    """Get all chat rooms for a user"""
    rooms = await get_user_chat_rooms(user_id)
    return RoomListResponse(rooms=rooms)

@router.get("/rooms/{room_id}/messages", response_model=MessageListResponse)
async def get_room_messages(room_id: str):
    """Get messages in a room"""
    messages = await get_messages(room_id)
    return MessageListResponse(messages=messages)

@router.post("/rooms/{room_id}/messages", response_model=MessageResponse)
async def post_message(room_id: str, request: SendMessageRequest):
    """Post a message to a room"""
    message = await save_message(
        room_id=room_id,
        sender_id=request.sender_id,
        sender_name=request.sender_name,
        content=request.content
    )
    
    # Broadcast to connected users
    await manager.broadcast(room_id, {
        "type": "message",
        "data": message
    })
    
    return message

@router.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str):
    """WebSocket endpoint for real-time chat"""
    await manager.connect(websocket, room_id)
    try:
        while True:
            data = await websocket.receive_json()
            message = await save_message(
                room_id=room_id,
                sender_id=data.get("sender_id"),
                sender_name=data.get("sender_name"),
                content=data.get("content")
            )
            await manager.broadcast(room_id, {
                "type": "message",
                "data": message
            })
    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id)
