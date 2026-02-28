# Issues

## Chat Feature Deployment & Testing

### Known Limitations & Testing Recommendations

#### WebSocket Connection Handling
- **Issue**: WebSocket connections not authenticated at chat router level
- **Mitigation**: Parent app (NetworkingPanel mount) enforces authentication
- **Testing**: Verify auth middleware present before exposing chat endpoints in production
- **Recommendation**: Add OAuth bearer token validation in websocket_endpoint before accepting connection

#### Firestore Subcollection Queries
- **Issue**: No pagination implemented for message history
- **Current**: Hardcoded limit=50 in get_messages()
- **Recommendation**: Add offset/limit parameters to API; implement cursor-based pagination for large rooms

#### Room Deduplication Edge Case
- **Issue**: Participant order matters for room lookup (searches both [p1, p2] and [p2, p1])
- **Current**: Works but queries twice if no exact match found
- **Optimization**: Sort IDs before storing to ensure deterministic order (e.g., `sorted([p1_id, p2_id])`)

#### Frontend TypeScript Strict Mode
- **Issue**: Strict mode (noUnusedLocals=true) requires cleanup of all imports
- **Lesson Learned**: Check `tsconfig.json` for strict settings when adding new imports
- **Testing**: Run `yarn build` before committing to catch import violations

#### Per-Function Firestore Clients
- **Issue**: New Firestore client created in each service function (performance anti-pattern)
- **Current**: Acceptable for MVP; matches existing codebase style
- **Future**: Refactor to singleton if chat service scales to high message volume

### Testing Checklist

- [ ] Create chat room via POST /api/chat/rooms → returns same room on duplicate call
- [ ] Fetch user's chat rooms → lists all rooms where user is participant
- [ ] Send message via POST → broadcasts to connected WebSocket clients
- [ ] WebSocket connect → receives historical messages on join
- [ ] WebSocket disconnect → handled gracefully by ConnectionManager
- [ ] NetworkingPanel → chat button opens modal with correct participant IDs
- [ ] ChatPanel → messages display with timestamps, auto-scroll on new message
- [ ] Firestore schema → verify chat_rooms collection and messages subcollection structure
- [ ] CORS → verify frontend can reach backend chat endpoints

### Deployment Prerequisites

1. **Firestore Setup**:
   - Collection `chat_rooms` must exist (auto-created on first write)
   - Enable Firestore read/write access in security rules for authenticated users

2. **Environment**:
   - GOOGLE_APPLICATION_CREDENTIALS set (GCP service account JSON)
   - Firestore project ID configured in firebase_admin initialization

3. **Frontend Build**:
   - Run `yarn build` in frontend/ to verify TypeScript compilation
   - Dist artifacts should be served by backend static mount

4. **Backend Runtime**:
   - Python 3.14+ required (uv package manager)
   - FastAPI with uvicorn (production: use Gunicorn or similar)
   - WebSocket support required (uvicorn has native support)

### Performance Considerations

- WebSocket connections held in-memory (ConnectionManager dict)
- Each message triggers Firestore write + broadcast to connected clients
- Consider rate limiting on message endpoint for production
- Consider batch writes if message volume > 100 msgs/min per room

### Security Review Items

- [ ] Chat router requires parent-level authentication
- [ ] WebSocket endpoint should validate participant membership (optional; currently open)
- [ ] Firestore security rules restrict message access to room participants
- [ ] Frontend doesn't expose API keys (check .env handling)
- [ ] No sensitive data logged in error messages

