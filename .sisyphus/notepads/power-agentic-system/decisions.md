# Decisions

## Task 1: Telemetry Service Design

### Query-Based Cleanup Strategy
- **Decision**: Implement explicit cleanup using Firestore query + delete loop
- **Rationale**: Firestore TTL has 24-72hr eventual consistency lag; for 1-hour rolling window need immediate cleanup
- **Implementation**: Query `timestamp < (now - hours)`, iterate docs, call `doc.reference.delete()`

### Timestamp Format Choice
- **Decision**: ISO 8601 UTC + 'Z': `datetime.now(timezone.utc).isoformat() + "Z"`
- **Rationale**: Lexicographically sortable; matches codebase convention (verified in outlets.py:92, power.py)
- **Benefit**: String comparison in Firestore works correctly for time ranges

### PowerReading Denormalization
- **Decision**: Store utilization in document, not computed on query
- **Rationale**: Avoids recalculation on every query; matches Alert model pattern in power.py
- **Trade-off**: Slightly larger documents vs faster reads

### No Outlet Validation in Service Layer
- **Decision**: Skip outlet existence checks in `log_power_reading()`
- **Rationale**: Simulator/router will validate outlet exists before calling; keep service focused on storage

## Task 2: Chat Feature Restoration

### Mirror Source Repo Exactly (No Redesign)
- **Decision**: Copy chat implementation from `/Users/misile/repos/hackgrid` verbatim
- **Rationale**: Restore functionality as it exists; avoid scope creep of redesign/refactoring
- **Implementation**: Line-for-line copying of backend and frontend logic
- **Verification**: Matched exact Korean UI text, API patterns, WebSocket structure

### Backend ConnectionManager as Module-Level Singleton
- **Decision**: Create `manager = ConnectionManager()` at module level in routers/chat.py
- **Rationale**: Singleton ensures all WebSocket connections route through same manager
- **Trade-off**: Module-level state; not dependency-injected (acceptable for single app instance)

### Frontend ChatModal IIFE Pattern
- **Decision**: Wrap ChatModal in IIFE conditional render in parent component
- **Rationale**: Avoids multiple ChatModal instances; centralizes open/close logic in parent state
- **Pattern**: `{chatTarget && selectedParticipantId ? (() => { ... return <ChatModal /> })() : null}`
- **Alternative Considered**: Lift state to modal (rejected—adds complexity)

### No Room Participant Ordering Assumption
- **Decision**: Store participants as ordered array `[user1_id, user2_id]` in Firestore
- **Rationale**: Simplifies deduplication (exact match of sorted IDs identifies same room)
- **Implementation**: No sorting needed in createChatRoom—assumed input already ordered

### Import Cleanup for TypeScript Strict Mode
- **Decision**: Remove unused imports caught by TS6133
- **Rationale**: Strict mode enforces `noUnusedLocals=true` in tsconfig
- **Applied to**: Removed `ChatRoom` type import from NetworkingPanel (not used, type inferred)

### No Chat Authentication Layer
- **Decision**: Skip OAuth/auth checks at chat router level
- **Rationale**: Parent app already enforces auth at mounting; assume authenticated user
- **Implication**: Do NOT expose chat endpoints without parent-level auth middleware

### Firestore Async Operations (Per-Function Client)
- **Decision**: Create new Firestore client in each service function (not singleton)
- **Rationale**: Matches existing codebase pattern (see outlets.py, power.py)
- **Note**: Performance anti-pattern identified in AGENTS.md; acceptable for MVP scope
