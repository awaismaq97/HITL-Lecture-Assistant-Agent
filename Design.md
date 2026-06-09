# Design Document

## Overview

The HITL Lecture-Assistant Agent is a full-stack application that orchestrates an AI-powered research workflow with human oversight. The system architecture follows a client-server model where a React frontend communicates with a FastAPI backend that orchestrates a LangGraph stateful workflow. The core innovation is the checkpoint-based interruption mechanism that pauses the autonomous research process to collect human feedback, then resumes with refined parameters.

The application flow consists of three major phases:
1. **Autonomous Research Phase**: The system searches, extracts, and synthesizes information
2. **Human Review Phase**: The workflow pauses and presents a draft plan for user feedback
3. **Refinement and Finalization Phase**: The system incorporates feedback and generates the final brief

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Input Panel  │  │  Node Trace  │  │ HITL Modal   │      │
│  │              │  │  Console     │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                          │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │ HTTP/REST
┌──────────────────────────┼───────────────────────────────────┐
│                          ▼                                   │
│                  FastAPI Backend                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              API Endpoints Layer                      │   │
│  │  /start  │  /resume  │  /status                      │   │
│  └──────────────────────────────────────────────────────┘   │
│                          │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │           LangGraph Orchestration Engine             │   │
│  │                                                       │   │
│  │  Input → Search → Extract → Prioritize → Synthesize  │   │
│  │           ↓                                           │   │
│  │      [CHECKPOINT - HITL]                              │   │
│  │           ↓                                           │   │
│  │      Refine → Finalize                                │   │
│  └───────────────────────────────────────────────────────┘   │
│                          │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │         State Management (MemorySaver)               │   │
│  └───────────────────────────────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │  Gemini API     │
                  │  (LLM Service)  │
                  └─────────────────┘
```

### Technology Stack

**Backend:**
- **FastAPI**: Asynchronous web framework for REST API endpoints
- **LangGraph**: Stateful workflow orchestration with checkpoint support
- **LangChain**: LLM integration and prompt management
- **Gemini API**: Google's generative AI for language model operations
- **Pydantic**: Data validation and settings management
- **Uvicorn**: ASGI server for running FastAPI

**Frontend:**
- **React 18**: Component-based UI framework
- **Vite**: Fast build tool and development server
- **Axios**: HTTP client for API communication
- **React Hooks**: State management (useState, useEffect)
- **CSS Modules or Tailwind**: Styling for dark theme

### Communication Protocol

The frontend and backend communicate via RESTful HTTP endpoints:

1. **POST /start**: Initiates a new research workflow
   - Request: `{ "query": "research topic" }`
   - Response: `{ "thread_id": "uuid", "status": "waiting_for_input", "draft_plan": "...", "claims": [...], "logs": [...] }`

2. **POST /resume**: Resumes workflow with human feedback
   - Request: `{ "thread_id": "uuid", "action": "More Sources", "feedback": "custom notes" }`
   - Response: `{ "status": "completed", "final_brief": {...}, "logs": [...] }`

3. **GET /status/{thread_id}**: Queries current workflow state
   - Response: `{ "status": "running|waiting_for_input|completed", "current_node": "...", "logs": [...] }`

## Components and Interfaces

### Backend Components

#### 1. State Management (`state.py`)

```python
from typing import TypedDict, List, Dict, Optional

class ResearchState(TypedDict):
    """
    The shared state object that flows through all graph nodes.
    """
    topic: str                          # User's research question
    search_results: List[str]           # Raw search results
    extracted_claims: List[str]         # Parsed claims from sources
    draft_plan: Optional[str]           # Preliminary research plan
    human_feedback: Optional[str]       # User's custom notes
    feedback_action: Optional[str]      # User's selected action
    final_brief: Optional[Dict]         # Completed research document
    logs: List[str]                     # Execution trace logs
```

#### 2. LangGraph Workflow (`graph.py`)

**Node Definitions:**

- **input_node**: Initializes the workflow and logs the research topic
- **search_node**: Performs web searches using Tavily API or mock implementation
- **extract_node**: Parses search results to extract key claims
- **author_prioritization_node**: Filters and ranks claims by author authority
- **synthesis_node**: Uses LLM to draft preliminary research plan
- **refinement_node**: Incorporates human feedback to update the plan
- **final_brief_node**: Generates structured JSON output with citations

**Graph Structure:**

```python
workflow = StateGraph(ResearchState)

