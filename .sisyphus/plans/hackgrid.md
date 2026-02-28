# HackGrid - 해커톤 전력 관리 & 네트워킹 AI 대시보드

## TL;DR
> **Summary**: 해커톤 현장의 전력 관리 + 참가자 네트워킹을 Gemini AI로 최적화하는 실시간 대시보드
> **Deliverables**: 전력 관리 모듈, 네트워킹 추천 모듈, 실시간 대시보드, Cloud Run 배포
> **Effort**: Medium (13시간 타임박스)
> **Parallel**: YES - Frontend/Backend 분리 가능
> **Critical Path**: GCP 설정 → Hello World 배포 → 기능 구현 → 데모 준비

## Context

### Original Request
Gemini 3 Seoul Hackathon (2026.02.28 09:00~22:00, 13시간) 참가를 위한 프로젝트. 하드 테크(에너지) 카테고리로 출전.

### Interview Summary
- **카테고리**: 하드 테크 (에너지) - 전력 관리가 핵심 차별화 포인트
- **핵심 기능**: 전력 최적화 + 네트워킹 추천 (2개 모듈)
- **심사 기준**: 데모 50%, 임팩트 25%, 창의성 15%, 피치 10%
- **Gemini 활용**: 네트워킹 매칭 설명, 전력 배치 추천

### Key Decisions
| 결정 | 선택 | 이유 |
|------|------|------|
| Backend | Python + FastAPI | Gemini Python SDK 안정성, 타입 안전 |
| Database | Firestore | 실시간 대시보드 (데모 50%) |
| GCP 상태 | API 키만 있음 | 프로젝트 생성 필요 (30분) |
| AI 언어 | 한국어 | 서울 해커톤 참가자 대상 |
| 데모 방식 | 시드 데이터 + 라이브 | 안전 + 인상적 |
| UI | Tailwind v4 + shadcn | 최신 스택, 빠른 개발 |
| 패키지 매니저 | Yarn | 빠른 설치, 결정적 의존성 |

### Metis Review (Addressed)
- GCP 설정 시간 리스크 → Checkpoint 0으로 격리
- SDK 혼동 방지 → `google-genai` 패키지 명시
- 첫 배포 실패 리스크 → Checkpoint 1에서 Hello World 배포
- 실시간 리스너 메모리 누수 → 커스텀 훅 패턴 적용

## Work Objectives

### Core Objective
13시간 내에 Gemini 3 API를 활용한 실시간 해커톤 운영 대시보드를 구축하고 Cloud Run에 배포

### Deliverables
1. **전력 관리 모듈**: 기기 등록 → 전력 계산 → 과부하 경고 → Gemini 배치 추천
2. **네트워킹 모듈**: 참가자 프로필 → Gemini 매칭 분석 → Top 3 추천 + 설명
3. **실시간 대시보드**: Firestore onSnapshot 기반 라이브 업데이트
4. **Cloud Run 배포**: 공개 URL로 접근 가능

### Definition of Done
```bash
# 1. 배포 확인
curl -s https://SERVICE_URL/api/health | jq '.status'
# Expected: "ok"

# 2. 전력 API 동작
curl -s https://SERVICE_URL/api/devices | jq '.total_watts'
# Expected: 숫자 반환

# 3. 네트워킹 API 동작
curl -s https://SERVICE_URL/api/participants | jq '.participants | length'
# Expected: >= 1 (시드 데이터)

# 4. Gemini 추천 동작
curl -s -X POST https://SERVICE_URL/api/networking/recommend/PARTICIPANT_ID | jq '.matches | length'
# Expected: >= 1
```

### Must Have
- 기기별 전력 계산 (노트북: 60W, 모니터: 40W, 충전기: 15W)
- 과부하 임계값 경고 (기본 1500W/outlet)
- Gemini 네트워킹 추천 (Top 3 + 한국어 설명)
- 실시간 대시보드 (Firestore onSnapshot)
- Cloud Run 배포 URL

### Must NOT Have (Guardrails)
- ❌ 사용자 인증/로그인
- ❌ 멀티 이벤트 지원
- ❌ 다크 모드
- ❌ 모바일 반응형
- ❌ 테스트 코드
- ❌ CI/CD
- ❌ 이미지/도면 업로드
- ❌ i18n 프레임워크

## Verification Strategy

### Test Decision
- **Tests-after**: 핵심 기능 구현 후 API 테스트만
- **Framework**: curl + jq (간단한 스크립트)
- **QA Policy**: 각 태스크에 curl 기반 검증 커맨드 포함

### Evidence Storage
- `.sisyphus/evidence/task-{N}-{slug}.{ext}`

## Execution Strategy

### Parallel Execution Waves

```
Wave 0: 인프라 설정 (30분)
├── GCP 프로젝트 생성
├── Firestore 활성화
├── Cloud Run API 활성화
└── gcloud 인증

Wave 1: 프로젝트 셋업 (1시간)
├── FastAPI 프로젝트 구조
├── React + Vite + Tailwind 셋업
├── Firestore 연결 테스트
└── Hello World 배포

Wave 2: 전력 관리 모듈 (3시간)
├── 기기 등록 API
├── 전력 계산 로직
├── 과부하 경고 시스템
├── Gemini 배치 추천
└── 전력 대시보드 UI

Wave 3: 네트워킹 모듈 (3시간)
├── 참가자 프로필 API
├── Gemini 매칭 분석
├── 추천 결과 API
├── 네트워킹 UI
└── 매칭 설명 표시

Wave 4: 통합 & 데모 (2.5시간)
├── 대시보드 통합
├── 시드 데이터 로드
├── UI 폴리시
├── 배포 최종 확인
└── 피치 스크립트 준비

Buffer: 3시간 (예상치 못한 문제 대응)
```

