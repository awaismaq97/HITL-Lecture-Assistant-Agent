# HITL Lecture-Assistant Agent

A full-stack, AI-powered research assistant that helps educators prepare lecture materials through an orchestrated workflow with a **Human-in-the-Loop (HITL)** checkpoint. The system autonomously searches, extracts, and synthesizes information, then pauses to collect human feedback before generating a polished, citation-backed research brief.

---

## Table of Contents

- [Project Description](#project-description)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Workflow](#workflow)
- [Project Structure](#project-structure)
- [Data Models](#data-models)
- [API Reference](#api-reference)
- [Frontend Components](#frontend-components)
- [Correctness Properties & Testing](#correctness-properties--testing)
- [Logging System](#logging-system)
- [Setup & Installation](#setup--installation)
- [Running the Application](#running-the-application)
- [Running Tests](#running-tests)
- [Configuration](#configuration)
- [Design Decisions](#design-decisions)
- [Error Handling](#error-handling)
- [Security Considerations](#security-considerations)

---

## Project Description

The HITL Lecture-Assistant Agent is an educational tool that combines the power of **LangGraph** stateful workflows with **Google Gemini** LLM capabilities and human oversight. A lecturer enters a research topic, and the system runs an autonomous multi-step pipeline — searching the web, extracting key claims, prioritizing authoritative sources, and drafting a research plan. At a defined checkpoint, execution **pauses** and the human is presented with the draft for review. After providing feedback (or approving), the workflow resumes to refine and finalize a structured research brief complete with citations and further reading.

This architecture ensures AI productivity while keeping a human in the decision-making loop, making it suitable for educational and professional research contexts.

---

## Key Features

- **Stateful LangGraph workflow** with 7 sequential nodes and a mid-pipeline HITL checkpoint
- **Google Gemini 2.5 Flash** integration for plan synthesis, refinement, and brief generation
- **Tavily web search** integration with automatic fallback to mock search
- **Checkpoint-based interruption** — workflow pauses before the `refine` node, awaiting human review
- **Iterative feedback loop** — non-approval actions (More Sources, Rework, etc.) re-run relevant nodes and present an updated draft for another review round
- **Structured final brief** with validated JSON output: title, introduction, summary, key findings with citations, risks, and further reading
- **Dark-themed React UI** with live node trace console, HITL modal, and formatted brief display
- **Comprehensive structured logging** per workflow thread saved to `.jsonl` files
- **Property-based testing** with Hypothesis (backend) and fast-check (frontend)
- **Output validation** that enforces count constraints and citation formatting on the final brief

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React + Vite)                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ InputPanel   │  │  NodeTrace   │  │  HITLModal   │      │
│  │              │  │  Console     │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                   ┌──────────────┐                          │
│                   │ BriefDisplay │                          │
│                   └──────────────┘                          │
│                          │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │ HTTP/REST (Axios)
┌──────────────────────────┼───────────────────────────────────┐
│                          ▼                                   │
│                  FastAPI Backend                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              API Endpoints Layer                      │   │
│  │   POST /start  │  POST /resume  │  GET /status       │   │
│  └──────────────────────────────────────────────────────┘   │
│                          │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │           LangGraph Orchestration Engine             │   │
│  │                                                       │   │
│  │  input → search → extract → prioritize → synthesize  │   │
│  │                         ↓                            │   │
│  │                [HITL CHECKPOINT]                      │   │
│  │                         ↓                            │   │
│  │                  refine → finalize                    │   │
│  └───────────────────────────────────────────────────────┘   │
│                          │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │         State Management (MemorySaver)               │   │
│  └───────────────────────────────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │
              ┌────────────┴──────────────┐
              ▼                           ▼
     ┌─────────────────┐        ┌──────────────────┐
     │  Gemini API     │        │  Tavily Search   │
     │  (LLM Service)  │        │  (Web Search)    │
     └─────────────────┘        └──────────────────┘
```

---

## Technology Stack

### Backend
| Technology | Version | Purpose |
|---|---|---|
| Python | 3.9+ | Runtime |
| FastAPI | 0.109.0 | REST API framework |
| Uvicorn | 0.27.0 | ASGI server |
| LangGraph | 0.0.26 | Stateful workflow orchestration |
| LangChain | 0.1.4 | LLM integration layer |
| langchain-google-genai | 0.0.6 | Gemini API integration |
| Pydantic | 2.5.3 | Data validation and models |
| python-dotenv | 1.0.0 | Environment variable management |
| tavily-python | 0.3.0 | Web search integration |
| pytest | 7.4.4 | Test framework |
| Hypothesis | 6.98.3 | Property-based testing |
| pytest-asyncio | 0.23.3 | Async test support |

### Frontend
| Technology | Version | Purpose |
|---|---|---|
| React | 18.2.0 | UI framework |
| Vite | 5.0.11 | Build tool and dev server |
| Axios | 1.6.5 | HTTP client |
| Vitest | 1.2.0 | Frontend test runner |
| React Testing Library | 14.1.2 | Component testing |
| fast-check | 3.15.0 | Property-based testing |

---

## Workflow

The application runs a 7-node LangGraph pipeline with a mandatory human review checkpoint between synthesis and refinement:

```
User Input
    │
    ▼
┌─────────┐
│  input  │  Initializes workflow, logs the research topic
└────┬────┘
     │
     ▼
┌─────────┐
│ search  │  Web search via Tavily API (or mock fallback), returns ~10 results
└────┬────┘
     │
     ▼
┌─────────┐
│ extract │  Parses search results, extracts key claims
└────┬────┘
     │
     ▼
┌────────────┐
│ prioritize │  Filters claims from authoritative sources (researchers, institutions)
└─────┬──────┘
      │
      ▼
┌───────────┐
│ synthesize│  Gemini LLM drafts an initial lecture research plan
└─────┬─────┘
      │
      ▼
╔═══════════════════════════╗
║   ⏸ HITL CHECKPOINT       ║  ← Workflow PAUSES here
║   Human reviews:           ║
║   - Draft plan             ║
║   - Extracted claims       ║
║   - Selects an action      ║
╚═══════════╤═══════════════╝
            │
     ┌──────┴───────┐
     │              │
  Approve      Other Actions
     │         (More Sources /
     │          Emphasize Examples /
     │          Emphasize Ethics /
     │          Rework)
     │              │
     │              └──→ Re-run relevant nodes
     │                   → Back to HITL Checkpoint
     ▼
┌────────┐
│ refine │  Gemini LLM refines plan incorporating human feedback
└────┬───┘
     │
     ▼
┌──────────┐
│ finalize │  Gemini LLM generates structured JSON brief with citations
└──────────┘
     │
     ▼
  Final Brief displayed in UI
```

### Feedback Actions

| Action | Behavior |
|---|---|
| **Approve** | Proceeds directly to refinement and finalization |
| **More Sources** | Re-runs search, extract, prioritize, and synthesis; returns for another review |
| **Emphasize Examples** | Re-runs synthesis with instruction to add concrete examples; returns for review |
| **Emphasize Ethics** | Re-runs synthesis with ethical considerations focus; returns for review |
| **Rework** | Re-runs synthesis with significant restructuring; returns for review |

---

## Project Structure

```
Awais_Assignment#4/
├── .env.example                   # Environment variable template
├── Design.md                      # Full system design document
├── README.md                      # This file
│
├── backend/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application and endpoints
│   ├── graph.py                   # LangGraph nodes and workflow definition
│   ├── state.py                   # ResearchState TypedDict definition
│   ├── prompts.py                 # LLM prompt templates (Planner, Refiner, Brief Generator)
│   ├── utils.py                   # Web search, logging utilities, JSON extraction
│   ├── validation.py              # Output validation and brief compliance enforcement
│   ├── test_properties.py         # Property-based tests (Hypothesis)
│   ├── test_api.py                # FastAPI endpoint tests
│   ├── test_validation.py         # Validation function tests
│   └── requirements.txt           # Python dependencies
│
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── vitest.config.js
│   └── src/
│       ├── main.jsx               # React entry point
│       ├── App.jsx                # Root component, global state management
│       ├── App.css
│       ├── index.css
│       ├── api.js                 # Axios API client
│       ├── components/
│       │   ├── InputPanel.jsx     # Research query input + start button
│       │   ├── InputPanel.css
│       │   ├── NodeTrace.jsx      # Live execution log console
│       │   ├── NodeTrace.css
│       │   ├── HITLModal.jsx      # Human review modal with action buttons
│       │   ├── HITLModal.css
│       │   ├── BriefDisplay.jsx   # Final brief renderer with citation links
│       │   ├── BriefDisplay.css
│       │   ├── BriefDisplay.test.jsx
│       │   ├── HITLModal.test.jsx
│       │   └── NodeTrace.test.jsx
│       └── test/
│           └── setup.js           # Vitest setup file
│
└── logs/
    └── {thread_id}.jsonl          # Per-workflow structured execution logs
```

---

## Data Models

### ResearchState (Backend — flows through all graph nodes)

```python
class ResearchState(TypedDict):
    topic: str                    # User's research question
    thread_id: Optional[str]      # UUID for per-thread log files
    search_results: List[str]     # Raw search results with URLs
    extracted_claims: List[str]   # Parsed claims from search results
    draft_plan: Optional[str]     # LLM-generated preliminary research plan
    human_feedback: Optional[str] # User's custom notes from HITL modal
    feedback_action: Optional[str]# User's selected action (Approve, Rework, etc.)
    final_brief: Optional[Dict]   # Completed structured research document
    logs: List[str]               # Execution trace log entries with timestamps
```

### FinalBrief (structured JSON output)

```json
{
  "title": "Engaging lecture title",
  "introduction": "2-3 paragraphs introducing the topic",
  "summary": "Concise summary of main points",
  "key_findings": [
    "Finding 1 with citation [1](https://source-url.com)",
    "Finding 2 with citation [2](https://source-url.com)",
    "Finding 3 with citation [3](https://source-url.com)"
  ],
  "risks": [
    "Risk factor 1",
    "Risk factor 2",
    "Risk factor 3"
  ],
  "further_reading": [
    "Resource 1 - Description [1](https://url.com)",
    "Resource 2 - Description [2](https://url.com)",
    "Resource 3 - Description [3](https://url.com)",
    "Resource 4 - Description [4](https://url.com)",
    "Resource 5 - Description [5](https://url.com)"
  ]
}
```

**Constraints enforced by `validation.py`:**
- `key_findings`: 3–6 items, each must contain a citation `[n](url)` or `[Source: X]`
- `risks`: exactly 3 items
- `further_reading`: 5–8 items

---

## API Reference

### `POST /start`
Initiates a new research workflow and runs it until the HITL checkpoint.

**Request:**
```json
{ "query": "I am planning a lecture on Model Context Protocol" }
```

**Response:**
```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "waiting_for_input",
  "draft_plan": "## Lecture Research Plan\n\n...",
  "claims": ["claim1", "claim2", "..."],
  "logs": ["[10:30:01] INPUT: Started research on '...'", "..."]
}
```

---

### `POST /resume`
Resumes a paused workflow with human feedback.

**Request:**
```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "action": "Approve",
  "feedback": "Optional custom notes"
}
```

**Response (Approve — workflow completes):**
```json
{
  "status": "completed",
  "final_brief": { "title": "...", "introduction": "...", ... },
  "logs": ["...", "..."]
}
```

**Response (Other actions — another review cycle):**
```json
{
  "status": "waiting_for_input",
  "final_brief": null,
  "draft_plan": "Updated plan...",
  "claims": ["..."],
  "logs": ["..."]
}
```

**Valid `action` values:** `Approve`, `More Sources`, `Emphasize Examples`, `Emphasize Ethics`, `Rework`

---

### `GET /status/{thread_id}`
Query the current status of a workflow.

**Response:**
```json
{
  "status": "running | waiting_for_input | completed",
  "current_node": null,
  "logs": [],
  "draft_plan": null,
  "final_brief": null
}
```

---

### `GET /`
Health check endpoint.

**Response:** `{ "message": "HITL Lecture Assistant API is running" }`

---

## Frontend Components

### `App.jsx`
Root component managing all global state: `researchQuery`, `threadId`, `status`, `draftPlan`, `claims`, `finalBrief`, `logs`, `showModal`, `error`, `isLoading`. Coordinates all child components and API calls.

### `InputPanel.jsx`
- Textarea for the research question
- "🚀 Run LangGraph + HITL" start button with loading spinner
- Supports `Ctrl+Enter` keyboard shortcut
- Disables input during active workflows

### `NodeTrace.jsx`
- Scrollable console-style panel showing live execution logs
- Auto-scrolls to the latest entry
- Color-coded status badge: Idle / Running / Waiting for Review / Completed

### `HITLModal.jsx`
- Full-screen overlay dialog triggered at the HITL checkpoint
- Displays the draft research plan
- Shows all extracted claims in a scrollable list
- Five action buttons: Approve, More Sources, Emphasize Examples, Emphasize Ethics, Rework
- Optional free-text feedback textarea
- "Submit & Continue" and "Cancel" buttons

### `BriefDisplay.jsx`
- Renders the final brief with full formatting
- Sections: Title, Introduction, Summary, Key Findings, Risks & Unknowns, Further Reading
- `formatCitations()` converts `[n](url)` patterns to clickable anchor tags
- Handles `[Source: Author]` citation format with styled spans
- Displays error notice if brief generation had issues

---

## Correctness Properties & Testing

The system is validated through 25 formal correctness properties, each linked to specific requirements. Tests are implemented using **Hypothesis** (Python) for property-based testing and **fast-check** (JavaScript) for frontend tests.

### Property Summary

| # | Property | Category |
|---|---|---|
| 1 | Workflow initiation triggers search | Workflow Execution |
| 2 | Node execution follows correct sequence | Workflow Execution |
| 3 | Synthesis produces a non-empty draft plan | Workflow Execution |
| 4 | Checkpoint pauses execution before `refine` | HITL |
| 5 | `/start` response includes `waiting_for_input` status | HITL |
| 6 | `/resume` continues and reaches finalize | HITL |
| 7 | Refinement incorporates non-approval feedback | HITL |
| 8 | Final brief contains all required sections | Output Structure |
| 9 | `key_findings` has 3–6 items with citation format | Output Structure |
| 10 | `risks` has exactly 3 items | Output Structure |
| 11 | `further_reading` has 5–8 items | Output Structure |
| 12 | `/resume` response includes `final_brief` | Output Structure |
| 13 | Node execution creates log entries | Logging |
| 14 | Log entries contain node name and timestamp | Logging |
| 15 | Comprehensive node logging (prompt, output, settings) | Logging |
| 16 | Human feedback is logged | Logging |
| 17 | Deterministic execution with fixed seeds | Logging |
| 18 | Logs persist to file after workflow completes | Logging |
| 19 | `/status` returns current state | API |
| 20 | Gemini API is used for LLM inference | API |
| 21 | Gemini API errors are handled gracefully | API |
| 22 | Modal renders when status is `waiting_for_input` | UI |
| 23 | Final brief is rendered when workflow completes | UI |
| 24 | Submit sends correct payload to `/resume` | UI |
| 25 | Node trace renders all logs | UI |

Each test in `test_properties.py` and `test_api.py` includes a comment tag linking it back to the property it validates:
```python
# Feature: hitl-lecture-assistant, Property 8: Final brief contains all required sections
```

---

## Logging System

Every workflow execution produces a structured log file at `logs/{thread_id}.jsonl`. Each line is a JSON object representing one node's execution.

### Log Entry Format

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "node": "synthesis",
  "input_state": {
    "topic": "Model Context Protocol",
    "has_search_results": true,
    "has_claims": true,
    "has_draft_plan": false
  },
  "prompt": "You are an expert research planner...",
  "llm_output": "## Lecture Research Plan\n\n...",
  "model_settings": {
    "model": "gemini-2.0-flash-exp",
    "temperature": 0
  },
  "human_decision": null
}
```

For the `refinement` node, `human_decision` is populated:
```json
{
  "human_decision": {
    "action": "Emphasize Ethics",
    "feedback": "Please include more on data privacy"
  }
}
```

### Viewing Logs

```bash
# View all log entries for a thread
type logs\{thread_id}.jsonl

# Pretty print with Python
type logs\{thread_id}.jsonl | python -m json.tool
```

---

## Setup & Installation

### Prerequisites
- Python 3.9+
- Node.js 16+
- Google Gemini API key ([Get one here](https://aistudio.google.com/))
- Tavily API key — optional, enables real web search ([Get one here](https://tavily.com))

### 1. Clone the repository

```bash
git clone <repository-url>
cd Awais_Assignment#4
```

### 2. Create the environment file

```bash
copy .env.example .env
```

Edit `.env` and add your keys:
```
GOOGLE_API_KEY=your_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

> If `TAVILY_API_KEY` is not provided, the system automatically falls back to mock search results.

### 3. Backend setup

```bash
# Create a virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 4. Frontend setup

```bash
cd frontend
npm install
```

---

## Running the Application

### Start the Backend

```bash
uvicorn backend.main:app --reload
```

The API will be available at `http://localhost:8000`  
Interactive API docs: `http://localhost:8000/docs`

### Start the Frontend

```bash
cd frontend
npm run dev
```

The UI will be available at `http://localhost:5173`

---

## Running Tests

### Backend Tests

```bash
# Run all backend tests
pytest backend/ -v

# Run only property-based tests
pytest backend/test_properties.py -v

# Run only API endpoint tests
pytest backend/test_api.py -v

# Run only validation tests
pytest backend/test_validation.py -v
```

### Frontend Tests

```bash
cd frontend
npm test
```

---

## Configuration

| Variable | Required | Description |
|---|---|---|
| `GOOGLE_API_KEY` | ✅ Yes | Google Gemini API key for LLM operations |
| `TAVILY_API_KEY` | ❌ No | Tavily search API key. Falls back to mock search if absent |
| `PORT` | ❌ No | Backend server port (default: `8000`) |
| `VITE_API_BASE_URL` | ❌ No | Frontend API base URL (default: `http://localhost:8000`) |

The LLM is configured with `temperature=0` and a fixed random seed (`42`) for deterministic, reproducible output.

---

## Design Decisions

**Why LangGraph?**  
LangGraph's checkpoint mechanism provides native support for pausing and resuming stateful workflows. The `interrupt_before=["refine"]` configuration elegantly implements the HITL pattern without requiring custom state machine logic.

**Why MemorySaver?**  
For a development/assignment context, in-memory checkpoint storage is sufficient. In production, this would be replaced with a persistent store (Redis, SQLite, or PostgreSQL).

**Why iterative feedback instead of single-pass?**  
Non-approval actions loop back through relevant nodes and re-present the draft for review. This supports multiple refinement rounds before committing to finalization, mirroring real academic peer-review cycles.

**Why `temperature=0`?**  
Deterministic LLM output is essential for property-based testing and reproducibility. With a fixed seed and zero temperature, the same inputs should consistently produce the same outputs.

**Why JSON Lines (`.jsonl`) for logs?**  
JSONL format allows append-only writes per node execution, making it efficient for streaming logs and easy to parse line-by-line for analysis without loading the entire file.

---

## Error Handling

| Failure Type | Behavior |
|---|---|
| Gemini API error in `synthesis_node` | Returns error message as draft plan, logs `ERROR` entry |
| Gemini API error in `refinement_node` | Preserves original plan, logs `ERROR` entry |
| Gemini API error in `final_brief_node` | Returns fallback brief structure with error key |
| JSON parse failure in `final_brief_node` | Returns fallback brief, logs parse error |
| Tavily search failure | Falls back to `mock_search()` automatically |
| Thread not found on `/resume` or `/status` | Returns HTTP 404 |
| Missing state for thread on `/resume` | Returns HTTP 400 |
| General server error | Returns HTTP 500 with error details |

---

## Security Considerations

- API keys are loaded from environment variables and never exposed in source code or frontend bundles
- CORS is configured to allow only `localhost:5173` and `localhost:3000`
- Thread IDs use UUID v4 to prevent enumeration
- All user input is passed as prompt context to the LLM — consider input length limits and sanitization for production deployments
- Logs may contain research content — ensure the `logs/` directory is appropriately access-controlled in production

---

## License

MIT