# Add nodes
workflow.add_node("input", input_node)
workflow.add_node("search", search_node)
workflow.add_node("extract", extract_node)
workflow.add_node("prioritize", author_prioritization_node)
workflow.add_node("synthesize", synthesis_node)
workflow.add_node("refine", refinement_node)
workflow.add_node("finalize", final_brief_node)

# Define edges
workflow.set_entry_point("input")
workflow.add_edge("input", "search")
workflow.add_edge("search", "extract")
workflow.add_edge("extract", "prioritize")
workflow.add_edge("prioritize", "synthesize")
workflow.add_edge("synthesize", "refine")
workflow.add_edge("refine", "finalize")
workflow.add_edge("finalize", END)

# Compile with checkpoint and interruption
app_graph = workflow.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["refine"]  # HITL checkpoint
)
```

#### 3. API Layer (`main.py`)

**Endpoints:**

- **POST /start**: Creates new thread, runs graph until checkpoint, returns draft plan
- **POST /resume**: Updates state with feedback, resumes graph, returns final brief
- **GET /status/{thread_id}**: Returns current state and execution status

**Thread Management:**
- Each workflow instance is identified by a unique `thread_id` (UUID)
- Thread IDs are stored in-memory (production would use Redis or database)
- The `configurable` parameter in LangGraph links state to specific threads

#### 4. Prompt Management (`prompts.py`)

All LLM prompts are stored as string templates with placeholders:

- **PLANNER_PROMPT**: Instructs LLM to create initial research plan
- **REFINER_PROMPT**: Instructs LLM to update plan based on feedback
- **BRIEF_GENERATOR_PROMPT**: Instructs LLM to generate final JSON brief

#### 5. Utilities (`utils.py`)

- **Logger**: Structured logging utility that records timestamp, node name, input state, prompt, output, and model settings
- **Search Integration**: Wrapper for Tavily API or fallback mock search
- **Seed Management**: Sets random seeds for reproducibility

### Frontend Components

#### 1. App Component (`App.jsx`)

Root component that manages application state and coordinates child components.

**State Variables:**
- `researchQuery`: User's input text
- `threadId`: Current workflow thread identifier
- `status`: Workflow status (idle, running, waiting_for_input, completed)
- `draftPlan`: Preliminary plan from synthesis node
- `claims`: Extracted claims for display in modal
- `finalBrief`: Completed research document
- `logs`: Node execution trace
- `showModal`: Boolean to control HITL modal visibility

**Methods:**
- `handleStartResearch()`: Calls /start endpoint
- `handleResumeResearch(action, feedback)`: Calls /resume endpoint
- `pollStatus()`: Periodically checks workflow status

#### 2. InputPanel Component

Displays text area for research question and "Run LangGraph + HITL" button.

#### 3. NodeTrace Component

Scrollable console-style panel that displays execution logs in real-time. Each log entry shows node name and timestamp.

#### 4. HITLModal Component

Dialog that appears when workflow reaches checkpoint. Contains:
- Draft plan display area
- List of 3-6 extracted claims
- Action buttons: Approve, More Sources, Emphasize Examples, Emphasize Ethics, Rework
- Text input for custom clarification notes
- Submit button

#### 5. BriefDisplay Component

Renders the final brief with formatted sections:
- Title (h1)
- Introduction (paragraph)
- Summary (paragraph)
- Key Findings (bulleted list with citations)
- Risks/Unknowns (bulleted list)
- Further Reading (numbered list with links)

## Data Models

### ResearchState (Backend)

```python
class ResearchState(TypedDict):
    topic: str
    search_results: List[str]
    extracted_claims: List[str]
    draft_plan: Optional[str]
    human_feedback: Optional[str]
    feedback_action: Optional[str]
    final_brief: Optional[Dict]
    logs: List[str]
```

### FinalBrief (Backend Output)

```python
{
    "title": str,
    "introduction": str,
    "summary": str,
    "key_findings": List[str],  # Each item includes citation like [5](url)
    "risks": List[str],          # Exactly 3 items
    "further_reading": List[str] # 5-8 items with sources
}
```

### API Request/Response Models

```python
# Request to start workflow
class ResearchRequest(BaseModel):
    query: str

# Request to resume workflow
class ResumeRequest(BaseModel):
    thread_id: str
    action: str  # "Approve", "More Sources", etc.
    feedback: str

# Response from /start
class StartResponse(BaseModel):
    thread_id: str
    status: str
    draft_plan: str
    claims: List[str]
    logs: List[str]