### Dependency Matrix

```
Task 0.1 (GCP 프로젝트) → 모든 태스크
Task 1.4 (Hello World 배포) → Wave 2, 3 병렬 시작 가능
Task 2.1 (기기 등록 API) → Task 2.3 (과부하 경고)
Task 3.1 (참가자 API) → Task 3.2 (Gemini 매칭)
```

### Agent Dispatch Summary
| Wave | Task Count | Categories |
|------|------------|------------|
| 0 | 4 | infrastructure |
| 1 | 4 | setup, deployment |
| 2 | 5 | backend, ai, frontend |
| 3 | 5 | backend, ai, frontend |
| 4 | 5 | integration, deployment, demo |

## TODOs

---

### Phase 0: 인프라 설정 (30분)

---

- [x] 0.1 GCP 프로젝트 생성 및 설정

  **What to do**:
  1. Google Cloud Console에서 새 프로젝트 생성
  2. 프로젝트 ID 기록
  3. billing 계정 연결
  4. gcloud CLI 초기화

  **Must NOT do**:
  - 기존 프로젝트 사용 (권한 문제 가능성)
  - 복잡한 IAM 설정 (기본값 사용)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 단순 반복 작업
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 0 | Blocks: All | Blocked By: None

  **References**:
  - External: `https://console.cloud.google.com/projectcreate`
  - External: `https://cloud.google.com/sdk/gcloud/reference/init`

  **Acceptance Criteria**:
  - [ ] `gcloud config get-value project` 명령이 프로젝트 ID 반환

  **QA Scenarios**:
  ```
  Scenario: GCP 프로젝트 생성 확인
    Tool: Bash
    Steps: gcloud projects describe PROJECT_ID
    Expected: 프로젝트 정보 JSON 반환
    Evidence: .sisyphus/evidence/task-0.1-gcp-project.txt
  ```

  **Commit**: NO

---

- [x] 0.2 Firestore 데이터베이스 생성

  **What to do**:
  1. GCP Console에서 Firestore 선택
  2. "Native Mode"로 생성
  3. 리전: asia-northeast3 (서울)
  4. 서비스 계정 키 JSON 다운로드

  **Must NOT do**:
  - Datastore Mode 선택 (실시간 리스너 미지원)
  - 다른 리전 선택 (지연 시간 증가)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 콘솔 작업
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 0 | Blocks: 1.3 | Blocked By: 0.1

  **References**:
  - External: `https://console.cloud.google.com/firestore`

  **Acceptance Criteria**:
  - [ ] Firestore 콘솔에서 데이터베이스 상태가 "Active"
  - [ ] 서비스 계정 JSON 파일 존재

  **QA Scenarios**:
  ```
  Scenario: Firestore 연결 테스트
    Tool: Bash
    Steps: python -c "from google.cloud import firestore; db = firestore.Client(); print(db.project)"
    Expected: 프로젝트 ID 출력
    Evidence: .sisyphus/evidence/task-0.2-firestore.txt
  ```

  **Commit**: NO

---

- [x] 0.3 Cloud Run API 활성화

  **What to do**:
  1. Cloud Run API 활성화
  2. Cloud Build API 활성화 (소스 배포용)
  3. Artifact Registry API 활성화

  **Must NOT do**:
  - 불필요한 API 활성화 (비용 증가)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: API 활성화만
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 0 | Blocks: 1.4 | Blocked By: 0.1

  **References**:
  - External: `https://console.cloud.google.com/apis/library`

  **Acceptance Criteria**:
  - [ ] `gcloud services list --enabled | grep run.googleapis.com` 출력 존재

  **QA Scenarios**:
  ```
  Scenario: API 활성화 확인
    Tool: Bash
    Steps: gcloud services list --enabled --filter="name:run"
    Expected: run.googleapis.com 포함
    Evidence: .sisyphus/evidence/task-0.3-apis.txt
  ```

  **Commit**: NO

---

- [x] 0.4 환경 변수 및 secrets 설정

  **What to do**:
  1. `.env` 파일 생성 (로컬 개발용)
  2. Gemini API 키 설정
  3. GCP 서비스 계정 키 경로 설정
  4. `.gitignore`에 민감 정보 추가

  **Must NOT do**:
  - API 키를 코드에 하드코딩
  - 서비스 계정 JSON을 Git에 커밋

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 설정 파일 생성
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 0 | Blocks: None | Blocked By: 0.2

  **References**:
  - Pattern: `.gitignore`에 `.env`, `*.json` 추가

  **Acceptance Criteria**:
  - [ ] `.env` 파일 존재
  - [ ] `.gitignore`에 `.env` 포함

  **QA Scenarios**:
  ```
  Scenario: 환경 변수 로드 확인
    Tool: Bash
    Steps: python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('GEMINI_API_KEY')[:4])"
    Expected: API 키 앞 4자리 출력
    Evidence: .sisyphus/evidence/task-0.4-env.txt
  ```

  **Commit**: YES | Message: `chore: add environment configuration` | Files: `.gitignore`, `.env.example`

---

### Phase 1: 프로젝트 셋업 (1시간)

---

