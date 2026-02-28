# Emergency Power Response System

## TL;DR
> **Summary**: Gemini를 활용한 긴급 전력 조치 시스템. 실시간 센서 데이터를 수신하고, 예측 기반 이상 징후 감지 시 Gemini가 "최소 불편" 조치를 제안. 관리자 승인 후 화면에 표시.
> **Deliverables**: WebSocket 센서 수신, 선형 예측, Gemini 조치 제안, 승인 UI, 실시간 대시보드
> **Effort**: Short (해커톤 당일 완료 목표)
> **Parallel**: YES - 3 waves
> **Critical Path**: 센서 WebSocket → 예측 엔진 → Gemini 조치 → 승인 UI

## Context
### Original Request
Gemini 3 Seoul Offline Hackathon(오늘 2/28) 제출용. 실시간 센서 데이터를 받아 예측치와 비교, 이상 시 Gemini가 참가자 불편을 최소화하는 조치를 제안하는 시스템.

### Interview Summary
- **실행 모드**: 관리자 승인 후 화면 표시 (DB 업데이트 없음)
- **데이터 수신**: WebSocket (시뮬레이터에서 전송)
- **예측**: 하이브리드 (선형 예측 + Gemini 이상징후 해석)
- **시뮬레이터**: 다른 AI 담당, 제외
- **테스트**: Tests-after (시간 제약)

### Metis Review (gaps addressed)
- **시뮬레이터 포맷 미정**: 유연한 스키마로 설계, 기본 포맷 정의
- **Gemini 지연시간**: Debouncing 적용 (최소 30초 cooldown)
- **WebSocket Proxy**: Vite에 `/ws` 프록시 추가 필요
- **Firestore 과부하**: 센서 데이터는 in-memory buffer만, Firestore write 안 함
- **이상 징후 판단**: Hysteresis 적용 (80% 트리거, 70% 해제)

## Work Objectives
### Core Objective
Gemini 3 Seoul Hackathon 심사 기준(데모 50%, 임팩트 25%, 창의성 15%, 피치 10%)에 최적화된 작동하는 긴급 전력 조치 시스템 구축.

### Deliverables
1. `backend/routers/emergency.py` - 센서 WebSocket, 상태 API, 승인 API
2. `backend/services/emergency.py` - 예측 엔진, Gemini 조치 제안
3. `frontend/src/components/EmergencyPanel.tsx` - 긴급 대응 UI
4. `frontend/src/hooks/useEmergency.ts` - WebSocket 훅
5. `frontend/vite.config.ts` - WebSocket 프록시 추가
6. `frontend/src/App.tsx` - 긴급 대응 탭 추가

### Definition of Done (verifiable conditions with commands)
```bash
# 1. 센서 WebSocket 작동
python3 -c "import asyncio,websockets,json; asyncio.run((lambda:None)())" # placeholder

# 2. Gemini 조치 제안
curl -X POST http://localhost:8000/api/emergency/analyze -d '{"outlet_id":"test"}'

# 3. 승인 API
curl -X POST http://localhost:8000/api/emergency/actions/test-id/approve

# 4. 프론트엔드 빌드
cd frontend && yarn build
```

### Must Have
- WebSocket 센서 수신 (외부 시뮬레이터 연동)
- 선형 예측 (numpy.polyfit)
- Gemini 조치 제안 (한국어, JSON 스키마)
- 관리자 승인 UI
- 실시간 대시보드 업데이트

### Must NOT Have (guardrails, AI slop patterns, scope boundaries)
- ❌ 센서 데이터 Firestore 저장 (in-memory만)
- ❌ 과거 데이터 그래프/차트
- ❌ 사용자 인증/권한
- ❌ 이메일/SMS 알림
- ❌ 복잡한 예측 모델 (ARIMA, ML)
- ❌ 자동 실행 (승인 필수)
- ❌ Firestore client singleton 리팩터링

## Verification Strategy
> ZERO HUMAN INTERVENTION — all verification is agent-executed.
- Test decision: Tests-after + manual QA scenarios
- QA policy: Every task has agent-executed scenarios
- Evidence: .sisyphus/evidence/task-{N}-{slug}.{ext}

## Execution Strategy
### Parallel Execution Waves
> Target: 5-8 tasks per wave.

**Wave 1: Backend Core** (병렬 가능)
- 센서 WebSocket endpoint
- 대시보드 WebSocket broadcast
- 선형 예측 엔진
- 상태 API

**Wave 2: Gemini Integration** (Wave 1 완료 후)
- Gemini 긴급 조치 프롬프트
- 조치 제안 API
- 승인/거부 API
- Pending actions 관리

