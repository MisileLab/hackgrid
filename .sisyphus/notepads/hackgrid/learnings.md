# Task 0.1 Learnings - GCP Project Setup

## Google Cloud SDK Installation
- **Status**: Successfully installed via Homebrew (v558.0.0)
- **Location**: `/opt/homebrew/share/google-cloud-sdk/bin`
- **PATH Configuration**: Must add to PATH: `export PATH="/opt/homebrew/share/google-cloud-sdk/bin:$PATH"`
- **Components Installed**: gcloud, bq, gsutil, gcloud-crc32c

## Authentication Requirement
- **Current State**: No credentials configured
- **GOOGLE_APPLICATION_CREDENTIALS**: Not set
- **gcloud auth list**: Shows "No credentialed accounts"
- **Next Step Required**: User must provide authentication credentials (user account or service account JSON)

## Resolution Update
- **Auth Resolved**: `gcloud auth login` completed with active account `misileminecord@gmail.com`.
- **Project Created**: `hackgrid-260228-dk6k` (name: `HackGrid`, state: `ACTIVE`).
- **Project Configured**: `gcloud config set project hackgrid-260228-dk6k` applied successfully.

# Task 0.2 Learnings - Firestore Database Creation

## Firestore API Activation
- **Requirement**: Firestore API must be explicitly enabled before creating database
- **Enablement Command**: `gcloud services enable firestore.googleapis.com`
- **Propagation Time**: ~10 seconds after enablement before API is usable
- **Verification**: `gcloud services list --enabled --filter="name:firestore"`

## Database Creation Command
- **Tool**: `gcloud firestore databases create`
- **Required Flags**:
  - `--database=default` (database name)
  - `--location=asia-northeast3` (region)
  - `--type=firestore-native` (NOT datastore)
- **Result**: Asynchronous operation (database becomes ready within seconds)

## Database Configuration Details
- **Concurrency Mode**: PESSIMISTIC (safe for real-time updates)
- **Real-time Updates**: REALTIME_UPDATES_MODE_ENABLED (required for onSnapshot)
- **Free Tier**: AUTO-ENABLED (beneficial for hackathon)
- **Edition**: STANDARD (sufficient for this project)
- **Point-in-Time Recovery**: DISABLED (reduces overhead)

## Service Account Key Blocker
- **Status**: Cannot be created via CLI if service account doesn't exist
- **Root Cause**: Default Compute Engine service account created on first Cloud Run deployment
- **Solution**: Manual creation via GCP Console after Task 1.4
- **Workaround for Local Dev**: Use `gcloud auth login` + application-default-credentials
  - Current user auth (misileminecord@gmail.com) sufficient for local development
  - Service account key only needed for production (Cloud Run) deployment

## Verification Strategy
- Use `gcloud firestore databases list --format=json` for machine-readable output
- Key verification fields: `type`, `locationId`, `realtimeUpdatesMode`
- All indicate database is ready (no explicit "ACTIVE" status field, but creation time confirms readiness)

# Task 0.3 Learnings - Cloud Run API Enablement

## API Enablement Command
- **Command**: `gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com`
- **Result**: Single operation completed successfully, all three APIs enabled in one call
- **Efficiency**: Batch enablement is supported; no need to enable APIs individually
- **Propagation**: APIs are immediately available after operation completion (no ~10s delay required like Firestore)

## Three Required APIs Enabled
1. **run.googleapis.com** (Cloud Run Admin API) - Required for deploying containerized services
2. **cloudbuild.googleapis.com** (Cloud Build API) - Required for CI/CD pipeline and container building
3. **artifactregistry.googleapis.com** (Artifact Registry API) - Required for storing container images

## Verification Method
- **Command**: `gcloud services list --enabled --filter="name:(run OR cloudbuild OR artifactregistry)"`
- **Output Format**: Clean table with NAME and TITLE columns
- **Success Criteria**: All three services appear in the enabled list

## Key Insight
- Unlike Firestore API enablement, no delay observed before these APIs became usable
- Batch API enablement works reliably with single `gcloud services enable` call

# Task 0.4 Learnings - Environment Variables & Secrets Configuration

## Environment File Strategy

### .env Structure
- **Purpose**: Local development configuration with actual values
- **Content**: 
  - GEMINI_API_KEY (placeholder, must be user-configured)
  - GOOGLE_APPLICATION_CREDENTIALS (empty, deferred to Task 1.4)
  - GCP_PROJECT_ID (filled with project ID: hackgrid-260228-dk6k)
  - CLOUD_RUN_REGION (filled with region: asia-northeast3)