- [x] 1.1 FastAPI 백엔드 프로젝트 구조 생성

  **What to do**:
  1. 프로젝트 디렉토리 구조 생성
  2. `requirements.txt` 작성 (fastapi, uvicorn, google-cloud-firestore, google-genai, pydantic, python-dotenv)
  3. `main.py`에 FastAPI 앱 생성
  4. `/api/health` 엔드포인트 구현

  **Must NOT do**:
  - 과도한 디렉토리 구조 (평평하게 유지)
  - 불필요한 의존성 추가

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 보일러플레이트
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: 1.3 | Blocked By: 0.4

  **References**:
  - Directory structure:
    ```
    hackgrid/
    ├── backend/
    │   ├── main.py
    │   ├── requirements.txt
    │   ├── routers/
    │   │   ├── __init__.py
    │   │   ├── devices.py
    │   │   └── participants.py
    │   └── services/
    │       ├── __init__.py
    │       ├── firestore.py
    │       └── gemini.py
    ├── frontend/
    │   └── (React 앱)
    ├── Dockerfile
    └── .env
    ```

  **Acceptance Criteria**:
  - [ ] `uvicorn backend.main:app --reload` 실행 시 서버 시작
  - [ ] `curl http://localhost:8000/api/health` → `{"status": "ok"}`

  **QA Scenarios**:
  ```
  Scenario: FastAPI 서버 시작
    Tool: Bash
    Steps: cd backend && uvicorn main:app --host 0.0.0.0 --port 8000 &
           sleep 2 && curl -s http://localhost:8000/api/health
    Expected: {"status": "ok"}
    Evidence: .sisyphus/evidence/task-1.1-fastapi.txt
  ```

  **Commit**: YES | Message: `feat: initialize FastAPI backend` | Files: `backend/`

---

- [x] 1.2 React + Vite + Tailwind v4 + shadcn/ui 프론트엔드 셋업

  **What to do**:
  1. `yarn create vite frontend --template react-ts`
  2. Tailwind CSS v4 설치 (`@tailwindcss/vite` 플러그인)
  3. shadcn/ui 초기화 (`yarn dlx shadcn@latest init`)
  4. 기본 레이아웃 컴포넌트 생성 (shadcn Card, Button, Tabs, Badge, Progress, Alert)
  5. API 프록시 설정 (`vite.config.ts`)

  **Must NOT do**:
  - Tailwind v3 사용 (v4 사용)
  - 복잡한 상태관리 라이브러리 (useState만 사용)
  - shadcn 전체 컴포넌트 설치 (필요한 것만)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 스캐폴딩
  - Skills: `frontend-ui-ux` — Tailwind v4 + shadcn 설정
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 1 | Blocks: 2.4 | Blocked By: None

  **References**:
  - `vite.config.ts`:
    ```typescript
    import tailwindcss from '@tailwindcss/vite'
    
    export default defineConfig({
      plugins: [react(), tailwindcss()],
      server: {
        proxy: {
          '/api': 'http://localhost:8000'
        }
      }
    })
    ```
  - shadcn 설치:
    ```bash
    yarn dlx shadcn@latest init
    yarn dlx shadcn@latest add card button tabs badge progress alert input select
    ```

  **Acceptance Criteria**:
  - [ ] `yarn dev` 실행 시 React 앱 표시
  - [ ] Tailwind v4 클래스 적용 확인 + shadcn 컴포넌트 렌더링 확인

  **QA Scenarios**:
  ```
  Scenario: React 앱 시작
    Tool: Bash
    Steps: cd frontend && yarn dev &
           sleep 5 && curl -s http://localhost:5173 | grep "root"
    Expected: HTML에 root div 존재
    Evidence: .sisyphus/evidence/task-1.2-react.txt
  ```

  **Commit**: YES | Message: `feat: initialize React frontend with Tailwind v4 + shadcn` | Files: `frontend/`

---

- [x] 1.3 Firestore 서비스 연결

  **What to do**:
  1. `services/firestore.py` 생성
  2. Firestore 클라이언트 초기화
  3. 기본 CRUD 헬퍼 함수 구현
  4. 연결 테스트 엔드포인트

  **Must NOT do**:
  - 복잡한 트랜잭션 로직
  - 서브컬렉션 사용 (루트 컬렉션만)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 간단한 연결
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 1 | Blocks: 2.1, 3.1 | Blocked By: 0.2, 1.1

  **References**:
  - Pattern: `backend/services/firestore.py`:
    ```python
    from google.cloud import firestore

    db = firestore.Client()

    async def get_collection(name: str):
        return [doc.to_dict() | {"id": doc.id} for doc in db.collection(name).stream()]

    async def add_document(collection: str, data: dict):
        ref = db.collection(collection).document()
        ref.set(data)
        return ref.id
    ```

  **Acceptance Criteria**:
  - [ ] `curl http://localhost:8000/api/firestore-test` → `{"connected": true}`

  **QA Scenarios**:
  ```
  Scenario: Firestore 연결 확인
    Tool: Bash
    Steps: curl -s http://localhost:8000/api/firestore-test
    Expected: {"connected": true}
    Evidence: .sisyphus/evidence/task-1.3-firestore-conn.txt
  ```

  **Commit**: YES | Message: `feat: add Firestore service` | Files: `backend/services/firestore.py`

---