**Wave 3: Frontend** (Wave 1 완료 후, Wave 2와 병렬 가능)
- useEmergency 훅
- EmergencyPanel 컴포넌트
- App.tsx 탭 추가
- Vite proxy 설정

### Dependency Matrix
| Task | Blocks | Blocked By |
|------|--------|------------|
| 센서 WebSocket | 대시보드 WS, 예측 엔진 | - |
| 대시보드 WS | EmergencyPanel | 센서 WebSocket |
| 예측 엔진 | Gemini 조치 API | 센서 WebSocket |
| 상태 API | EmergencyPanel | 센서 WebSocket |
| Gemini 조치 API | 승인 API, EmergencyPanel | 예측 엔진 |
| 승인 API | EmergencyPanel | Gemini 조치 API |
| useEmergency 훅 | EmergencyPanel | 대시보드 WS |
| EmergencyPanel | - | useEmergency, 상태 API |
| Vite proxy | - | - |

### Agent Dispatch Summary
- Wave 1: 4 tasks → backend/ 서비스 중심
- Wave 2: 4 tasks → Gemini 통합 중심
- Wave 3: 4 tasks → frontend/ 중심

## TODOs
> Implementation + Test = ONE task. Never separate.
> EVERY task MUST have: Agent Profile + Parallelization + QA Scenarios.

### Wave 1: Backend Core
- [x] 1. 센서 WebSocket Endpoint 구현

  **What to do**:
  - `backend/routers/emergency.py` 생성
  - `ws /api/emergency/ws/sensor` 엔드포인트
  - ConnectionManager 패턴 (`backend/routers/chat.py:67-90` 참조)
  - 센서 데이터 스키마: `{outlet_id: str, current_watts: float, max_watts: float, timestamp: str}`
  - 수신 데이터를 in-memory buffer에 저장 (`collections.deque(maxlen=30)` per outlet)
  - 데이터 수신 시 `dashboard` WebSocket으로 broadcast

  **Must NOT do**: Firestore에 센서 데이터 저장

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: WebSocket 패턴이 이미 존재, 복제 후 수정
  - Skills: [] — Reason: 기존 패턴 참조만으로 충분

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: Task 2, 3, 4 | Blocked By: none

  **References**:
  - Pattern: `backend/routers/chat.py:67-90` — ConnectionManager 클래스 복제
  - Pattern: `backend/routers/chat.py:92-108` — WebSocket endpoint 구조
  - Type: `backend/routers/chat.py:ChatMessage` — Pydantic 메시지 모델 참조

  **Acceptance Criteria**:
  - [ ] `ws://localhost:8000/api/emergency/ws/sensor` 연결 가능
  - [ ] JSON 메시지 수신 후 `{status: "received"}` 응답
  - [ ] 수신 데이터가 in-memory buffer에 저장됨

  **QA Scenarios**:
  ```
  Scenario: 센서 데이터 수신
    Tool: interactive_bash
    Steps: 
      1. Backend 실행: uv run uvicorn backend.main:app --reload --port 8000
      2. Python으로 ws://localhost:8000/api/emergency/ws/sensor 연결
      3. {"outlet_id":"test-1","current_watts":850,"max_watts":1000,"timestamp":"2026-02-28T12:00:00Z"} 전송
    Expected: {"status":"received"} 응답
    Evidence: .sisyphus/evidence/task-1-sensor-ws.txt
  ```

  **Commit**: YES | Message: `feat(emergency): add sensor websocket endpoint` | Files: `backend/routers/emergency.py`

- [x] 2. 대시보드 WebSocket Broadcast 구현

  **What to do**:
  - `ws /api/emergency/ws/dashboard` 엔드포인트
  - 센서 데이터 수신 시 모든 dashboard 연결에 broadcast
  - 연결 시 현재 상태(모든 outlet 요약) 전송
  - 메시지 포맷: `{type: "update"|"alert", outlet_id, current_watts, utilization, prediction, timestamp}`

  **Must NOT do**: 센서 WebSocket과 같은 엔드포인트 사용

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: Task 1의 ConnectionManager 재사용

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: Task 9 | Blocked By: Task 1

  **References**:
  - Pattern: `backend/routers/chat.py:81-86` — broadcast 메서드

  **Acceptance Criteria**:
  - [ ] Dashboard WebSocket 연결 시 현재 상태 전송
  - [ ] 센서 데이터 수신 시 broadcast 됨

  **QA Scenarios**:
  ```
  Scenario: 대시보드 연결 시 상태 수신
    Tool: interactive_bash
    Steps: ws://localhost:8000/api/emergency/ws/dashboard 연결
    Expected: 현재 outlet 상태 JSON 수신
    Evidence: .sisyphus/evidence/task-2-dashboard-ws.txt
  ```

  **Commit**: YES | Message: `feat(emergency): add dashboard websocket broadcast` | Files: `backend/routers/emergency.py`