# Response from /resume
class ResumeResponse(BaseModel):
    status: str
    final_brief: Dict
    logs: List[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Workflow Execution Properties

**Property 1: Workflow initiation triggers search**
*For any* valid research question, when the workflow is initiated, the search node should execute and produce search results.
**Validates: Requirements 1.1, 1.2**

**Property 2: Node execution sequence**
*For any* workflow execution, the nodes should execute in the correct order: input → search → extract → prioritize → synthesize → [checkpoint] → refine → finalize.
**Validates: Requirements 1.3, 1.4, 1.5, 3.2**

**Property 3: Synthesis produces draft plan**
*For any* set of extracted claims, the synthesis node should generate a non-empty draft plan.
**Validates: Requirements 1.5**

### Checkpoint and HITL Properties

**Property 4: Checkpoint pauses execution**
*For any* workflow execution, after the synthesis node completes, the workflow status should be "waiting_for_input" or "interrupted", not "completed".
**Validates: Requirements 2.1**

**Property 5: Start endpoint signals HITL requirement**
*For any* research question submitted to /start, the response should include status "waiting_for_input" along with draft_plan and claims.
**Validates: Requirements 2.2**

**Property 6: Resume endpoint continues workflow**
*For any* paused workflow, when /resume is called with feedback, the workflow should continue execution and eventually reach the finalize node.
**Validates: Requirements 2.7, 5.4**

**Property 7: Refinement incorporates feedback**
*For any* draft plan and user feedback, the refinement node should produce an updated plan that differs from the original when non-approval feedback is provided.
**Validates: Requirements 3.1**

### Output Structure Properties

**Property 8: Final brief contains all required sections**
*For any* completed workflow, the final brief should contain all required keys: title, introduction, summary, key_findings, risks, and further_reading.
**Validates: Requirements 3.3**

**Property 9: Key findings count and citation format**
*For any* final brief, the key_findings list should contain 3 to 6 items, and each item should include a citation pattern matching [number](url) or [Source: Author].
**Validates: Requirements 3.4**

**Property 10: Risks count constraint**
*For any* final brief, the risks list should contain exactly 3 items.
**Validates: Requirements 3.5**

**Property 11: Further reading count constraint**
*For any* final brief, the further_reading list should contain between 5 and 8 items.
**Validates: Requirements 3.6**

**Property 12: Resume returns final brief**
*For any* workflow resumed with feedback, the /resume endpoint response should include the final_brief object.
**Validates: Requirements 3.7**

### Logging Properties

**Property 13: Node execution creates log entries**
*For any* node execution, a log entry should be created in the state's logs list.
**Validates: Requirements 4.1**

**Property 14: Log entries contain required information**
*For any* log entry, it should contain both a node name and a timestamp.
**Validates: Requirements 4.3**

**Property 15: Comprehensive node logging**
*For any* node execution, the detailed log should include timestamp, input state, prompt used (if applicable), LLM output (if applicable), and model settings.
**Validates: Requirements 6.1**

**Property 16: Human feedback logging**
*For any* user feedback submission, the system should create a log entry recording the action and notes.
**Validates: Requirements 6.2**

**Property 17: Deterministic execution with seeds**
*For any* workflow execution with a fixed random seed, running the same workflow twice should produce identical results (given deterministic LLM settings).
**Validates: Requirements 6.3**

**Property 18: Log persistence**
*For any* workflow execution, logs should be written to persistent storage and remain accessible after the workflow completes.
**Validates: Requirements 6.5**

### API and Integration Properties

**Property 19: Status endpoint returns current state**
*For any* thread_id, the /status endpoint should return the current workflow status and whether human input is required.
**Validates: Requirements 5.6**

**Property 20: Gemini API usage**
*For any* LLM inference operation, the system should make calls to the Gemini API with proper authentication.
**Validates: Requirements 8.1, 8.2**

**Property 21: Gemini API error handling**
*For any* Gemini API failure, the system should handle the error gracefully without crashing and log the failure details.
**Validates: Requirements 8.3**

### UI Rendering Properties

**Property 22: Modal displays on HITL checkpoint**
*For any* workflow that reaches the HITL checkpoint, the frontend should render the HITL modal when status is "waiting_for_input".
**Validates: Requirements 2.3**

**Property 23: Frontend displays final brief**
*For any* completed workflow, when the final brief is available, the frontend should render it in the display area.
**Validates: Requirements 7.5**

**Property 24: Frontend sends feedback to backend**
*For any* user action and feedback text in the modal, clicking submit should trigger a POST request to /resume with the correct payload structure.
**Validates: Requirements 2.6**

**Property 25: Node trace displays logs**
*For any* logs received from the backend, the frontend should render them in the Node Trace panel.
**Validates: Requirements 4.2**



## Error Handling

### Backend Error Handling

**LLM API Failures:**
- Implement retry logic with exponential backoff for transient failures
- Log all API errors with full context (request, response, timestamp)
- Return graceful error messages to frontend rather than exposing internal errors
- Fallback to cached or default responses when appropriate

**State Management Errors:**
- Validate state structure at each node transition
- Handle missing or corrupted checkpoint data gracefully
- Implement state recovery mechanisms for interrupted workflows
- Log all state-related errors with full state snapshot

**Search API Failures:**
- Implement fallback to mock search if Tavily API is unavailable
- Cache search results to reduce API dependency
- Validate search result structure before processing
- Log search failures and continue with available data

**JSON Parsing Errors:**
- Implement robust JSON extraction from LLM responses (handle markdown code blocks)
- Retry with clarified prompts if JSON is malformed
- Provide default structure if parsing fails after retries
- Log all parsing failures with raw LLM output

### Frontend Error Handling

**API Communication Errors:**
- Display user-friendly error messages for network failures
- Implement retry mechanisms for failed requests
- Show loading states during API calls
- Handle timeout scenarios gracefully

**State Management Errors:**
- Validate API responses before updating component state
- Handle missing or unexpected data structures
- Provide default values for optional fields
- Clear error states when user retries

**UI Rendering Errors:**
- Implement error boundaries to catch React rendering errors
- Display fallback UI when components fail
- Log client-side errors for debugging
- Provide user actions to recover from errors

## Testing Strategy

### Unit Testing

**Backend Unit Tests:**
- Test each node function in isolation with mock state
- Verify state transformations for each node
- Test API endpoint handlers with mock graph
- Validate prompt template formatting
- Test utility functions (logging, search wrappers)

**Frontend Unit Tests:**
- Test component rendering with various props
- Test event handlers and state updates
- Test API client functions with mocked fetch
- Validate data transformation utilities

**Testing Framework:**
- Backend: pytest with pytest-asyncio for async tests
- Frontend: Vitest with React Testing Library
- Mocking: unittest.mock for Python, vi.mock for JavaScript

### Property-Based Testing

**Property-Based Testing Library:**
- Backend: Hypothesis (Python property-based testing library)
- Frontend: fast-check (JavaScript property-based testing library)

**Configuration:**
- Each property-based test should run a minimum of 100 iterations
- Use deterministic seeds for reproducible test runs
- Generate diverse input data covering edge cases

**Property Test Tagging:**
- Each property-based test MUST include a comment tag in this format:
  ```python
  # Feature: hitl-lecture-assistant, Property 1: Workflow initiation triggers search
  ```
- This tag explicitly links the test to the correctness property in this design document

**Backend Property Tests:**

1. **Workflow Execution Properties (Properties 1-3):**
   - Generate random research questions and verify search execution
   - Generate random state configurations and verify node sequence
   - Generate random claims and verify draft plan generation

2. **Checkpoint Properties (Properties 4-7):**
   - Generate random workflows and verify checkpoint pause behavior
   - Generate random feedback and verify refinement behavior

3. **Output Structure Properties (Properties 8-12):**
   - Generate random workflow executions and verify final brief structure
   - Verify citation format patterns in key findings
   - Verify count constraints for all list fields

4. **Logging Properties (Properties 13-18):**
   - Generate random node executions and verify log creation
   - Verify log entry structure and content
   - Test deterministic execution with fixed seeds

5. **API Properties (Properties 19-21):**
   - Generate random thread IDs and verify status responses
   - Mock Gemini API and verify error handling

**Frontend Property Tests:**

1. **UI Rendering Properties (Properties 22-25):**
   - Generate random workflow states and verify modal display logic
   - Generate random final briefs and verify rendering
   - Generate random user actions and verify API call payloads
   - Generate random log arrays and verify trace panel rendering

**Integration Testing:**

While not the primary focus, integration tests should verify:
- End-to-end workflow from /start to /resume to completion
- Frontend-backend communication for all endpoints
- State persistence across checkpoint and resume
- Log aggregation from all nodes

**Test Execution Strategy:**
1. Implement core functionality first
2. Write property-based tests alongside implementation
3. Run tests after each node implementation
4. Fix any property violations before proceeding
5. Run full test suite before considering feature complete

## Implementation Notes

### Gemini API Integration

**Configuration:**
```python
from langchain_google_genai import ChatGoogleGenerativeAI

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash-exp",  # Using Gemini 2.0 Flash
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,  # Deterministic for testing
    convert_system_message_to_human=True
)
```

**Environment Variables:**
- `GOOGLE_API_KEY`: Required for Gemini API authentication
- Store in `.env` file and load with python-dotenv
- Never commit API keys to version control

### LangGraph Checkpoint Mechanism

**How Interrupts Work:**
1. `interrupt_before=["refine"]` tells LangGraph to pause before executing the refine node
2. When paused, `app_graph.get_state(config)` returns current state with `next` field indicating pending node
3. `app_graph.update_state(config, updates)` modifies state while paused
4. `app_graph.astream(None, config)` resumes from checkpoint with updated state

**Thread Management:**
- Each workflow needs a unique `thread_id` in the config
- MemorySaver stores state in memory (use SQLite or Postgres for production)
- State persists across API calls as long as thread_id is consistent

### Frontend State Management

**Polling Strategy:**
- Poll /status endpoint every 2-3 seconds while workflow is running
- Stop polling when status is "waiting_for_input" or "completed"
- Resume polling after user submits feedback

**Alternative: WebSocket Streaming:**
- For real-time updates, consider WebSocket connection
- Backend can push log events as they occur
- Eliminates polling overhead and provides instant feedback

### Logging Implementation

**Structured Logging Format:**
```python
{
    "timestamp": "2024-01-15T10:30:45Z",
    "node": "search",
    "input_state": {"topic": "..."},
    "prompt": "...",
    "llm_output": "...",
    "model_settings": {"temperature": 0, "model": "gemini-pro"},
    "human_decision": null
}
```

**Log Storage:**
- Write to JSON Lines file (one JSON object per line)
- Organize by thread_id: `logs/{thread_id}.jsonl`
- Implement log rotation for production

### Prompt Engineering Best Practices

**Prompt Structure:**
- Clear role definition ("You are an expert research planner")
- Explicit output format requirements
- Examples when format is complex (especially for JSON)
- Constraints and guidelines

**Prompt Iteration:**
- Start with simple prompts and refine based on output quality
- Add few-shot examples if LLM struggles with format
- Use structured output parsing (LangChain's output parsers)

### Development Workflow

**Backend Development:**
1. Set up virtual environment: `python -m venv venv`
2. Install dependencies: `pip install -r requirements.txt`
3. Set environment variables in `.env`
4. Run server: `uvicorn backend.main:app --reload`
5. Test endpoints with curl or Postman

**Frontend Development:**
1. Install dependencies: `npm install`
2. Configure API base URL (environment variable or config)
3. Run dev server: `npm run dev`
4. Test in browser with React DevTools

**Testing Workflow:**
1. Write property-based test for new feature
2. Implement feature until test passes
3. Run full test suite to ensure no regressions
4. Manual testing in UI for user experience validation

## Security Considerations

**API Key Management:**
- Never expose API keys in frontend code
- Use environment variables for all secrets
- Implement API key rotation policy
- Monitor API usage for anomalies

**Input Validation:**
- Sanitize user input before processing
- Limit research question length to prevent abuse
- Validate feedback action against allowed values
- Implement rate limiting on API endpoints

**State Security:**
- Validate thread_id format to prevent injection
- Implement access control if multiple users
- Clear sensitive data from logs
- Encrypt checkpoint data if storing sensitive information

## Performance Considerations

**Backend Optimization:**
- Cache search results to reduce API calls
- Implement connection pooling for database
- Use async/await for concurrent operations
- Monitor LLM API latency and implement timeouts

**Frontend Optimization:**
- Lazy load components not needed initially
- Debounce user input to reduce API calls
- Implement virtual scrolling for long log lists
- Optimize re-renders with React.memo

**Scalability:**
- Use Redis for checkpoint storage in production
- Implement job queue for long-running workflows
- Consider horizontal scaling with load balancer
- Monitor memory usage and implement cleanup

## Deployment Considerations

**Backend Deployment:**
- Use production ASGI server (Gunicorn with Uvicorn workers)
- Configure CORS for frontend domain
- Set up health check endpoint
- Implement graceful shutdown for in-flight requests

**Frontend Deployment:**
- Build optimized production bundle: `npm run build`
- Serve static files with CDN
- Configure environment-specific API URLs
- Implement error tracking (Sentry, etc.)

**Infrastructure:**
- Use Docker containers for consistent environments
- Implement CI/CD pipeline for automated testing and deployment
- Set up monitoring and alerting
- Configure backup strategy for checkpoint data