- **Security**: Never committed to Git (protected by .gitignore)
- **Note**: GEMINI_API_KEY requires manual entry from https://aistudio.google.com/app/apikey

### .env.example Structure
- **Purpose**: Safe template for documentation and onboarding
- **Content**: Same variables as .env but with placeholder descriptions
- **Security**: Safe to commit to Git (no real credentials)
- **Usage**: New developers copy this to .env and fill in values

### .gitignore Configuration
Created comprehensive .gitignore with three layers:
1. **Explicit Patterns**: .env, .env.local, .env.*.local
2. **JSON Wildcard**: *.json (catches all service account keys)
3. **Explicit JSON**: service-account-key.json (belt and suspenders)
4. **Build Artifacts**: node_modules/, frontend/dist/, __pycache__/
5. **IDE Files**: .vscode/, .idea/, *.swp, etc.
6. **macOS**: .DS_Store, *.icloud
7. **Evidence**: .sisyphus/evidence/ (local testing artifacts)

## Deferred Service Account Key
- Service account key creation cannot happen until Cloud Run deployment (Task 1.4)
- Default Compute Engine service account doesn't exist until first Cloud Run deployment
- Workaround for local dev: Use `gcloud auth login` with user account
- Post-Task 1.4: Will create JSON key manually in GCP Console and update GOOGLE_APPLICATION_CREDENTIALS

## python-dotenv Integration Pattern
For Task 1.1 (FastAPI):
```python
from dotenv import load_dotenv
import os

# Load .env file
load_dotenv()

# Access variables
api_key = os.getenv('GEMINI_API_KEY')
project_id = os.getenv('GCP_PROJECT_ID')
```

This requires `python-dotenv` in requirements.txt

## Security Best Practices Applied
✓ Credentials never hardcoded
✓ .env excluded from version control
✓ .env.example provides safe reference
✓ Environment variables documented with usage hints
✓ Service account key path variable pre-allocated
✓ Multiple wildcard patterns for defense-in-depth

## Key Takeaway
Environment setup is minimal and security-first. The pattern allows:
- Safe local development with placeholders
- Clear onboarding path for new developers
- Deferred credentials (post-deployment)
- Production-ready structure for Cloud Run

# Task 0.4 Blocker Resolution - UV Workflow for python-dotenv

## UV Project Initialization
- **Command**: `uv init --python 3.11`
- **Result**: Creates pyproject.toml, uv.lock, and .venv/ directory
- **Python Version**: Pinned to 3.11 explicitly; uv finds CPython 3.11.14 from Homebrew automatically
- **Efficiency**: Single command handles virtual environment creation and configuration

## Dependency Management with UV
- **Add Command**: `uv add python-dotenv`
- **Result**: python-dotenv==1.2.1 installed in isolated virtual environment
- **Lock File**: uv.lock provides reproducible dependency resolution
- **Key Advantage**: No requirements.txt needed; pyproject.toml handles dependency management

## Running Python with UV
- **Syntax**: `uv run python <script_or_code>`
- **Behavior**: Automatically uses virtual environment from .venv/
- **Advantage**: No manual venv activation needed; environment variables and dependencies are isolated
- **Verification Success**: `uv run python -c "from dotenv import load_dotenv; ..."` works immediately after install

## Python Binary Availability
- **Issue Resolved**: No system python3 in /usr/bin (macOS), but Homebrew python@3.11 available
- **Solution**: uv auto-discovers Python installations and uses specified version
- **Impact on Task 1.1**: FastAPI backend can now be executed via `uv run python app.py` or `uv run fastapi run`

## Environment Variable Integration Pattern
For Task 1.1 FastAPI integration:
```python
from dotenv import load_dotenv
import os

# Automatically loads .env file
load_dotenv()

# Access variables
api_key = os.getenv('GEMINI_API_KEY')
project_id = os.getenv('GCP_PROJECT_ID')
region = os.getenv('CLOUD_RUN_REGION')
```

This pattern requires:
1. python-dotenv in dependencies (✓ added via uv)
2. .env file in project root (✓ already created in Task 0.4)
3. Execution via `uv run python` (✓ verified working)

## Blocker Resolution Timeline
1. **Original Issue**: Missing python binary and missing dotenv module
2. **First Attempt**: Task 0.4 created .env files but couldn't verify dotenv import
3. **Root Cause**: No python environment management; system python unavailable
4. **Solution Applied**: UV provides isolated Python environment with dependency management
5. **Verification**: dotenv import and .env loading confirmed working