- [x] 3. 선형 예측 엔진 구현

  **What to do**:
  - `backend/services/emergency.py` 생성
  - `predict_breach(outlet_id: str, history: deque) -> dict` 함수
  - `numpy.polyfit(timestamps, watts, 1)` 사용
  - 결과: `{predicted_watts: float, breach_minutes: int | None, trend: "increasing"|"stable"|"decreasing"}`
  - 예측은 최소 5개 데이터 포인트가 있을 때만 수행

  **Must NOT do**: scipy, statsmodels, ML 라이브러리 import

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: numpy 단일 함수 사용

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: Task 5 | Blocked By: Task 1

  **References**:
  - External: numpy.polyfit docs — https://numpy.org/doc/stable/reference/generated/numpy.polyfit.html

  **Acceptance Criteria**:
  - [ ] 5개 이상 데이터로 trend 계산
  - [ ] breach_minutes = (max_watts - predicted) / slope (양수일 때만)

  **QA Scenarios**:
  ```
  Scenario: 증가 추세 예측
    Tool: interactive_bash
    Steps: 10개 데이터 {600, 650, 700, 750, 800, 850, 900, 950, 1000, 1050} 전송 후 상태 확인
    Expected: breach_minutes가 양수로 반환
    Evidence: .sisyphus/evidence/task-3-prediction.txt
  ```

  **Commit**: YES | Message: `feat(emergency): add linear prediction engine` | Files: `backend/services/emergency.py`

- [ ] 4. 상태 API 구현

  **What to do**:
  - `GET /api/emergency/status` — 모든 outlet 상태 반환
  - `GET /api/emergency/outlets/{outlet_id}` — 단일 outlet 상태
  - 응답: `{outlets: [{outlet_id, name, current_watts, max_watts, utilization, predicted_breach_minutes, trend, last_update}]}`
  - Hysteresis: alert 상태는 80% 이상에서 트리거, 70% 이하에서 해제

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: 단순 REST endpoint

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: Task 9 | Blocked By: Task 1

  **References**:
  - Pattern: `backend/routers/power.py:11-41` — APIRouter 패턴
  - Pattern: `backend/services/power.py:41-125` — 알림 로직 참조

  **Acceptance Criteria**:
  - [ ] `GET /api/emergency/status` 200 OK
  - [ ] 각 outlet에 prediction 포함

  **QA Scenarios**:
  ```
  Scenario: 상태 조회
    Tool: Bash
    Steps: curl http://localhost:8000/api/emergency/status
    Expected: {"outlets": [...], "has_alerts": true/false}
    Evidence: .sisyphus/evidence/task-4-status-api.txt
  ```

  **Commit**: YES | Message: `feat(emergency): add status API endpoints` | Files: `backend/routers/emergency.py, backend/services/emergency.py`

### Wave 2: Gemini Integration

- [ ] 5. Gemini 긴급 조치 프롬프트 구현

  **What to do**:
  - `backend/services/emergency.py`에 Gemini 호출 추가
  - Pydantic 스키마 정의:
    ```python
    class EmergencyAction(BaseModel):
        device_name: str
        current_outlet_id: str
        target_outlet_id: str
        reason: str
        inconvenience_score: int  # 0-100, 낮을수록 불편 적음

    class EmergencyResponse(BaseModel):
        actions: List[EmergencyAction]
        summary: str
        severity: Literal["warning", "critical", "emergency"]
        estimated_resolution_minutes: int
    ```
  - 프롬프트: 한국어, context에 모든 outlet 정보 + 참가자 정보 포함
  - Debouncing: 동일 outlet에 대해 최소 30초 cooldown

  **Must NOT do**: Gemini 호출 시마다 새 client 생성하지 말고 기존 패턴 사용

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: 기존 gemini.py 패턴 활용

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: Task 6, 7 | Blocked By: Task 3

  **References**:
  - Pattern: `backend/services/gemini.py:179-191` — Gemini 호출 + JSON 스키마
  - Pattern: `backend/services/gemini.py:193-230` — 전력 추천 프롬프트 참조
  - Pattern: `backend/services/matching.py` — 참가자 매칭 로직 (불편도 계산 참조)

  **Acceptance Criteria**:
  - [ ] Gemini 호출 시 EmergencyResponse 스키마로 응답
  - [ ] 한국어 응답
  - [ ] 30초 debounce 적용

  **QA Scenarios**:
  ```
  Scenario: Gemini 조치 제안
    Tool: Bash
    Steps: curl -X POST http://localhost:8000/api/emergency/analyze -d '{"outlet_id":"overloaded-outlet"}'
    Expected: {"actions":[...],"summary":"...","severity":"critical"}
    Evidence: .sisyphus/evidence/task-5-gemini-prompt.txt
  ```

  **Commit**: YES | Message: `feat(emergency): add Gemini emergency action prompt` | Files: `backend/services/emergency.py`

