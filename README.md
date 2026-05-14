# AI Resume Matcher

An autonomous AI recruitment agent platform that matches resumes to job descriptions, ranks candidates, and provides proactive hiring insights. The system features a multi-tool agent loop with real-time streaming, self-reflection, persistent memory, and human-in-the-loop safety controls.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Architecture Design](#architecture-design)
  - [System Architecture](#system-architecture)
  - [Backend Architecture](#backend-architecture)
  - [Frontend Architecture](#frontend-architecture)
  - [Agent Architecture](#agent-architecture)
- [Data Flow](#data-flow)
  - [Resume Upload Flow](#resume-upload-flow)
  - [Agent Query Flow](#agent-query-flow)
  - [Streaming Response Flow](#streaming-response-flow)
  - [Matching & Ranking Flow](#matching--ranking-flow)
  - [Proactive Insight Flow](#proactive-insight-flow)
- [API Reference](#api-reference)
- [Database Schema](#database-schema)
- [Agent Tool Reference](#agent-tool-reference)
- [Configuration](#configuration)
- [Getting Started](#getting-started)

---

## Overview

AI Resume Matcher is a full-stack recruitment platform where an autonomous AI agent acts as a recruiter's assistant. Rather than simple keyword matching, the agent reasons about queries, selects appropriate tools, executes multi-step plans, reflects on response quality, and learns recruiter preferences over time.

The agent operates in a tool-calling loop (up to 6 iterations per request) where it autonomously decides which of its 13 available tools to invoke based on the user's natural language query. It streams responses in real time via Server-Sent Events, evaluates its own output quality, and requests human confirmation before high-impact actions.

---

## Key Features

- **Autonomous Agent Loop** --- Multi-turn tool execution with up to 6 iterations per request. The agent decides which tools to call, interprets results, and chains actions without explicit step-by-step instructions.

- **13 Specialized Tools** --- Search candidates, match resumes, rank applicants, retrieve stats, create goal plans, save/recall preferences, generate proactive insights, and request human confirmation or clarification.

- **Real-Time Streaming** --- Server-Sent Events deliver tokens, tool usage status, reflection scores, and pending actions as they happen.

- **Self-Reflection** --- Every agent response is scored on completeness, accuracy, and helpfulness (1-10 each). Responses scoring below 7/10 are automatically improved using the same data.

- **Persistent Memory** --- The agent saves recruiter preferences, facts, and behavioral patterns across sessions and recalls them when relevant.

- **Proactive Matching** --- When a resume is uploaded or a job is created, the system automatically matches it against all existing counterparts and surfaces strong matches (>= 65%) as insights.

- **Human-in-the-Loop** --- The agent requests explicit confirmation before irreversible actions and asks for clarification on ambiguous requests.

- **Hybrid Scoring Algorithm** --- Resume-job matching combines skill overlap (60% weight) with semantic similarity (40% weight) using sentence-transformer embeddings.

- **Safety Guardrails** --- Prompt injection detection (13 patterns), PII redaction (SSN, credit cards), input/output length limits, and output sanitization.

- **Resume Parsing** --- Supports PDF (with OCR fallback via pytesseract) and DOCX formats. LLM-based skill extraction normalizes skills to canonical names.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend Framework** | FastAPI 0.115.0 | Async REST API with automatic OpenAPI docs |
| **Database** | SQLite via SQLAlchemy 2.0.35 | Persistent storage for resumes, jobs, sessions, memories |
| **LLM** | OpenAI gpt-4o-mini | Agent reasoning, skill extraction, reflection, planning |
| **Embeddings** | sentence-transformers (all-MiniLM-L6-v2) | 384-dim vectors for semantic similarity |
| **Document Parsing** | PyMuPDF 1.24.10 + python-docx 1.1.2 | PDF/DOCX text extraction |
| **OCR Fallback** | pytesseract + pdf2image | Scanned PDF handling (300 DPI) |
| **Frontend** | React 18 + TypeScript | Single-page application |
| **Styling** | Tailwind CSS 3.4 | Utility-first CSS framework |
| **HTTP Client** | Axios | REST API calls from frontend |
| **Icons** | Lucide React | SVG icon library |
| **Markdown Rendering** | react-markdown + remark-gfm | Rich text formatting in chat |
| **Server** | Uvicorn 0.30.6 | ASGI server on port 8003 |

---

## Architecture Design

### System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENT (Browser)                          │
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐│
│  │Dashboard │ │ Resumes  │ │   Jobs   │ │ Matcher  │ │  Chat  ││
│  │  Page    │ │  Page    │ │  Page    │ │  Page    │ │  Page  ││
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └───┬────┘│
│       └─────────────┴────────────┴────────────┴───────────┘     │
│                             │                                    │
│                    Axios / SSE Fetch                              │
└─────────────────────────────┬────────────────────────────────────┘
                              │ HTTP / SSE
┌─────────────────────────────┴────────────────────────────────────┐
│                     FastAPI Backend (port 8003)                   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    Middleware Layer                          │ │
│  │  Rate Limiter (60/min global, 15/min agent)  │  CORS (*)   │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────────┐  │
│  │ /resume/*  │ │  /jobs/*   │ │ /matcher/* │ │  /query/*    │  │
│  │  Router    │ │  Router    │ │  Router    │ │ Agent Router │  │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘ └──────┬───────┘  │
│        │              │              │               │           │
│  ┌─────┴──────────────┴──────────────┴───────────────┴────────┐  │
│  │                     Service Layer                          │  │
│  │                                                            │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │  │
│  │  │ Parser       │  │ Matcher      │  │ Agent Service    │ │  │
│  │  │ Service      │  │ Service      │  │ (Tool Loop)      │ │  │
│  │  └──────┬───────┘  └──────┬───────┘  └────────┬─────────┘ │  │
│  │         │                 │                    │           │  │
│  │  ┌──────┴───────┐  ┌─────┴────────┐  ┌───────┴─────────┐ │  │
│  │  │ LLM Parser   │  │ Embedding    │  │ Agent Tools     │ │  │
│  │  │ (gpt-4o-mini)│  │ Service      │  │ (13 tools)      │ │  │
│  │  └──────────────┘  │(MiniLM-L6-v2)│  └───────┬─────────┘ │  │
│  │                    └──────────────┘          │           │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌───────┴─────────┐ │  │
│  │  │ Guardrails   │  │ Proactive    │  │ Reflection      │ │  │
│  │  │ Service      │  │ Service      │  │ Service         │ │  │
│  │  └──────────────┘  └──────────────┘  └─────────────────┘ │  │
│  │                                                            │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐ │  │
│  │  │ Context      │  │ Retry +      │  │ Cache Service   │ │  │
│  │  │ Manager      │  │ Circuit Brkr │  │ (TTL caches)    │ │  │
│  │  └──────────────┘  └──────────────┘  └─────────────────┘ │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                   Repository Layer                         │  │
│  │  resume_repo │ job_repo │ chat_repo │ memory_repo │       │  │
│  │  candidate_repo                                            │  │
│  └─────────────────────────────┬──────────────────────────────┘  │
│                                │                                 │
│  ┌─────────────────────────────┴──────────────────────────────┐  │
│  │                  SQLite Database                            │  │
│  │  resumes │ jobs │ chat_sessions │ chat_messages │           │  │
│  │  agent_memories │ proactive_insights                       │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┴──────────┐
                    │   External APIs     │
                    │  OpenAI gpt-4o-mini │
                    └────────────────────┘
```

### Backend Architecture

The backend follows a **modular layered architecture** inspired by NestJS conventions:

```
app/
├── api/routes/          ← Controller layer (HTTP endpoints)
│   ├── agent.py         ← Agent chat, sessions, insights, memories
│   ├── resume.py        ← Resume CRUD + file upload
│   ├── jobs.py          ← Job CRUD
│   └── matcher.py       ← Matching & ranking endpoints
├── services/            ← Business logic layer
│   ├── agent_service.py ← Core agent loop, streaming, reflection
│   ├── agent_tools.py   ← 13 tool definitions + execution dispatcher
│   ├── reflection_service.py  ← Response quality evaluation
│   ├── proactive_service.py   ← Auto-matching on upload
│   ├── matcher_service.py     ← Hybrid scoring algorithm
│   ├── embedding_service.py   ← Sentence-transformer embeddings
│   ├── llm_parser.py          ← LLM-based skill extraction
│   ├── parser_service.py      ← PDF/DOCX text extraction
│   ├── guardrails_service.py  ← Safety, PII redaction
│   ├── context_manager.py     ← Conversation compression
│   ├── retry_service.py       ← Retry + circuit breaker
│   └── cache_service.py       ← TTL caches (embeddings, matches, skills)
├── repositories/        ← Data access layer
│   ├── resume_repo.py
│   ├── job_repo.py
│   ├── chat_repo.py
│   ├── memory_repo.py
│   └── candidate_repo.py   ← Advanced multi-factor search
├── models/              ← SQLAlchemy ORM models
│   ├── resume.py
│   ├── job.py
│   ├── chat_session.py  ← ChatSession + ChatMessage
│   └── agent_memory.py  ← AgentMemory + ProactiveInsight
├── schemas/             ← Pydantic request/response models
│   ├── resume.py
│   ├── job.py
│   ├── matcher.py
│   └── agent.py
├── core/
│   ├── config.py        ← Pydantic settings (env vars)
│   └── database.py      ← SQLAlchemy engine + session factory
├── middleware/
│   └── rate_limiter.py  ← Token bucket rate limiting
├── utils/
│   └── skills.py        ← Hardcoded skill list + regex extraction
└── main.py              ← FastAPI app initialization
```

**Layer responsibilities:**

| Layer | Responsibility |
|-------|---------------|
| **Routes** | HTTP request handling, input validation, response serialization |
| **Services** | Business logic, orchestration, external API calls |
| **Repositories** | Database queries, ORM operations, data access |
| **Models** | Database schema definitions (SQLAlchemy ORM) |
| **Schemas** | Request/response validation (Pydantic) |

### Frontend Architecture

```
frontend/src/
├── components/
│   └── Layout.tsx       ← Sidebar navigation + page shell
├── pages/
│   ├── DashboardPage.tsx   ← Stats, insights, recent items
│   ├── ResumesPage.tsx     ← Resume CRUD with file upload
│   ├── JobsPage.tsx        ← Job posting management
│   ├── MatcherPage.tsx     ← 1:1 resume-job matching with score ring
│   ├── RankingPage.tsx     ← Multi-candidate ranking with podium
│   └── ChatPage.tsx        ← Agent chat with history panel + markdown
├── services/
│   └── api.ts           ← Axios client + SSE stream parser
├── types/
│   └── index.ts         ← TypeScript interfaces
├── App.tsx              ← React Router configuration
├── main.tsx             ← React DOM entry point
└── index.css            ← Tailwind layers + component classes
```

**Pages and their data sources:**

| Page | API Endpoints Used |
|------|--------------------|
| Dashboard | `GET /resume/`, `GET /jobs/`, `GET /query/insights` |
| Resumes | `POST /resume/upload`, `GET /resume/`, `DELETE /resume/{id}` |
| Jobs | `POST /jobs/create`, `GET /jobs/`, `PUT /jobs/{id}`, `DELETE /jobs/{id}` |
| Matcher | `GET /resume/`, `GET /jobs/`, `POST /matcher/match` |
| Ranking | `GET /resume/`, `GET /jobs/`, `POST /matcher/rank` |
| Chat | `POST /query/stream`, `GET /query/sessions`, `GET /query/sessions/{id}`, `DELETE /query/sessions/{id}` |

### Agent Architecture

The agent is the core differentiator of this platform. It operates as an autonomous reasoning engine:

```
┌─────────────────────────────────────────────────────────────────┐
│                        AGENT SERVICE                             │
│                                                                  │
│  User Message                                                    │
│       │                                                          │
│       ▼                                                          │
│  ┌──────────────┐                                                │
│  │  Guardrails  │──── Reject ──► Error Response                  │
│  │  Validation  │                                                │
│  └──────┬───────┘                                                │
│         │ Pass                                                   │
│         ▼                                                        │
│  ┌──────────────┐                                                │
│  │ Memory Recall│──── Inject relevant memories into context      │
│  └──────┬───────┘                                                │
│         │                                                        │
│         ▼                                                        │
│  ┌──────────────────────────────────────────────────────┐        │
│  │              TOOL LOOP (max 6 iterations)            │        │
│  │                                                      │        │
│  │  ┌──────────┐    ┌──────────┐    ┌──────────────┐   │        │
│  │  │  LLM     │───►│  Tool    │───►│   Execute    │   │        │
│  │  │  Decide  │    │  Parse   │    │   Tool       │   │        │
│  │  │          │    │          │    │              │   │        │
│  │  │ gpt-4o-  │    │ Extract  │    │ Run against  │   │        │
│  │  │ mini     │    │ name +   │    │ database via │   │        │
│  │  │ temp=0.1 │    │ args     │    │ repositories │   │        │
│  │  └──────────┘    └──────────┘    └──────┬───────┘   │        │
│  │       ▲                                 │           │        │
│  │       │         Tool Result JSON        │           │        │
│  │       └─────────────────────────────────┘           │        │
│  │                                                      │        │
│  │  Exit conditions:                                    │        │
│  │  - LLM returns text (no tool call) ─► final reply    │        │
│  │  - HITL tool called ─► pause + pending_action        │        │
│  │  - Max iterations reached ─► fallback message        │        │
│  └──────────────────────────────────────────────────────┘        │
│         │                                                        │
│         ▼                                                        │
│  ┌──────────────┐                                                │
│  │  Reflection  │──── Score < 7? ──► Improvement Loop            │
│  │  Evaluation  │                                                │
│  │  (3 dims)    │──── Score >= 7? ──► Final Reply                │
│  └──────────────┘                                                │
│         │                                                        │
│         ▼                                                        │
│  ┌──────────────┐                                                │
│  │  Sanitize    │──── PII redaction, length truncation            │
│  │  Output      │                                                │
│  └──────┬───────┘                                                │
│         │                                                        │
│         ▼                                                        │
│  ┌──────────────┐                                                │
│  │  Persist to  │──── Save messages + tool calls to DB           │
│  │  Database    │                                                │
│  └──────────────┘                                                │
└─────────────────────────────────────────────────────────────────┘
```

**Reflection scoring dimensions:**

| Dimension | What it measures |
|-----------|-----------------|
| Completeness (1-10) | Does the response fully answer the user's question? |
| Accuracy (1-10) | Is the data consistent with what tools returned? |
| Helpfulness (1-10) | Can the recruiter take action based on this response? |

If the overall score falls below **7/10**, the agent receives the critique and regenerates its response using the same tool data.

---

## Data Flow

### Resume Upload Flow

```
User uploads PDF/DOCX
        │
        ▼
  [Resume Router]
  POST /api/v1/resume/upload
        │
        ▼
  [Parser Service]
  ├── PDF: PyMuPDF text extraction
  │   └── Fallback: OCR at 300 DPI (pytesseract)
  └── DOCX: python-docx paragraph extraction
        │
        ▼
  [LLM Parser]
  gpt-4o-mini extracts structured skills
  (cached in skills_cache, 1-hour TTL)
        │
        ▼
  [Resume Repo]
  INSERT into resumes table
  (filename, raw_text, skills JSON, email)
        │
        ▼
  [Proactive Service] ◄── Background thread (daemon)
  For each job in database:
    ├── Calculate match score (matcher_service)
    ├── If score >= 65%:
    │   └── INSERT into proactive_insights table
    └── Continue to next job
        │
        ▼
  Response: {id, filename, skills[], message}
```

### Agent Query Flow

```
User sends message: "Find Python developers with 3+ years"
        │
        ▼
  [Agent Router]
  POST /api/v1/query/stream
        │
        ▼
  [Guardrails] ──── Check 13 injection patterns
        │              Check length <= 5000 chars
        │
        ▼
  [Session Management]
  Get or create ChatSession (16-char hex ID)
  Load last 50 messages as context
        │
        ▼
  [Memory Recall]
  Fetch relevant AgentMemory records
  Inject into system prompt
        │
        ▼
  [Tool Loop - Iteration 1]
  LLM decides: call search_candidates(skills=["Python"], min_experience=3)
        │
        ▼
  [Agent Tools Executor]
  search_candidates → candidate_repo.search_candidates()
  Returns: {count: 5, candidates: [...]}
        │
        ▼
  [Tool Loop - Iteration 2]
  LLM has enough data → generates final markdown response
        │
        ▼
  [Reflection]
  Score: completeness=9, accuracy=8, helpfulness=8, overall=8
  Score >= 7 → no improvement needed
        │
        ▼
  [Sanitize + Persist]
  PII redaction → save to chat_messages → stream to client
```

### Streaming Response Flow

```
Client                          Server
  │                               │
  │  POST /query/stream           │
  │  {message, session_id}        │
  │──────────────────────────────►│
  │                               │
  │  event: session               │
  │  data: {session_id: "abc123"} │
  │◄──────────────────────────────│
  │                               │
  │  event: status                │
  │  data: {text: "Searching..."}│
  │◄──────────────────────────────│
  │                               │── Tool execution
  │  event: status                │
  │  data: {text: "Analyzing..."} │
  │◄──────────────────────────────│
  │                               │
  │  event: token                 │── Streamed word by word
  │  data: {text: "I found "}     │
  │◄──────────────────────────────│
  │  event: token                 │
  │  data: {text: "5 Python "}    │
  │◄──────────────────────────────│
  │  event: token                 │
  │  data: {text: "developers."}  │
  │◄──────────────────────────────│
  │                               │
  │  event: tools_used            │
  │  data: {tools: ["search..."]} │
  │◄──────────────────────────────│
  │                               │
  │  event: reflection            │
  │  data: {overall: 8, ...}      │
  │◄──────────────────────────────│
  │                               │
  │  event: done                  │
  │  data: {session_id: "abc123"} │
  │◄──────────────────────────────│
```

### Matching & Ranking Flow

```
Match Request: {resume_id: 1, job_id: 2}
        │
        ▼
  [Matcher Service]
        │
        ├──► Skill Matching (60% weight)
        │    resume.skills ∩ job.skills
        │    score = matched / total_job_skills * 100
        │
        ├──► Semantic Matching (40% weight)
        │    ┌─────────────────────┐
        │    │ Embedding Service   │
        │    │ all-MiniLM-L6-v2   │
        │    │                     │
        │    │ resume_text ──► 384d vector ─┐
        │    │ job_text ────► 384d vector ──┤
        │    │                              │
        │    │ cosine_similarity() * 100 ◄──┘
        │    └─────────────────────┘
        │
        ▼
  final_score = (skill_score * 0.60) + (semantic_score * 0.40)
        │
        ▼
  Summary classification:
  >= 80: "Excellent match"
  >= 65: "Strong match"
  >= 50: "Moderate match"
   < 50: "Low match"
        │
        ▼
  Response: {match_score, semantic_score, matched_skills[],
             missing_skills[], summary}
```

### Proactive Insight Flow

```
New resume uploaded OR new job created
        │
        ▼
  [Background Thread]
        │
        ▼
  For each counterpart (all jobs or all resumes):
        │
        ▼
  [Matcher Service]
  Calculate hybrid match score
        │
        ├── Score < 65% ──► Skip
        │
        └── Score >= 65% ──► [Memory Repo]
                              CREATE ProactiveInsight
                              {insight_type: "auto_match",
                               resume_id, job_id,
                               title, content, score}
                                    │
                                    ▼
                              Visible on Dashboard
                              GET /query/insights
```

---

## API Reference

### Resume Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/resume/upload` | Upload PDF/DOCX resume file |
| `POST` | `/api/v1/resume/manual` | Create resume manually |
| `GET` | `/api/v1/resume/` | List all resumes |
| `GET` | `/api/v1/resume/{id}` | Get resume by ID |
| `DELETE` | `/api/v1/resume/{id}` | Delete resume |

### Job Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/jobs/create` | Create job posting |
| `GET` | `/api/v1/jobs/` | List all jobs |
| `GET` | `/api/v1/jobs/{id}` | Get job by ID |
| `PUT` | `/api/v1/jobs/{id}` | Update job |
| `DELETE` | `/api/v1/jobs/{id}` | Delete job |

### Matcher Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/matcher/match` | Match one resume to one job |
| `POST` | `/api/v1/matcher/rank` | Rank multiple resumes for a job |

### Agent Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/query/` | Send message (synchronous) |
| `POST` | `/api/v1/query/stream` | Send message (SSE streaming) |
| `GET` | `/api/v1/query/sessions` | List chat sessions (max 50) |
| `GET` | `/api/v1/query/sessions/{id}` | Get session message history |
| `DELETE` | `/api/v1/query/sessions/{id}` | Delete session and messages |
| `GET` | `/api/v1/query/insights` | Get proactive insights |
| `POST` | `/api/v1/query/insights/{id}/read` | Mark insight as read |
| `GET` | `/api/v1/query/memories` | Get agent memories |
| `DELETE` | `/api/v1/query/memories/{id}` | Delete a memory |

---

## Database Schema

```
┌──────────────────┐     ┌──────────────────┐
│     resumes      │     │      jobs        │
├──────────────────┤     ├──────────────────┤
│ id          PK   │     │ id          PK   │
│ filename         │     │ title            │
│ raw_text         │     │ description      │
│ email (unique)   │     │ skills     JSON  │
│ skills     JSON  │     │ created_at       │
│ created_at       │     │ updated_at       │
│ updated_at       │     └────────┬─────────┘
└────────┬─────────┘              │
         │                        │
         │    ┌───────────────────┴──────────────────┐
         │    │        proactive_insights             │
         │    ├──────────────────────────────────────┤
         └────┤ id                PK                  │
              │ insight_type                          │
         ┌────┤ resume_id         FK → resumes.id     │
         │    │ job_id            FK → jobs.id        │
         │    │ title                                 │
         │    │ content                               │
         │    │ score             Float               │
         │    │ is_read           Bool (default false)│
         │    │ created_at                            │
         │    └──────────────────────────────────────┘
         │
┌────────┴─────────┐     ┌──────────────────┐
│  chat_sessions   │     │  agent_memories   │
├──────────────────┤     ├──────────────────┤
│ id          PK   │     │ id          PK   │
│ session_id  UQ   │     │ category         │
│ title            │     │ content          │
│ created_at       │     │ relevance_score  │
│ updated_at       │     │ created_at       │
└────────┬─────────┘     │ last_accessed    │
         │               └──────────────────┘
         │
┌────────┴─────────┐
│  chat_messages   │
├──────────────────┤
│ id          PK   │
│ session_id  FK   │
│ role             │
│ content          │
│ tool_calls  JSON │
│ tool_call_id     │
│ name             │
│ created_at       │
└──────────────────┘
```

---

## Agent Tool Reference

| # | Tool | Purpose | Key Parameters |
|---|------|---------|----------------|
| 1 | `search_candidates` | Filter resumes by skills, experience, location | `skills[]`, `min_experience`, `location`, `limit` |
| 2 | `list_all_jobs` | Retrieve all job postings | `limit` (default 20) |
| 3 | `get_job_details` | Get full job description by ID | `job_id` |
| 4 | `get_resume_details` | Get full resume with text (first 2000 chars) | `resume_id` |
| 5 | `match_resume_to_job` | Calculate match score between resume and job | `resume_id`, `job_id` |
| 6 | `rank_candidates_for_job` | Rank multiple resumes against a job | `job_id`, `resume_ids[]` |
| 7 | `get_dashboard_stats` | System-wide statistics | none |
| 8 | `save_preference` | Persist recruiter preference/fact/pattern | `category`, `content` |
| 9 | `recall_preferences` | Retrieve saved memories | `category` (optional) |
| 10 | `get_proactive_insights` | Auto-generated match recommendations | `limit` (default 10) |
| 11 | `create_goal_plan` | LLM-generated multi-step recruitment plan | `goal`, `context` |
| 12 | `request_confirmation` | Ask user before irreversible actions | `action`, `reason`, `impact` |
| 13 | `request_clarification` | Ask user to clarify ambiguous request | `question`, `options[]` |

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | (required) | OpenAI API key for gpt-4o-mini |
| `DATABASE_URL` | `sqlite:///./resume_matcher.db` | SQLAlchemy database URL |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformer model name |
| `DEBUG` | `True` | Enable debug logging |

### Internal Thresholds

| Parameter | Value | Location |
|-----------|-------|----------|
| Max tool iterations | 6 | `agent_service.py` |
| Reflection trigger | < 7/10 overall | `agent_service.py` |
| Strong match threshold | 65% | `proactive_service.py` |
| Match weights | 60% skill / 40% semantic | `matcher_service.py` |
| Rate limit (global) | 60 req/min | `rate_limiter.py` |
| Rate limit (agent) | 15 req/min | `rate_limiter.py` |
| Input max length | 5000 chars | `guardrails_service.py` |
| Output max length | 15000 chars | `guardrails_service.py` |
| Conversation compress | > 20 messages | `context_manager.py` |
| Embedding cache TTL | 2 hours | `cache_service.py` |
| Match cache TTL | 30 minutes | `cache_service.py` |
| Skills cache TTL | 1 hour | `cache_service.py` |

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key

### Backend Setup

```bash
cd app
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env file
echo "OPENAI_API_KEY=your-key-here" > .env

# Start the server
python start_server.py
# Server runs at http://127.0.0.1:8003
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
# Dev server runs at http://localhost:5173
```

### Production Build

```bash
cd frontend
npm run build
# Output in frontend/dist/
```