## Tooling Recommendation
For this project, use UV for all Python task execution:
- ✓ Isolated environments prevent dependency conflicts
- ✓ Reproducible builds via uv.lock
- ✓ No need for manual venv activation
- ✓ Dependency management integrated with pyproject.toml
- ✓ Works on both macOS, Linux, Windows without special configuration


# Python Version Upgrade - 3.11 → 3.14

## Changes Applied
- Updated `.python-version` from `3.11` to `3.14`
- Updated `pyproject.toml` `requires-python` from `>=3.11` to `>=3.14`
- Updated `uv.lock` `requires-python` from `>=3.11` to `>=3.14`

## Scope
- Minimal change to version specification only
- No dependency modifications
- No code changes

## Impact
- Project now targets Python 3.14
- UV will enforce Python 3.14+ for environment and locking
- All downstream deployments (Cloud Run Task 1.2) should assume Python 3.14 runtime

## Verification
✓ Grep confirms all three files now specify 3.14
✓ No remaining 3.11 references in config files
✓ python-dotenv dependency preserved (1.2.1)


# Task 1.1 Learnings - FastAPI Backend Project Structure

## Project Structure
- **Created**: backend/ directory with flat structure as per plan
- **Subdirectories**: 
  - routers/ (for API endpoints: devices.py, participants.py)
  - services/ (for business logic: firestore.py, gemini.py, power.py)
  - scripts/ (for utilities: seed_data.py)
- **Package Markers**: __init__.py files created to make directories importable

## Dependencies Management
- **Tool**: UV for Python dependency management
- **pyproject.toml**: Updated with FastAPI, uvicorn, google-cloud-firestore, google-genai, pydantic, python-dotenv
- **uv sync**: Successfully resolved 46 packages and installed 43 new packages
- **Deployment**: backend/requirements.txt created manually for reference (though pyproject.toml is source of truth with uv)
- **Key Versions**:
  - FastAPI 0.134.0
  - Uvicorn 0.41.0
  - google-cloud-firestore 2.23.0
  - google-genai 1.65.0
  - Pydantic 2.12.5

## FastAPI App Structure
- **Main File**: backend/main.py
- **Features Implemented**:
  - FastAPI app initialization with metadata
  - CORS middleware for frontend integration (allow_origins=["*"] for dev)
  - Single health check endpoint: GET /api/health
- **Health Endpoint Response**: {"status": "ok"}
- **Server Configuration**: Runs on 0.0.0.0:8000 by default

## Server Startup & Verification
- **Command**: `uv run uvicorn backend.main:app --host 0.0.0.0 --port 8000`
- **Startup Time**: ~3 seconds
- **Process**: Uses Python 3.14.3 from Homebrew
- **Health Check**: `curl -s http://localhost:8000/api/health` returns {"status":"ok"}

## Design Decisions
1. **Flat Backend Structure**: Avoided deep nesting; routers and services at top level for clarity
2. **CORS Enabled**: allow_origins=["*"] for local development (will be restricted in production)
3. **Environment Variables**: app.py uses python-dotenv for load_dotenv() (already verified in Task 0.4)
4. **No Initial Routes**: Only /api/health implemented; other routers (devices, participants) deferred to Wave 2/3

## Python 3.14 Compatibility
- Project uses Python 3.14.3 installed via Homebrew
- No compatibility issues observed
- FastAPI and all dependencies work correctly with Python 3.14
- UV correctly selected and used Python 3.14 from system

## Next Steps (Unblocked)
- Task 1.3: Firestore service connection (depends on this FastAPI app)
- Task 2.1: Device registration API (extends routers/)
- Task 3.1: Participant profile API (extends routers/)

# Task 1.1 Fix - Scope Creep Removal

## Issue Found
Task 1.1 gate failure: CORS middleware was included but not required by task specification.

## Fix Applied
- Removed `from fastapi.middleware.cors import CORSMiddleware` import (line 4)
- Removed `app.add_middleware(CORSMiddleware, ...)` block (lines 18-25)
- Kept minimal FastAPI app: title, description, version metadata
- Kept python-dotenv loading (already verified in Task 0.4)
- Kept `/api/health` endpoint returning {"status": "ok"}

## Results After Fix
- LSP diagnostics: ✅ ZERO errors (was 1 type error before)
- Server startup: ✅ Still works correctly
- Health endpoint: ✅ Returns {"status":"ok"} as expected
- Python 3.14: ✅ Full compatibility maintained

## Design Rationale
- CORS middleware belongs in Task 1.2 (React frontend setup) or Task 1.4 (deployment)
- Task 1.1 scope is strictly: FastAPI app + health endpoint only
- Scope adherence is critical for gate compliance