- [ ] 6. 조치 제안 API 구현

  **What to do**:
  - `POST /api/emergency/analyze` — 특정 outlet에 대한 Gemini 분석 요청
  - `GET /api/emergency/pending` — 대기 중인 조치 목록
  - 분석 결과를 in-memory `pending_actions` dict에 저장
  - 각 action에 UUID 생성

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: 단순 REST + Gemini 호출

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: Task 7, 9 | Blocked By: Task 5

  **References**:
  - Pattern: `backend/routers/power.py:44-78` — 추천 API 패턴

  **Acceptance Criteria**:
  - [ ] `POST /api/emergency/analyze` 200 OK with actions
  - [ ] `GET /api/emergency/pending` 대기 목록 반환

  **Commit**: YES | Message: `feat(emergency): add analyze and pending APIs` | Files: `backend/routers/emergency.py`

- [ ] 7. 승인/거부 API 구현

  **What to do**:
  - `POST /api/emergency/actions/{action_id}/approve`
  - `POST /api/emergency/actions/{action_id}/reject`
  - 승인 시: 화면에 표시할 메시지 생성, dashboard WebSocket으로 broadcast
  - 거부 시: pending_actions에서 제거
  - 응답: `{status: "approved"|"rejected", message: str, display_text: str}`

  **Must NOT do**: Firestore device.outlet_id 업데이트 (화면 표시만)

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: 단순 상태 변경 API

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: Task 9 | Blocked By: Task 5, 6

  **References**:
  - Pattern: `backend/routers/devices.py:29-43` — DELETE 패턴 참조

  **Acceptance Criteria**:
  - [ ] 승인 API 호출 시 `{status: "approved"}` 반환
  - [ ] Dashboard WebSocket으로 approved 메시지 broadcast

  **Commit**: YES | Message: `feat(emergency): add approve/reject APIs` | Files: `backend/routers/emergency.py`

- [ ] 8. main.py에 emergency router 등록

  **What to do**:
  - `backend/main.py`에 `from backend.routers import emergency`
  - `app.include_router(emergency.router, prefix="/api")`

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocked By: Task 1, 5

  **References**:
  - Pattern: `backend/main.py:12-13` — 기존 router 등록 방식

  **Commit**: YES | Message: `feat: register emergency router` | Files: `backend/main.py`

### Wave 3: Frontend

- [ ] 9. useEmergency 훅 구현

  **What to do**:
  - `frontend/src/hooks/useEmergency.ts` 생성
  - WebSocket 연결: `ws://${location.host}/api/emergency/ws/dashboard`
  - Reconnection + exponential backoff (`frontend/src/hooks/useChat.ts` 패턴)
  - 상태: `{outlets, pendingActions, approvedActions, connectionStatus}`

  **Recommended Agent Profile**:
  - Category: `quick` — Reason: useChat.ts 복제 후 수정

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocks: Task 10 | Blocked By: Task 2, 4

  **References**:
  - Pattern: `frontend/src/hooks/useChat.ts:1-80` — WebSocket 훅 패턴

  **Acceptance Criteria**:
  - [ ] WebSocket 연결/재연결 동작
  - [ ] outlets, pendingActions 상태 업데이트

  **Commit**: YES | Message: `feat(emergency): add useEmergency hook` | Files: `frontend/src/hooks/useEmergency.ts`