- [x] 1.4 Hello World Cloud Run 배포

  **What to do**:
  1. `Dockerfile` 작성 (멀티스테이지: React 빌드 → FastAPI 서빙)
  2. `gcloud run deploy` 명령 실행
  3. 배포 URL 확인
  4. 서비스 계정 권한 설정

  **Must NOT do**:
  - 프론트엔드/백엔드 분리 배포 (복잡도 증가)
  - 커스텀 도메인 설정 (시간 소요)

  **Recommended Agent Profile**:
  - Category: `unspecified-high` — 이유: 배포 문제 해결
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 1 | Blocks: All Wave 2, 3 | Blocked By: 0.3, 1.1, 1.2

  **References**:
  - `Dockerfile`:
    ```dockerfile
    # Stage 1: Build React
    FROM node:20-alpine AS frontend
    WORKDIR /app
    COPY frontend/package.json frontend/yarn.lock ./
    RUN corepack enable && yarn install --frozen-lockfile
    COPY frontend/ ./
    RUN yarn build

    # Stage 2: Python Backend
    FROM python:3.11-slim
    WORKDIR /app
    COPY backend/requirements.txt ./
    RUN pip install --no-cache-dir -r requirements.txt
    COPY backend/ ./
    COPY --from=frontend /app/dist ./static
    CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
    ```

  **Acceptance Criteria**:
  - [ ] `curl https://SERVICE_URL/api/health` → `{"status": "ok"}`
  - [ ] `curl https://SERVICE_URL/` → React HTML 반환

  **QA Scenarios**:
  ```
  Scenario: Cloud Run 배포 확인
    Tool: Bash
    Steps: curl -s https://SERVICE_URL/api/health | jq '.status'
    Expected: "ok"
    Evidence: .sisyphus/evidence/task-1.4-deploy.txt
  ```

  **Commit**: YES | Message: `feat: add Dockerfile and deploy config` | Files: `Dockerfile`, `.dockerignore`

---

### Phase 2: 전력 관리 모듈 (3시간)

---

- [x] 2.1 기기 등록 API 구현

  **What to do**:
  1. `routers/devices.py` 생성
  2. `POST /api/devices` - 기기 등록
  3. `GET /api/devices` - 기기 목록 조회
  4. `DELETE /api/devices/{id}` - 기기 삭제
  5. Firestore `devices` 컬렉션 사용

  **Must NOT do**:
  - 기기 타입 검증 로직 과도하게 (기본만)
  - 이미지 업로드 기능

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: CRUD API
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: 2.3 | Blocked By: 1.3

  **References**:
  - API Schema:
    ```typescript
    // POST /api/devices
    {
      "name": "MacBook Pro",
      "type": "laptop",  // laptop | monitor | charger | desktop | other
      "watts": 60,
      "outlet_id": "outlet-1"
    }
    ```

  **Acceptance Criteria**:
  - [ ] `POST /api/devices` → 기기 ID 반환
  - [ ] `GET /api/devices` → 기기 목록 반환

  **QA Scenarios**:
  ```
  Scenario: 기기 등록
    Tool: Bash
    Steps: curl -s -X POST http://localhost:8000/api/devices \
           -H "Content-Type: application/json" \
           -d '{"name":"MacBook","type":"laptop","watts":60,"outlet_id":"outlet-1"}' \
           | jq '.id'
    Expected: 기기 ID 문자열
    Evidence: .sisyphus/evidence/task-2.1-device-create.txt
  ```

  **Commit**: YES | Message: `feat: add device registration API` | Files: `backend/routers/devices.py`

---

- [ ] 2.2 콘센트 및 회로 API 구현

  **What to do**:
  1. `routers/outlets.py` 생성
  2. `POST /api/outlets` - 콘센트 생성 (용량 포함)
  3. `GET /api/outlets` - 콘센트 목록
  4. `GET /api/outlets/{id}/status` - 현재 부하 상태
  5. Firestore `outlets` 컬렉션 사용

  **Must NOT do**:
  - 복잡한 회로 시뮬레이션
  - 실시간 전력 측정 (입력값만 사용)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: CRUD API
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: 2.3 | Blocked By: 1.3

  **References**:
  - API Schema:
    ```typescript
    // POST /api/outlets
    {
      "name": "A구역 1번 콘센트",
      "zone": "A",
      "max_watts": 1500
    }

    // GET /api/outlets/{id}/status
    {
      "outlet_id": "outlet-1",
      "current_watts": 450,
      "max_watts": 1500,
      "utilization": 0.30,
      "is_overloaded": false,
      "devices": [...]
    }
    ```

  **Acceptance Criteria**:
  - [ ] `GET /api/outlets/{id}/status` → 현재 전력 및 기기 목록 반환

  **QA Scenarios**:
  ```
  Scenario: 콘센트 상태 조회
    Tool: Bash
    Steps: curl -s http://localhost:8000/api/outlets/outlet-1/status | jq '.current_watts'
    Expected: 숫자 (연결된 기기 전력 합계)
    Evidence: .sisyphus/evidence/task-2.2-outlet-status.txt
  ```

  **Commit**: YES | Message: `feat: add outlet management API` | Files: `backend/routers/outlets.py`

---

- [ ] 2.3 과부하 경고 시스템 구현

  **What to do**:
  1. `services/power.py` 생성
  2. 전력 합계 계산 로직
  3. 임계값 초과 감지 (기본 80% 경고, 100% 위험)
  4. `GET /api/power/alerts` - 현재 경고 목록
  5. 실시간 경고 생성

  **Must NOT do**:
  - 복잡한 예측 알고리즘
  - 이메일/알림 서비스

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 간단한 계산 로직
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 2 | Blocks: 2.4 | Blocked By: 2.1, 2.2

  **References**:
  - Alert Logic:
    ```python
    def check_overload(outlet_id: str) -> dict:
        status = get_outlet_status(outlet_id)
        alerts = []
        if status["utilization"] >= 0.8:
            alerts.append({
                "level": "warning",
                "message": f"{outlet_id} 사용량 {status['utilization']*100:.0f}% - 과부하 위험"
            })
        if status["utilization"] >= 1.0:
            alerts.append({
                "level": "critical",
                "message": f"{outlet_id} 과부하! 즉시 기기를 분산하세요"
            })
        return {"alerts": alerts, "status": status}
    ```

  **Acceptance Criteria**:
  - [ ] 80% 이상 사용 시 `warning` 경고 생성
  - [ ] 100% 이상 사용 시 `critical` 경고 생성

  **QA Scenarios**:
  ```
  Scenario: 과부하 경고 생성
    Tool: Bash
    Steps: |
      # 기기 추가하여 과부하 유발
      for i in {1..30}; do
        curl -s -X POST http://localhost:8000/api/devices \
          -H "Content-Type: application/json" \
          -d "{\"name\":\"Device $i\",\"type\":\"laptop\",\"watts\":60,\"outlet_id\":\"outlet-1\"}"
      done
      # 경고 확인
      curl -s http://localhost:8000/api/power/alerts | jq '.alerts | length'
    Expected: >= 1 (경고 존재)
    Evidence: .sisyphus/evidence/task-2.3-alerts.txt
  ```

  **Commit**: YES | Message: `feat: add overload warning system` | Files: `backend/services/power.py`

