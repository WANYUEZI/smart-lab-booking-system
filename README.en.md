# Smart Lab Booking System

[简体中文](README.md) | **English**

A full-stack booking platform for university laboratories: students reserve labs and equipment online, admins approve requests and issue door access codes, and the system also covers timetable import, a booking calendar, an operation audit log, plus an AI assistant that queries real data and drafts booking confirmations.

The goal is a **runnable, demoable, extensible course / personal project**. The frontend is Vue 3 + Element Plus, the backend is FastAPI + MySQL, and the AI layer uses LangGraph with tool calling and Chroma retrieval-augmented generation.

![Login page](docs/images/login.png)

## Feature overview

### Core booking flow
- Three roles (student / teacher / admin) with JWT authentication; the admin menu is gated by role
- Lab list, detail, equipment inventory, capacity and opening-hours management
- Booking by date and specific time slot; a whole lab or a specific piece of equipment
- Headcount validation (1 to the lab's capacity)
- Holiday blackout ranges, timetable conflicts, opening-hours checks, and booking conflict detection
- Booking approval: admins approve or reject, and can attach a door access code on approval
- Approval list shows the booker's name and registered phone number; students see their access code under "My bookings"
- Cancellation and status transitions (pending / approved / rejected / cancelled / expired)

### Administration
- CRUD for labs, equipment and users
- Self-registration toggle (when off, the registration endpoint rejects outright)
- Bulk account import / export (CSV / XLSX, role mapping, duplicate accounts skipped)
- Timetable import / manual entry / export / clear, with occupancy resolved by effective range + weekday + period
- Configurable period times (six major periods stored in the database; both booking checks and AI queries respect them)
- Booking calendar: courses, bookings, pending counts and holidays per period; consecutive periods merge into a single booking
- Operation log: filterable and countable across logins, bookings, approvals, CRUD, uploads and AI conversations

### AI assistant
- Streaming (SSE) answers with the tool-calling trace visible to the user
- Six LangGraph tools: labs, equipment, single-lab occupancy, cross-lab availability, my bookings, booking confirmation
- Cross-lab availability in one pass, filtered by capacity, opening hours, holidays, timetable and existing bookings
- Two sources of truth — the RAG knowledge base and live database opening hours — with the knowledge source shown
- Server-side pending actions: the model only produces a `pending_action`, and the booking is written only after the user clicks confirm; entries expire after 15 minutes
- Conversation persistence, history list, suggested questions, copy, regenerate, and thumbs up/down feedback
- Per-user rate limiting, history trimming, tool-result trimming, and logs for tool arguments and latency
- A fixed 30-case evaluation set: `backend/data/ai_eval_cases.json`

## Tech stack

| Layer    | Technology                                                              |
| -------- | ----------------------------------------------------------------------- |
| Frontend | Vue 3, Vite, Element Plus, Vue Router, Axios                            |
| Backend  | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic Settings, PyJWT, bcrypt    |
| Database | MySQL 8 (utf8mb4)                                                       |
| AI       | LangGraph, LangChain OpenAI, Chroma, ONNX bge-small-zh-v1.5, SSE        |
| Tooling  | PowerShell local dev, npm build, GitHub Actions                         |

## Architecture

```mermaid
flowchart LR
  U[Browser / Vue 3] -->|REST + SSE| A[FastAPI API layer]
  A --> S[Service layer]
  S --> DB[(MySQL)]
  S --> KB[(Chroma knowledge base)]
  S --> LLM[OpenAI-compatible model]
  S --> FS[Local uploads / logs]
```

AI request path:

```mermaid
flowchart TD
  Q[User question] --> R[Rate limit / history trim / session binding]
  R --> K[Knowledge retrieval + live lab context from DB]
  K --> G[LangGraph: agent ⇄ tools]
  G --> T1[Query labs / equipment / occupancy / cross-lab availability / my bookings]
  G --> T2[create_reservation emits a pending action]
  T2 --> P[(ai_pending_actions)]
  P --> C[Confirmation card in the UI]
  C -->|User clicks confirm| W[Booking actually submitted → pending review]
  G --> SSE[SSE: status / sources / tool / token / action / done]
```

## Quick start

### 1. Prerequisites

- Python 3.12+
- Node.js 20+
- MySQL 8+

Create the database:

```sql
CREATE DATABASE lab_booking DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# Edit .env: database password, JWT_SECRET_KEY, LLM_API_KEY
```

Download the local embedding model (~90 MB, not committed to the repo):

```text
Source: bge-small-zh-v1.5 ONNX build from HuggingFace / ModelScope
Target: backend/models/bge-small-zh-v1.5-onnx/
Files:  model.onnx, tokenizer.json
```

Without the model, ordinary booking features still work; only knowledge-base retrieval in the AI assistant is unavailable.

Seed tables and demo data:

```powershell
# Runs create_all; inserts 8 labs with sample equipment
python seed_data.py

# Creates an admin account (interactive password prompt)
python create_admin.py --username admin --name 管理员
```

Run it:

```powershell
python -m uvicorn app.main:app --port 8000
```

Health check: <http://127.0.0.1:8000/api/health>
Swagger UI: <http://127.0.0.1:8000/docs>

### 3. Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173> and sign in with the admin account you just created.

> Self-registration only allows students and teachers. Admins must be created through `create_admin.py` or the admin console.

### 4. Optional configuration

- `backend/data/kb/*.md` — knowledge base documents; the Chroma collection is rebuilt automatically on restart
- `LLM_API_KEY` in `backend/.env` — when empty, AI chat is unavailable but everything else keeps working
- Default period times are written on the first timetable query and can be edited under "Timetable import → Period times"

## Project layout

```text
.
├── backend/
│   ├── app/
│   │   ├── api/          # Routes
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic request/response
│   │   ├── services/     # Business logic, AI, RAG, timetable, calendar
│   │   ├── common/       # Unified response, exceptions, logging
│   │   ├── utils/        # JWT, password hashing
│   │   ├── config.py
│   │   └── main.py
│   ├── data/
│   │   ├── kb/           # Knowledge base Markdown
│   │   ├── chroma/       # Vector store (generated locally, not committed)
│   │   └── ai_eval_cases.json
│   ├── create_admin.py
│   ├── seed_data.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── views/
│   │   ├── layout/
│   │   └── router/
│   └── package.json
├── docs/
│   ├── ARCHITECTURE.md
│   └── images/
├── .github/workflows/ci.yml
├── LICENSE
└── README.md
```

## API and data conventions

- Every endpoint is mounted under `/api` and returns `{ code, message, data }`
- The full API surface is browsable and testable through Swagger
- Tables: users, labs, equipment, bookings, holidays, timetable, period times, system switches, operation logs, plus AI conversations / messages / pending actions / feedback
- Booking status: `0 pending / 1 approved / 2 rejected / 3 cancelled / 4 expired`
- Roles: `student`, `teacher`, `admin`

## AI evaluation

The fixed evaluation set lives in [`backend/data/ai_eval_cases.json`](backend/data/ai_eval_cases.json) and covers:

- Labs / equipment / occupancy / my bookings
- Cross-lab availability and capacity filtering
- Vague time follow-ups, non-existent labs
- The booking confirmation flow
- Unauthorized actions (cancelling, approving, editing someone else's booking)
- Refusing off-topic questions
- Consistency between knowledge-base opening hours and the database

Re-run it whenever you change prompts, tools or models, and record tool selection, answer correctness, and whether a refusal was the right call.

## Security notes

- **Never commit `backend/.env`**; the repo only ships `.env.example`
- Rotate `JWT_SECRET_KEY`, the database password and `LLM_API_KEY` before publishing
- Self-registration is hard-limited to students and teachers; admins are created by script so nobody can escalate through the registration endpoint
- Uploads, logs, the Chroma vector store, `node_modules` and `.venv` are all gitignored
- Rate limiting is currently an in-process, in-memory implementation — replace it with Redis for multi-worker deployments

## What this project demonstrates

- A solo-built Vue 3 + FastAPI + MySQL lab booking system covering RBAC, conflict validation, approval flow, timetable import, calendar aggregation and operation auditing
- A LangGraph tool-calling assistant with six business tools, SSE streaming, RAG retrieval, and visible knowledge provenance
- A server-side pending-action design that moves AI writes from prompt-level restraint to "write only after an explicit click", eliminating accidental submissions
- A 30-case fixed evaluation set that regression-tests tool selection, answer correctness and refusal boundaries

## Roadmap

- [ ] Approval notifications (email / Feishu)
- [ ] Multiple admins with fine-grained permissions
- [ ] Lab usage statistics and report export
- [ ] One-command startup with Docker Compose
- [ ] Automated AI evaluation and a metrics dashboard
- [ ] Mobile layout and PWA support

## License

[MIT](LICENSE)