- [ ] 10. EmergencyPanel 컴포넌트 구현

  **What to do**:
  - `frontend/src/components/EmergencyPanel.tsx` 생성
  - useEmergency 훅 사용
  - UI 구성:
    - 상단: 알림 배지 (Alert 컴포넌트)
    - 중간: Outlet 카드 그리드 (현재/예측 표시)
    - 하단: 대기 중인 조치 카드 + 승인/거부 버튼
  - 한국어 UI

  **Must NOT do**: 차트 라이브러리 추가 (Progress bar 사용)

  **Recommended Agent Profile**:
  - Category: `visual-engineering` — Reason: UI 컴포넌트
  - Skills: [`frontend-ui-ux`] — Reason: 깔끔한 UI 필요

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocks: Task 11 | Blocked By: Task 9

  **References**:
  - Pattern: `frontend/src/components/PowerDashboard.tsx` — 카드 레이아웃
  - Component: `frontend/src/components/ui/alert.tsx` — 알림
  - Component: `frontend/src/components/ui/card.tsx` — 카드
  - Component: `frontend/src/components/ui/progress.tsx` — 진행률
  - Component: `frontend/src/components/ui/button.tsx` — 버튼

  **Acceptance Criteria**:
  - [ ] Outlet 상태 카드 표시
  - [ ] 승인/거부 버튼 클릭 시 API 호출
  - [ ] 승인된 조치 화면에 표시

  **Commit**: YES | Message: `feat(emergency): add EmergencyPanel component` | Files: `frontend/src/components/EmergencyPanel.tsx`

- [ ] 11. App.tsx에 긴급 대응 탭 추가

  **What to do**:
  - `frontend/src/App.tsx` Tabs에 "🚨 긴급 대응" 탭 추가
  - EmergencyPanel 렌더링

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocked By: Task 10

  **References**:
  - Pattern: `frontend/src/App.tsx:181-204` — 탭 구조

  **Commit**: YES | Message: `feat: add emergency tab to dashboard` | Files: `frontend/src/App.tsx`

- [ ] 12. Vite WebSocket 프록시 설정

  **What to do**:
  - `frontend/vite.config.ts`에 `/ws` 프록시 추가
  ```typescript
  proxy: {
    '/api': { target: 'http://localhost:8000', changeOrigin: true },
    '/ws': { target: 'ws://localhost:8000', ws: true }
  }
  ```

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocked By: none

  **References**:
  - Pattern: `frontend/vite.config.ts:16` — 기존 프록시 설정

  **Commit**: YES | Message: `feat: add WebSocket proxy to Vite config` | Files: `frontend/vite.config.ts`


## Final Verification Wave (4 parallel agents, ALL must APPROVE)

- [ ] F1. Plan Compliance Audit — oracle
  - Verify all implemented features match plan requirements
  - Check no forbidden features were added
  - Confirm all acceptance criteria met

- [ ] F2. Code Quality Review — unspecified-high
  - TypeScript: no `any` types, proper error handling
  - Python: proper type hints, no bare except clauses
  - No console.log/print debugging left in code

- [ ] F3. Real Manual QA — unspecified-high (+ playwright if UI)
  - Full E2E flow: sensor → prediction → Gemini → approval → display
  - Verify Korean language throughout
  - Test error scenarios (disconnect, invalid data)

- [ ] F4. Scope Fidelity Check — deep
  - No scope creep (charts, auth, notifications, etc.)
  - All MUST NOT items respected
  - Demo-ready state achieved

## Commit Strategy
- Each task has its own commit with conventional commit format
- Commits are atomic (one feature per commit)
- No squashing needed - each commit represents a complete, working increment

## Success Criteria

### Demo Readiness (Judging: 50%)
- [ ] Backend runs without errors on `uv run uvicorn backend.main:app --reload`
- [ ] Frontend builds and runs on `cd frontend && yarn dev`
- [ ] WebSocket connections stable (no disconnects during demo)
- [ ] Gemini returns valid Korean recommendations within 5 seconds
- [ ] Admin approval flow works end-to-end

### Hackathon Pitch Points
1. **Problem**: 해커톤 현장 전력 과부하 → 작업 중단 → 코드 손실
2. **Solution**: Gemini가 상황 분석 + 최소 불편 조치 제안 + 승인 후 표시
3. **Innovation**: Agentic AI (단순 Q&A가 아닌 자율 의사결정)
4. **Impact**: 해커톤, 스마트빌딩, 데이터센터 확장 가능

### Key Demo Script
```
1. "실시간 센서 데이터 들어오는 중입니다" (outlet 카드 업데이트)
2. "이상 징후 감지! 3분 후 과부하 예측" (알림 표시)
3. "Gemini가 조치 제안 중..." (로딩)
4. "A 팀의 노트북을 콘센트 3→5로 이동하면 최소 불편" (제안 표시)
5. 관리자 승인 클릭
6. "조치 확정: 화면에 안내 표시됨" (승인된 조치 표시)
```