---

- [ ] 2.4 Gemini 전력 배치 추천 구현

  **What to do**:
  1. `services/gemini.py` 생성
  2. Gemini 클라이언트 초기화 (`google-genai` 패키지)
  3. `POST /api/power/recommend` - 과부하 시 배치 추천
  4. 한국어 응답 생성
  5. Zod 스키마로 구조화된 출력

  **Must NOT do**:
  - 도면 이미지 분석 (텍스트만)
  - 복잡한 최적화 알고리즘 (Gemini에 위임)

  **Recommended Agent Profile**:
  - Category: `unspecified-high` — 이유: Gemini API 통합
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 2 | Blocks: 2.5 | Blocked By: 2.3

  **References**:
  - Gemini Service Pattern:
    ```python
    from google import genai
    from pydantic import BaseModel

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    class PowerRecommendation(BaseModel):
        recommendations: list[str]
        explanation: str

    async def get_power_recommendation(outlets: list[dict], devices: list[dict]) -> PowerRecommendation:
        prompt = f"""
        해커톤 현장 전력 배치 분석:
        
        콘센트 현황:
        {json.dumps(outlets, ensure_ascii=False, indent=2)}
        
        기기 목록:
        {json.dumps(devices, ensure_ascii=False, indent=2)}
        
        과부하가 발생한 콘센트의 기기를 어떻게 재배치하면 좋을지 한국어로 추천해주세요.
        """
        
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_json_schema": PowerRecommendation.model_json_schema(),
            }
        )
        return PowerRecommendation.model_validate_json(response.text)
    ```

  **Acceptance Criteria**:
  - [ ] `POST /api/power/recommend` → 한국어 추천 목록 반환

  **QA Scenarios**:
  ```
  Scenario: Gemini 추천 확인
    Tool: Bash
    Steps: curl -s -X POST http://localhost:8000/api/power/recommend \
           -H "Content-Type: application/json" \
           -d '{"outlet_id":"outlet-1"}' | jq '.recommendations | length'
    Expected: >= 1
    Evidence: .sisyphus/evidence/task-2.4-gemini-power.txt
  ```

  **Commit**: YES | Message: `feat: add Gemini power recommendation` | Files: `backend/services/gemini.py`

---

- [ ] 2.5 전력 대시보드 UI 구현

  **What to do**:
  1. `frontend/src/components/PowerDashboard.tsx` 생성
  2. 콘센트별 전력 표시 (게이지/프로그레스바)
  3. 과부하 경고 표시 (빨간색 하이라이트)
  4. 기기 추가/삭제 폼
  5. Gemini 추천 표시 영역

  **Must NOT do**:
  - 복잡한 차트 라이브러리 (shadcn Progress 컴포넌트 사용)
  - 실시간 그래프 (숫자만 표시)

  **Recommended Agent Profile**:
  - Category: `visual-engineering` — 이유: 대시보드 UI
  - Skills: `frontend-ui-ux` — shadcn 컴포넌트 스타일링
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 2 | Blocks: 4.1 | Blocked By: 2.4, 1.2

  **References**:
  - UI Components:
    ```tsx
    import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
    import { Progress } from '@/components/ui/progress'
    import { Alert, AlertDescription } from '@/components/ui/alert'
    import { Badge } from '@/components/ui/badge'
    
    function OutletCard({ outlet, status }) {
      const isOverloaded = status.utilization >= 0.8;
      return (
        <Card className={isOverloaded ? 'border-red-500 bg-red-50' : ''}>
          <CardHeader className="pb-2">
            <CardTitle className="flex justify-between">
              {outlet.name}
              <Badge variant={isOverloaded ? 'destructive' : 'secondary'}>
                {(status.utilization * 100).toFixed(0)}%
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-mono">{status.current_watts}W / {outlet.max_watts}W</div>
            <Progress value={status.utilization * 100} className="mt-2" />
            {isOverloaded && (
              <Alert variant="destructive" className="mt-2">
                <AlertDescription>⚠️ 과부하 위험!</AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>
      );
    }
    ```

  **Acceptance Criteria**:
  - [ ] 콘센트 카드에 전력 표시
  - [ ] 과부하 시 빨간색 경고 표시
  - [ ] 기기 추가 폼 동작

  **QA Scenarios**:
  ```
  Scenario: 대시보드 UI 렌더링
    Tool: Playwright
    Steps: 
      1. Navigate to http://localhost:5173
      2. Check for outlet cards
      3. Add device via form
      4. Verify power update
    Expected: UI가 업데이트되고 전력 수치가 변경됨
    Evidence: .sisyphus/evidence/task-2.5-dashboard.png
  ```

  **Commit**: YES | Message: `feat: add power dashboard UI` | Files: `frontend/src/components/PowerDashboard.tsx`