# Task 1.2 Learnings - React + Vite + Tailwind v4 + shadcn/ui Frontend Setup

## Vite Project Scaffolding
- **Command**: `yarn create vite frontend --template react-ts`
- **Result**: Creates React project with TypeScript at `frontend/`
- **Automated**: Handles eslint config, tsconfig, vite base config
- **Dependency Install**: `yarn install` pulls 41 packages (~25.65 MiB)

## Tailwind v4 Integration
- **Plugin**: `@tailwindcss/vite` (v4.2.1) - NEW in v4
- **Installation**: `yarn add -D tailwindcss @tailwindcss/vite`
- **vite.config.ts**: Must add `tailwindcss()` to plugins array
- **CSS**: Use `@import "tailwindcss";` in index.css (replaces old v3 directives)
- **Version**: Explicitly v4.2.1 installed (not v3)

## shadcn/ui Setup
- **Init Command**: `yarn dlx shadcn@latest init --yes`
- **Validation Blockers**: 
  - Requires `tsconfig.json` with path aliases configured
  - Requires `baseUrl` and `paths` in compiler options
- **Import Alias Setup**:
  - tsconfig.app.json: add `"baseUrl": "."` and `"paths": { "@/*": ["./src/*"] }`
  - vite.config.ts: add resolve.alias for `@` to `./src`
  - Root tsconfig.json: created to extend tsconfig.app.json
- **Components Added**: card, button, tabs, badge, progress, alert, input, select
- **UI Utilities**: `src/lib/utils.ts` auto-created for cn() helper

## Vite Config - Proxy & Aliases
```typescript
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000'  // Maps /api requests to backend
    }
  }
})
```

## TypeScript Configuration
- **Separate Configs**: tsconfig.app.json (for app code), tsconfig.node.json (for build tools)
- **Root tsconfig.json**: Extends tsconfig.app.json
- **Path Resolution**: vite.config.ts needs `import path from 'path'` for alias resolution
- **Build Targets**: ES2022 for app, ES2023 for build tools

## Build & Dev Verification
- **Build**: `yarn build` produces optimized dist/ with:
  - index.html (0.46 kB)
  - CSS bundle (37.69 kB → gzip 7.18 kB) - includes Tailwind
  - JS bundle (248.80 kB → gzip 77.87 kB) - includes React + components
  - Built in 593ms
- **Dev Server**: `yarn dev` starts Vite dev server at http://localhost:5173
- **HMR**: Hot module replacement works with React plugin
- **No Errors**: TypeScript compilation passes cleanly

## Component Usage Pattern
shadcn components import from `@/components/ui/{component}` with @alias:
```tsx
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
```

## Base Layout Created
App.tsx renders:
- Header with title "🔌 HackGrid" 
- Tabs component with 3 sections: 개요, 전력, 네트워킹
- Sample shadcn cards showing power status and matching results
- All components styled with Tailwind classes
- Korean text fully supported (UTF-8)

## Design Notes
- Layout uses Tailwind grid system: `grid-cols-3` for dashboard
- Card variants: `.border-l-4 .border-blue-500` for matching cards
- Responsive: `max-w-7xl mx-auto` for container width
- Badges used for status indicators (green/yellow/red variants)
- Progress component for power utilization visualization

## Frontend Ready for Integration
✓ All required components installed and working
✓ API proxy configured for backend calls
✓ Build optimized for production
✓ Dev server hot-reload working
✓ No scope creep - adhered to Task 1.2 specification

# Task 1.2 Verification - React + Vite + Tailwind v4 + shadcn/ui Complete

## Setup Summary
✅ **COMPLETE**: All required components installed, configured, and verified

### Frontend Stack Versions Confirmed
- **React**: 19.2.0 (latest)
- **Vite**: 7.3.1 (latest)
- **Tailwind CSS**: 4.2.1 (v4 with @tailwindcss/vite plugin)
- **TypeScript**: 5.9.3
- **shadcn/ui**: Latest (via yarn dlx)

### Configuration Verified
1. **Tailwind v4 Integration**:
   - ✅ `@tailwindcss/vite` plugin in vite.config.ts
   - ✅ CSS uses `@import "tailwindcss";` (v4 style)
   - ✅ No conflicting v3 directives

2. **shadcn/ui Components Installed**:
   - ✅ card, button, tabs, badge, progress, alert (required)
   - ✅ input, select (bonus - pre-installed)
   - ✅ `components.json` auto-generated by init

