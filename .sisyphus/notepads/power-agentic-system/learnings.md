# Learnings

## Task 1: Telemetry Service

### Key Patterns Identified
- Firestore collection operations: `get_collection("power_history")` returns collection reference
- Add pattern: `collection.add(dict)` returns tuple `(_, doc_ref)` where we extract `doc_ref.id`
- Query pattern: `.where(field, operator, value)` chains for AND conditions
- Stream pattern: `.stream()` returns iterator of documents; `doc.to_dict()` extracts data
- Sorting: `.order_by("timestamp", direction="DESCENDING")` for desc sort
- Deletion: `doc.reference.delete()` from query stream
- Timestamp format: ISO 8601 UTC with 'Z' suffix: `datetime.now(timezone.utc).isoformat() + "Z"`

### Safe Utilization Calculation
- Pattern from outlets.py line 191: `utilization = current_watts / max_watts if max_watts > 0 else 0`
- Applied same pattern in `log_power_reading()` to handle edge case

### Pydantic Model Style
- Models defined directly in service file (not separate file)
- Use `Field(...)` with `ge=0` for validation
- Descriptions are essential for documentation

## Task 2: Chat Feature Restoration

### WebSocket Pattern (FastAPI)
- ConnectionManager class maintains set of active WebSocket connections
- Pattern: `manager = ConnectionManager()` as module-level instance
- Methods: `connect(websocket, room_id)`, `broadcast(room_id, message)`, `disconnect(websocket, room_id)`
- Broadcasting uses `asyncio.gather(*tasks)` for concurrent sends
- Error handling: try/except around `receive_json()` to catch disconnect exceptions

### Firestore Subcollection Pattern
- Chat rooms stored at: `chat_rooms/{room_id}` (document)
- Messages stored at: `chat_rooms/{room_id}/messages/{message_id}` (subcollection)
- Retrieval: `.collection("messages").stream()` from room document
- Deduplication: Query existing room before creating (return room if found for same participant pair)

### React WebSocket Hook Pattern
- useRef for WebSocket instance (persists across renders without causing re-renders)
- useRef for timeout/retry tracking (max 5 attempts, exponential backoff: 1s, 2s, 4s, 8s, 16s)
- useState for messages[], isConnected, error
- useEffect cleanup: close WebSocket and clear timeouts on unmount
- Message array update: setMessages(prev => [...prev, newMessage]) for immutability

### React Modal State Pattern
- Parent component (NetworkingPanel) tracks selected chat target as state: `{ id, name } | null`
- ChatModal wrapper component receives isOpen, currentUserId, currentUserName, targetUserId, targetUserName, onClose
- useChat hook initialized inside modal only (avoids creating WebSocket if modal closed)
- Modal opens when user clicks "이 사람과 대화해보세요" button on a match

### API Request Pattern (Frontend)
- Helper functions: createChatRoom(p1Id, p2Id), getUserChatRooms(userId)
- Fetch with error handling: `.json().catch(() => null)` for optional response parsing
- Room deduplication on frontend: check existing rooms before creating new

### TypeScript Strict Mode Compliance
- Explicit type annotations for all function parameters (no implicit any)
- Use `type ChatRoom = {...}` for API response types (not interfaces for data)
- Import types explicitly: `import type { ChatRoom } from '@/hooks/useChat'`
- Unused import detection: TS6133 caught by strict mode → must remove or use