---

### Phase 3: 네트워킹 모듈 (3시간)

---

- [ ] 3.1 참가자 프로필 API 구현

  **What to do**:
  1. `routers/participants.py` 생성
  2. `POST /api/participants` - 참가자 등록
  3. `GET /api/participants` - 참가자 목록
  4. `GET /api/participants/{id}` - 참가자 상세
  5. Firestore `participants` 컬렉션 사용

  **Must NOT do**:
  - 프로필 이미지 업로드
  - 복잡한 스킬 검증

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: CRUD API
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocks: 3.2 | Blocked By: 1.3

  **References**:
  - API Schema:
    ```typescript
    // POST /api/participants
    {
      "name": "김지수",
      "role": "프론트엔드 개발자",
      "skills": ["React", "TypeScript", "Tailwind"],
      "interests": ["AI/ML", "스타트업"],
      "looking_for": ["백엔드 개발자", "디자이너"]
    }
    ```

  **Acceptance Criteria**:
  - [ ] `POST /api/participants` → 참가자 ID 반환
  - [ ] `GET /api/participants` → 참가자 목록 반환

  **QA Scenarios**:
  ```
  Scenario: 참가자 등록
    Tool: Bash
    Steps: curl -s -X POST http://localhost:8000/api/participants \
           -H "Content-Type: application/json" \
           -d '{"name":"김지수","role":"개발자","skills":["React"],"interests":["AI"]}' \
           | jq '.id'
    Expected: 참가자 ID 문자열
    Evidence: .sisyphus/evidence/task-3.1-participant-create.txt
  ```

  **Commit**: YES | Message: `feat: add participant profile API` | Files: `backend/routers/participants.py`

---

- [ ] 3.2 Gemini 매칭 분석 구현

  **What to do**:
  1. `services/matching.py` 생성
  2. 참가자 간 스킬/관심사 분석
  3. 매칭 점수 계산
  4. `GET /api/participants/{id}/matches` - Top 3 매칭
  5. 한국어 매칭 설명 생성

  **Must NOT do**:
  - 복잡한 추천 알고리즘 (Gemini에 위임)
  - 모든 참가자 쌍 분석 (현재 참가자 기준 Top 3만)

  **Recommended Agent Profile**:
  - Category: `unspecified-high` — 이유: Gemini 프롬프트 엔지니어링
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocks: 3.3 | Blocked By: 3.1, 2.4 (gemini.py)

  **References**:
  - Matching Prompt:
    ```python
    MATCHING_PROMPT = """
    해커톤 참가자 매칭 분석:
    
    대상 참가자: {target_name}
    - 역할: {target_role}
    - 스킬: {target_skills}
    - 관심사: {target_interests}
    - 찾는 파트너: {target_looking_for}
    
    후보 참가자들:
    {candidates_json}
    
    위 후보들 중 대상 참가자와 가장 잘 맞는 3명을 선정하고, 
    각각에 대해 왜 매칭되는지 한국어로 설명해주세요.
    
    매칭 점수는 0-100 사이로, 스킬 보완성과 관심사 유사성을 기준으로 계산하세요.
    """
    ```

  **Acceptance Criteria**:
  - [ ] `GET /api/participants/{id}/matches` → Top 3 매칭 반환
  - [ ] 각 매칭에 한국어 설명 포함

  **QA Scenarios**:
  ```
  Scenario: 매칭 추천 확인
    Tool: Bash
    Steps: |
      # 참가자 2명 이상 등록
      curl -s -X POST http://localhost:8000/api/participants \
        -H "Content-Type: application/json" \
        -d '{"name":"A","role":"개발자","skills":["React"],"interests":["AI"]}'
      curl -s -X POST http://localhost:8000/api/participants \
        -H "Content-Type: application/json" \
        -d '{"name":"B","role":"디자이너","skills":["Figma"],"interests":["AI"]}'
      # 매칭 요청
      curl -s http://localhost:8000/api/participants/ID/matches | jq '.matches | length'
    Expected: >= 1
    Evidence: .sisyphus/evidence/task-3.2-matching.txt
  ```

  **Commit**: YES | Message: `feat: add Gemini matching analysis` | Files: `backend/services/matching.py`

---

- [ ] 3.3 네트워킹 UI 구현

  **What to do**:
  1. `frontend/src/components/NetworkingPanel.tsx` 생성
  2. 참가자 등록 폼
  3. 매칭 결과 카드 (점수, 설명)
  4. "이 사람과 대화해보세요" CTA

  **Must NOT do**:
  - 실시간 채팅 기능
  - 연락처 교환 기능

  **Recommended Agent Profile**:
  - Category: `visual-engineering` — 이유: 매칭 UI
  - Skills: `frontend-ui-ux` — shadcn 카드 스타일링
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 3 | Blocks: 4.1 | Blocked By: 3.2, 1.2

  **References**:
  - MatchCard Component:
    ```tsx
    import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
    import { Badge } from '@/components/ui/badge'
    
    function MatchCard({ match }) {
      return (
        <Card className="border-l-4 border-blue-500">
          <CardHeader>
            <CardTitle className="flex justify-between items-center">
              <div>
                <span className="text-xl">{match.name}</span>
                <p className="text-sm text-muted-foreground">{match.role}</p>
              </div>
              <Badge variant="outline" className="text-lg">{match.score}점</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-muted-foreground">{match.explanation}</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {match.skills.map(skill => (
                <Badge key={skill} variant="secondary">{skill}</Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      );
    }
    ```

  **Acceptance Criteria**:
  - [ ] 참가자 등록 폼 동작
  - [ ] 매칭 결과 카드에 점수와 설명 표시

  **QA Scenarios**:
  ```
  Scenario: 네트워킹 UI 렌더링
    Tool: Playwright
    Steps:
      1. Navigate to http://localhost:5173/networking
      2. Fill participant form
      3. Submit and view matches
    Expected: 매칭 결과가 카드로 표시됨
    Evidence: .sisyphus/evidence/task-3.3-networking-ui.png
  ```

  **Commit**: YES | Message: `feat: add networking UI` | Files: `frontend/src/components/NetworkingPanel.tsx`