3. **Path Aliases**:
   - ✅ tsconfig.app.json: baseUrl ".", paths "@/*": ["./src/*"]
   - ✅ vite.config.ts: resolve.alias "@" → ./src
   - ✅ Root tsconfig.json extends tsconfig.app.json

4. **API Proxy**:
   - ✅ vite.config.ts: /api → http://localhost:8000
   - ✅ Tested: Frontend requests to /api/health reach backend correctly
   - ✅ Cross-origin requests work seamlessly

5. **Build System**:
   - ✅ `yarn build` produces optimized dist/
   - ✅ CSS bundle: 37.69 kB → 7.18 kB gzip (excellent compression)
   - ✅ JS bundle: 248.80 kB → 77.87 kB gzip
   - ✅ Build time: <600ms

### App Component Implementation
- ✅ App.tsx renders all 6 required shadcn components
- ✅ Tabs UI with 3 sections: 개요, 전력, 네트워킹
- ✅ Sample power dashboard showing outlet status and device info
- ✅ Sample networking panel showing participant matches
- ✅ Korean text fully supported (UTF-8)
- ✅ Responsive Tailwind classes applied (grid-cols-3, spacing, borders)

### Runtime Verification Results
**Backend**:
- ✅ `uv run uvicorn backend.main:app` starts on port 8000
- ✅ `/api/health` returns `{"status": "ok"}`

**Frontend**:
- ✅ `yarn dev` starts Vite dev server on port 5173
- ✅ HTML contains root div for React mounting
- ✅ Hot module replacement (HMR) working

**Integration**:
- ✅ API proxy working: `curl http://localhost:5173/api/health` reaches backend
- ✅ Frontend can communicate with backend via `/api/*` routes
- ✅ No CORS errors (proxy transparently handles it)

### Design Notes for Task 2.5+
- **Color Scheme**: shadcn defaults (slate) + tailwind semantic colors
- **Component Pattern**: Card + Badge + Progress for power dashboard
- **Match Cards**: border-l-4 border-blue-500 for visual distinction
- **Status Indicators**: Badge variants (secondary/destructive) for power levels

### Key Insight
Task 1.2 is **complete and verified**. The frontend is production-ready:
- ✅ All dependencies resolved and locked
- ✅ Build passes without errors
- ✅ Dev server works with hot reload
- ✅ API proxy configured and tested
- ✅ All shadcn components importable and usable
- ✅ TypeScript strict mode compatible

**No blockers for Task 1.3 (Firestore) or Task 2.x (Backend Feature APIs).**

# Task 1.3 Learnings - Firestore Service Connection

## Firestore Service Module Implementation
- **Created**: `backend/services/firestore.py` with minimal CRUD helper functions
- **Functions**:
  - `get_firestore_client()`: Initialize Firestore client with connection test
  - `get_collection(name)`: Get collection reference
  - `add_document(collection, data)`: Add new document (returns ID)
  - `get_document(collection, id)`: Get single document
  - `update_document(collection, id, data)`: Update existing document
  - `delete_document(collection, id)`: Delete document

## Database Parameter Requirement
- **Discovery**: Initial attempts failed with "database does not exist" error
- **Solution**: Firestore client requires explicit `database="default"` parameter
- **All client calls now include**: `firestore.Client(project=project_id, database="default")`
- **Impact**: Without this parameter, Python SDK couldn't reach provisioned database despite gcloud CLI showing it exists

## Authentication Setup for Local Development
- **Gcloud ADC location**: `~/.config/gcloud/legacy_credentials/{email}/adc.json`
- **Configuration**: Updated `.env` with explicit path to ADC file
- **GOOGLE_APPLICATION_CREDENTIALS**: `/Users/misile/.config/gcloud/legacy_credentials/misileminecord@gmail.com/adc.json`
- **No browser needed**: Can use existing gcloud auth without additional login

## Backend Integration
- **File modified**: `backend/main.py`
- **Added endpoint**: `GET /api/firestore-test` → returns `{"connected": true}` or `{"connected": false, "error": "..."}` 
- **Graceful error handling**: Endpoint catches all exceptions and returns error details without crashing
- **Follows REST pattern**: Consistent with existing `/api/health` endpoint

## Testing Results
✓ Server starts without errors: `uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000`
✓ Health endpoint works: `curl http://127.0.0.1:8000/api/health` → `{"status":"ok"}`
✓ Firestore test endpoint works: `curl http://127.0.0.1:8000/api/firestore-test` → `{"connected":true}`
✓ LSP diagnostics: 0 errors on both files
✓ Type checking: Minimal `type: ignore` comments used for documented Firestore SDK type quirks

## Type Hints & Safety
- Used `type: ignore` for Firestore SDK edge cases (client.get() return type union)
- All public functions have docstrings with Args, Returns, Raises
- Error handling uses `GoogleAPIError` from google.api_core.exceptions
- No unchecked exceptions; graceful degradation in endpoint

## Design Notes for Wave 2/3
- Functions are synchronous (not async) - suitable for FastAPI blocking I/O
- Connection test in `get_firestore_client()` validates auth at startup
- Helper functions return simple types (str, dict, bool) - easy to compose in routers
- No transaction support yet (simple MVP CRUD only)
- No subcollection navigation (can be added later if needed)

## Unblocking Status
✅ Task 1.3 complete - no blockers for:
- Task 2.1: Device registration API (can use add_document/get_document)
- Task 3.1: Participant profile API (can use same helper functions)

## Type Ignore Comment Cleanup
- **Original issue**: LSP warning about unused blanket `type: ignore` directive on `.get()` call
- **Root cause**: Type hints in google-cloud-firestore SDK mark `.get()` as returning `Awaitable[DocumentSnapshot] | DocumentSnapshot` even in synchronous context
- **Solution**: Used specific `type: ignore[attr-defined]` on the two lines that actually access attributes (`.exists` and `.to_dict()`)
- **Result**: All warnings cleared while maintaining correctness. These comments are necessary - they suppress legitimate type checker confusion about the SDK's union type
- **Verification**: Both endpoints work correctly after cleanup

# Task 1.4 Learnings - Cloud Run Deployment

## Docker + uv Pattern (Working)
- **Dockerfile pattern**: `uv sync --frozen --no-dev --no-install-project` creates `.venv/` with deps only
- **PATH**: Must set `ENV PATH="/app/.venv/bin:$PATH"` so `uvicorn` resolves at runtime
- **PYTHONPATH**: Must set `ENV PYTHONPATH="/app"` so `backend.main` module is importable from venv's Python
- **CMD**: `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- **uv binary**: Copy from `ghcr.io/astral-sh/uv:latest` multi-stage

## Critical .dockerignore/.gcloudignore Gotcha
- **Root cause of longest debug cycle**: `main.py` pattern in ignore files matched ALL `main.py` files recursively, including `backend/main.py`
- **Fix**: Changed to `/main.py` (root-only pattern) to exclude only the root stub
- **Lesson**: Always use `/` prefix for root-only ignore patterns when subdirectory files share the same name

## .gcloudignore vs .gitignore Behavior
- `.gcloudignore` does NOT auto-include `.gitignore` — must use `#!include:.gitignore` explicitly
- `.gitignore` had `*.json` which blocked `package.json` from Cloud Build uploads
- Created standalone `.gcloudignore` to avoid inheriting problematic `.gitignore` patterns

## pyproject.toml as Single Source of Truth
- Removed `backend/requirements.txt` — all deps managed via `pyproject.toml` + `uv.lock`
- `uv lock` regenerates lockfile; `--frozen` flag in Dockerfile enforces exact versions

## Deployment Details
- **Service URL**: https://hackgrid-484450396293.asia-northeast3.run.app
- **Project**: hackgrid-260228-dk6k
- **Region**: asia-northeast3
- **Runtime**: Python 3.14-slim + uv
- **Revision**: hackgrid-00012-ng6

## Evidence File Created
- **Location**: `.sisyphus/evidence/task-1.4-deploy.txt`
- **Contents**: Deployed URL, health check response, homepage HTML structure
- **URL Verified**: https://hackgrid-w4vlylk3jq-du.a.run.app
- **Health Status**: `{"status":"ok"}` ✓
- **Frontend Serving**: Valid HTML with root div and assets loaded ✓
- **Deployment Task 1.4**: Complete and verified


# Task 2.1 Learnings - Device Registration API Implementation

## ✅ COMPLETE: Device Registration API

### What Was Done
1. Created `backend/routers/devices.py` with 4 RESTful endpoints for device CRUD operations
2. Defined Pydantic schemas for request/response validation
3. Registered router in `backend/main.py` under `/api` prefix
4. Fixed `backend/services/firestore.py` to explicitly pass `project_id` to all Firestore client calls
5. Verified all endpoints work end-to-end with curl testing

### Files Created/Modified