---

### Phase 4: 통합 & 데모 (2.5시간)

---

- [ ] 4.1 메인 대시보드 통합

  **What to do**:
  1. `frontend/src/App.tsx`에서 전력/네트워킹 탭 전환
  2. 전체 현황 요약 (총 참가자, 총 전력, 경고 수)
  3. 실시간 업데이트 표시 인디케이터
  4. 반응형 레이아웃 (데스크톱 우선)

  **Must NOT do**:
  - 모바일 최적화
  - 다크 모드

  **Recommended Agent Profile**:
  - Category: `visual-engineering` — 이유: 레이아웃 통합
  - Skills: `frontend-ui-ux` — shadcn Tabs UI
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 4 | Blocks: 4.2 | Blocked By: 2.5, 3.3

  **References**:
  - Tab Layout:
    ```tsx
    import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
    
    function App() {
      return (
        <div className="min-h-screen bg-background">
          <header className="border-b">
            <h1 className="text-2xl font-bold p-4">🔌 HackGrid</h1>
          </header>
          <main className="p-4 max-w-7xl mx-auto">
            <Tabs defaultValue="power">
              <TabsList>
                <TabsTrigger value="power">⚡ 전력 관리</TabsTrigger>
                <TabsTrigger value="networking">🤝 네트워킹</TabsTrigger>
              </TabsList>
              <TabsContent value="power"><PowerDashboard /></TabsContent>
              <TabsContent value="networking"><NetworkingPanel /></TabsContent>
            </Tabs>
          </main>
        </div>
      );
    }
    ```

  **Acceptance Criteria**:
  - [ ] 탭 전환 동작
  - [ ] 전체 현황 요약 표시

  **QA Scenarios**:
  ```
  Scenario: 탭 전환 확인
    Tool: Playwright
    Steps:
      1. Navigate to http://localhost:5173
      2. Click "네트워킹" tab
      3. Verify content change
    Expected: 네트워킹 패널 표시
    Evidence: .sisyphus/evidence/task-4.1-tabs.png
  ```

  **Commit**: YES | Message: `feat: integrate main dashboard` | Files: `frontend/src/App.tsx`

---

- [ ] 4.2 시드 데이터 로드

  **What to do**:
  1. `backend/scripts/seed_data.py` 생성
  2. 샘플 참가자 10명 데이터
  3. 샘플 콘센트 5개 데이터
  4. 샘플 기기 20개 데이터
  5. 스크립트 실행으로 데이터 로드

  **Must NOT do**:
  - 실제 개인정보 사용
  - 과도한 데이터 (로딩 느려짐)

  **Recommended Agent Profile**:
  - Category: `quick` — 이유: 데이터 생성
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 4 | Blocks: 4.4 | Blocked By: 2.1, 3.1

  **References**:
  - Seed Data:
    ```python
    PARTICIPANTS = [
        {"name": "김민수", "role": "백엔드 개발자", "skills": ["Python", "FastAPI", "PostgreSQL"], "interests": ["AI", "클라우드"]},
        {"name": "이지수", "role": "프론트엔드 개발자", "skills": ["React", "TypeScript", "Tailwind"], "interests": ["UI/UX", "스타트업"]},
        # ... 8 more
    ]

    OUTLETS = [
        {"name": "A구역 1번", "zone": "A", "max_watts": 1500},
        {"name": "A구역 2번", "zone": "A", "max_watts": 1500},
        # ... 3 more
    ]
    ```

  **Acceptance Criteria**:
  - [ ] `python backend/scripts/seed_data.py` 실행 후 데이터 존재
  - [ ] 대시보드에서 데이터 표시

  **QA Scenarios**:
  ```
  Scenario: 시드 데이터 로드 확인
    Tool: Bash
    Steps: python backend/scripts/seed_data.py && \
           curl -s http://localhost:8000/api/participants | jq 'length'
    Expected: >= 10
    Evidence: .sisyphus/evidence/task-4.2-seed.txt
  ```

  **Commit**: YES | Message: `feat: add seed data script` | Files: `backend/scripts/seed_data.py`

---

- [ ] 4.3 UI 폴리시 및 최종 스타일링

  **What to do**:
  1. 일관된 색상 테마 적용 (파란색 계열)
  2. 경고 색상 강조 (빨간색)
  3. 로딩 스피너 추가
  4. 에러 메시지 스타일링
  5. 한글 폰트 확인

  **Must NOT do**:
  - 커스텀 폰트 로딩 (시간 소요)
  - 복잡한 애니메이션

  **Recommended Agent Profile**:
  - Category: `visual-engineering` — 이유: 스타일링
  - Skills: `frontend-ui-ux` — Polish
  - Omitted: 없음

  **Parallelization**: Can Parallel: YES | Wave 4 | Blocks: 4.5 | Blocked By: 4.1

  **References**:
  - shadcn Theme: `bg-background`, `text-foreground`, `destructive` variant for warnings

  **Acceptance Criteria**:
  - [ ] 모든 카드에 일관된 스타일
  - [ ] 경고 메시지가 눈에 띄게 표시

  **QA Scenarios**:
  ```
  Scenario: UI 일관성 확인
    Tool: Playwright
    Steps: Screenshot comparison
    Expected: 일관된 스타일
    Evidence: .sisyphus/evidence/task-4.3-style.png
  ```

  **Commit**: YES | Message: `style: polish UI styling` | Files: `frontend/src/**/*.css`

---

- [ ] 4.4 최종 Cloud Run 배포

  **What to do**:
  1. 프로덕션 빌드 (`yarn build`)
  2. 환경 변수 Cloud Run에 설정
  3. `gcloud run deploy` 실행
  4. 서비스 URL 확인 및 테스트
  5. Cold start 대비 warm-up 요청

  **Must NOT do**:
  - 커스텀 도메인 설정
  - 복잡한 라우팅 설정

  **Recommended Agent Profile**:
  - Category: `unspecified-high` — 이유: 배포 문제 해결
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 4 | Blocks: 4.5 | Blocked By: 4.1, 4.2

  **References**:
  - Deploy Command:
    ```bash
    gcloud run deploy hackgrid \
      --source . \
      --region=asia-northeast3 \
      --set-env-vars GEMINI_API_KEY=$GEMINI_API_KEY \
      --set-secrets FIRESTORE_CREDENTIALS=firestore-creds:latest \
      --allow-unauthenticated
    ```

  **Acceptance Criteria**:
  - [ ] `curl https://SERVICE_URL/api/health` → `{"status": "ok"}`
  - [ ] 대시보드 UI 접근 가능

  **QA Scenarios**:
  ```
  Scenario: 배포 확인
    Tool: Bash
    Steps: curl -s https://SERVICE_URL/api/health | jq '.status'
    Expected: "ok"
    Evidence: .sisyphus/evidence/task-4.4-deploy.txt
  ```

  **Commit**: NO (배포만)

---

- [ ] 4.5 데모 시나리오 스크립트 및 피치 준비

  **What to do**:
  1. 3분 데모 시나리오 작성
  2. 피치 스크립트 작성 (한국어)
  3. Q&A 예상 질문 준비
  4. 백업 시나리오 (API 실패 시)

  **Must NOT do**:
  - 실제 데모 중 코드 수정

  **Recommended Agent Profile**:
  - Category: `writing` — 이유: 스크립트 작성
  - Skills: 없음
  - Omitted: 없음

  **Parallelization**: Can Parallel: NO | Wave 4 | Blocks: None | Blocked By: 4.4

  **References**:
  - Demo Script:
    ```
    [0:00-0:30] 인트로
    "HackGrid는 해커톤 현장의 에너지를 관리하는 AI 플랫폼입니다."
    
    [0:30-1:30] 전력 관리 데모
    - 대시보드 보여주기
    - 기기 추가 → 실시간 업데이트
    - 과부하 경고 발생
    - Gemini 추천 표시
    
    [1:30-2:30] 네트워킹 데모
    - 참가자 프로필 입력
    - 매칭 결과 확인
    - "이 사람과 대화해보세요"
    
    [2:30-3:00] 마무리
    "Gemini 3 API로 전력 최적화와 네트워킹을 하나로."
    ```

  **Acceptance Criteria**:
  - [ ] 3분 데모 스크립트 완성
  - [ ] 피치 발표 준비 완료

  **QA Scenarios**:
  ```
  Scenario: 데모 리허설
    Tool: Bash
    Steps: 타이머와 함께 데모 시나리오 실행
    Expected: 3분 이내 완료
    Evidence: .sisyphus/evidence/task-4.5-demo-script.md
  ```

  **Commit**: YES | Message: `docs: add demo script` | Files: `docs/demo-script.md`

---

## Final Verification Wave (4 parallel agents)

- [ ] F1. Plan Compliance Audit — oracle
- [ ] F2. Code Quality Review — unspecified-high
- [ ] F3. Real Manual QA — unspecified-high (+ playwright if UI)
- [ ] F4. Scope Fidelity Check — deep

## Commit Strategy

| Phase | Commits |
|-------|---------|
| 0 | 환경 설정 (`.gitignore`, `.env.example`) |
| 1 | 프로젝트 초기화 (`feat: initialize`) |
| 2 | 전력 모듈 (`feat: power module`) |
| 3 | 네트워킹 모듈 (`feat: networking module`) |
| 4 | 통합 및 데모 (`feat: integration`, `docs: demo`) |

## Success Criteria

1. **Demo Success (50%)**
   - 실시간 대시보드 작동
   - 전력 경고 발생
   - Gemini 추천 표시

2. **Impact (25%)**
   - 하드 테크(에너지) 카테고리 명확
   - "해커톤 현장의 안전과 효율" 스토리

3. **Creativity (15%)**
   - 전력 관리 = 시장 유일
   - Gemini 활용 = 매칭 설명

4. **Pitch (10%)**
   - 3분 내 핵심 전달
   - Q&A 대비

---

## Appendix: Tech Stack Details

### Backend (Python)
```
fastapi>=0.100.0
uvicorn[standard]>=0.23.0
google-cloud-firestore>=2.11.0
google-genai>=1.43.0
pydantic>=2.0.0
python-dotenv>=1.0.0
```

### Frontend (React)
```
react>=18.0.0
vite>=6.0.0
tailwindcss>=4.0.0
@tailwindcss/vite>=4.0.0
typescript>=5.0.0
shadcn/ui (latest)
```

### GCP Services
- Cloud Run (asia-northeast3)
- Firestore (Native Mode)
- Gemini API (gemini-3-flash-preview)