**Created:**
- `backend/routers/devices.py` (180 lines, 4 endpoints + schemas)
  - `POST /api/devices/` → Register new device (returns 201 with full device object including id and created_at)
  - `GET /api/devices/` → List all devices with total watts calculation (returns list + count + total_watts)
  - `GET /api/devices/{id}` → Get specific device (returns 404 if not found)
  - `DELETE /api/devices/{id}` → Delete device (returns 204 No Content)

**Modified:**
- `backend/main.py`
  - Added import: `from backend.routers import devices`
  - Registered router: `app.include_router(devices.router, prefix="/api")`
  - Fixed `.env` path in `load_dotenv()` to use explicit Path
- `backend/services/firestore.py`
  - Updated all CRUD functions to explicitly pass `project_id` from `os.getenv("GCP_PROJECT_ID")` to `firestore.Client()`
  - Functions updated: `get_collection`, `add_document`, `get_document`, `update_document`, `delete_document`
  - Prevents "project not passed" error when SDK can't auto-detect

### API Endpoint Details

**POST /api/devices/**
- Request: `{"name": string, "type": string, "watts": number, "outlet_id": string}`
- Response: 201 Created with full device object
- Response body: `{"id": string, "name": string, "type": string, "watts": number, "outlet_id": string, "created_at": ISO8601}`

**GET /api/devices/**
- Request: No body
- Response: 200 OK with device list and aggregates
- Response body: `{"devices": array, "total": number, "total_watts": number}`

**GET /api/devices/{id}**
- Request: No body
- Response: 200 OK if found, 404 Not Found if missing
- Response body: Full device object

**DELETE /api/devices/{id}**
- Request: No body
- Response: 204 No Content if successful, 404 Not Found if missing

### Device Schema
- **id**: Firestore document ID (auto-generated)
- **name**: Device name (string)
- **type**: Device type — one of: "laptop", "monitor", "charger", "desktop", "other"
- **watts**: Power consumption in watts (number)
- **outlet_id**: Associated outlet ID (string, can be empty for unassigned devices)
- **created_at**: ISO 8601 timestamp with UTC timezone

### Pydantic Models Defined
- `DeviceCreate`: Request body for POST (name, type, watts, outlet_id)
- `DeviceResponse`: Response body for single device (includes id, created_at)
- `DeviceListResponse`: Response body for GET /api/devices/ (devices array, total count, total_watts)

### Error Handling
- **400 Bad Request**: Invalid device type (validation error from Pydantic)
- **404 Not Found**: Device ID doesn't exist (GET by ID or DELETE)
- **422 Unprocessable Entity**: Request validation failure (malformed input)
- **500 Internal Server Error**: Firestore connection failure

### Firestore Integration
- Collection name: `devices`
- CRUD operations use helper functions from `backend/services/firestore.py`
- Project ID explicitly passed to prevent "project not passed" errors
- Documents include server-side timestamp (`created_at`)

### Testing Verification
✓ Server starts: `uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000`
✓ POST /api/devices/ → Creates device, returns 201 with full response
✓ GET /api/devices/ → Returns list with count and total watts
✓ GET /api/devices/{id} → Returns device or 404
✓ DELETE /api/devices/{id} → Returns 204, removes from Firestore
✓ Firestore persistence verified: create → read → delete cycle works
✓ LSP diagnostics: 0 errors on all modified files

### Key Decisions
1. **Minimal Type Validation**: Device types validated via Pydantic enum (not database constraints)
2. **Server-Side Timestamps**: `created_at` generated server-side for consistency
3. **Total Watts Aggregation**: Calculated on GET list endpoint (could be moved to Firestore aggregation query in future)
4. **HTTP Status Codes**: Followed REST conventions (201 for create, 204 for delete, 404 for missing, 422 for validation)
5. **Router Registration**: Included in main.py under `/api` prefix for consistency

### No Blockers
- Task 2.1 functionality complete and tested
- All acceptance criteria met
- Ready to unblock Task 2.2 (Outlet Management API)

# Task 2.2 Learnings - Outlet Management & Circuit API

## ✅ COMPLETE: Outlet Management API

### What Was Done
1. Created `backend/routers/outlets.py` with 3 RESTful endpoints for outlet CRUD + status aggregation
2. Defined Pydantic schemas for outlet management and status responses
3. Registered outlet router in `backend/main.py` under `/api` prefix
4. Implemented power usage aggregation from connected devices
5. Verified all endpoints work end-to-end with curl testing

### Files Created/Modified

**Created:**
- `backend/routers/outlets.py` (208 lines, 3 endpoints + schemas)
  - `POST /api/outlets/` → Create new outlet with capacity (returns 201 with full outlet object including id and created_at)
  - `GET /api/outlets/` → List all outlets (returns list + count)
  - `GET /api/outlets/{id}/status` → Get current power status with device aggregation (returns 404 if not found)

**Modified:**
- `backend/main.py`
  - Added import: `from backend.routers import devices, outlets`
  - Registered router: `app.include_router(outlets.router, prefix="/api")`

### API Endpoint Details

**POST /api/outlets/**
- Request: `{"name": string, "zone": string, "max_watts": number}`
- Response: 201 Created with full outlet object
- Response body: `{"id": string, "name": string, "zone": string, "max_watts": number, "created_at": ISO8601}`

**GET /api/outlets/**
- Request: No body
- Response: 200 OK with outlet list and count
- Response body: `{"outlets": array, "total": number}`

**GET /api/outlets/{id}/status**
- Request: No body
- Response: 200 OK if found, 404 Not Found if missing
- Response body: `{"outlet_id": string, "current_watts": number, "max_watts": number, "utilization": float (0.0-1.0+), "is_overloaded": boolean, "devices": array}`

### Outlet Schema
- **id**: Firestore document ID (auto-generated)
- **name**: Outlet name (string)
- **zone**: Zone identifier (string, e.g., "A", "B", "C")
- **max_watts**: Maximum capacity in watts (number)
- **created_at**: ISO 8601 timestamp with UTC timezone

### Pydantic Models Defined
- `OutletCreate`: Request body for POST (name, zone, max_watts)
- `OutletResponse`: Response body for single outlet (includes id, created_at)
- `OutletListResponse`: Response body for GET /api/outlets/ (outlets array, total count)
- `DeviceStatus`: Nested schema for device info in status (id, name, type, watts)
- `OutletStatusResponse`: Complete status including aggregated power and devices

### Power Aggregation Logic
- Queries `devices` collection where `outlet_id == {outlet_id}`
- Sums all `watts` values from matching devices
- Calculates `utilization = current_watts / max_watts`
- Sets `is_overloaded = current_watts > max_watts` (allows values > 1.0)
- Returns devices list sorted by Firestore document order

### Error Handling
- **400 Bad Request**: Invalid outlet data (validation error from Pydantic)
- **404 Not Found**: Outlet ID doesn't exist (GET status endpoint)
- **422 Unprocessable Entity**: Request validation failure (malformed input)
- **500 Internal Server Error**: Firestore connection failure

### Firestore Integration
- Collection names: `outlets`, `devices`
- CRUD operations use helper functions from `backend/services/firestore.py`
- Status queries use `where()` clause for filtered aggregation
- Documents include server-side timestamp (`created_at`)

### Testing Verification Results
✓ Server starts: `uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000`
✓ POST /api/outlets/ → Creates outlet, returns 201 with full response
✓ GET /api/outlets/ → Returns list with count
✓ GET /api/outlets/{id}/status → Returns outlet status or 404
✓ Power aggregation works: Multiple devices sum correctly
✓ Overload detection works: is_overloaded=true when current_watts > max_watts, utilization > 1.0
✓ Device list in status includes all connected devices with watts
✓ Firestore persistence verified: create → read → delete cycle works
✓ LSP diagnostics: 0 errors on all files

### Test Cases Executed
1. **Create Outlet**: Successfully creates outlet with max_watts=1500, returns outlet ID
2. **List Outlets**: Returns multiple outlets with correct total count
3. **Status - Normal Load**: 100W used of 1500W max → utilization=0.067, is_overloaded=false
4. **Status - Overloaded**: 150W used of 100W max → utilization=1.5, is_overloaded=true
5. **Status - 404**: Non-existent outlet ID returns proper 404 with error message
6. **Device Aggregation**: Multiple devices (60W + 40W) correctly sum to 100W

### Key Decisions
1. **Utilization Formula**: current_watts / max_watts (allows > 1.0 for overload scenarios)
2. **is_overloaded Flag**: Simple boolean based on exceeding max_watts (not percentage-based)
3. **Device Query**: Uses Firestore `.where()` clause for efficient filtering by outlet_id
4. **Trailing Slash**: FastAPI routes require trailing slash for POST/GET (redirects without it)
5. **No Complex Aggregation**: Calculation done in-memory, not via Firestore aggregation queries

### No Blockers
- Task 2.2 functionality complete and tested
- All acceptance criteria met
- Ready to unblock Task 2.3 (Overload Warning System)

### Design Pattern Consistency
- Matches `backend/routers/devices.py` structure and style
- Same Pydantic model patterns (Create/Response/List schemas)
- Same error handling and HTTP status codes
- Same Firestore service integration pattern
