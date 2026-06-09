from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid

from backend.graph import app_graph

app = FastAPI(title="HITL Lecture Assistant API")

# Configure CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite and React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup check for API keys
@app.on_event("startup")
async def startup_event():
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    gemini_key = os.getenv("GOOGLE_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")
    
    print("\n" + "="*60)
    print("🚀 HITL Lecture Assistant API Starting...")
    print("="*60)
    print(f"✓ Gemini API Key: {'Present' if gemini_key else '❌ MISSING'}")
    print(f"✓ Tavily API Key: {'Present' if tavily_key else '❌ Not configured (will use mock search)'}")
    
    # Try to import tavily
    try:
        import tavily
        print(f"✓ Tavily library: Installed (version {tavily.__version__ if hasattr(tavily, '__version__') else 'unknown'})")
    except ImportError:
        print(f"❌ Tavily library: NOT INSTALLED - Run: pip install tavily-python")
    
    print("="*60 + "\n")

# In-memory storage for thread IDs (in production, use Redis or database)
threads = {}


# Request/Response Models
class ResearchRequest(BaseModel):
    query: str


class ResumeRequest(BaseModel):
    thread_id: str
    action: str
    feedback: str


class StartResponse(BaseModel):
    thread_id: str
    status: str
    draft_plan: Optional[str]
    claims: list
    logs: list


class ResumeResponse(BaseModel):
    status: str
    final_brief: Optional[dict]
    draft_plan: Optional[str] = None
    claims: Optional[list] = None
    logs: list


class StatusResponse(BaseModel):
    status: str
    current_node: Optional[str]
    logs: list
    draft_plan: Optional[str] = None
    final_brief: Optional[dict] = None


# API Endpoints

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "HITL Lecture Assistant API is running"}


@app.post("/start", response_model=StartResponse)
async def start_research(req: ResearchRequest):
    """
    Initiate a new research workflow.
    
    This endpoint:
    1. Creates a new thread ID
    2. Runs the graph until the HITL checkpoint (before refine node)
    3. Returns the draft plan and extracted claims for user review
    """
    try:
        # Generate unique thread ID
        thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        
        # Store thread
        threads[thread_id] = {"status": "running", "query": req.query}
        
        # Initialize state
        inputs = {
            "topic": req.query,
            "thread_id": thread_id,  # Add thread_id for logging
            "logs": [],
            "search_results": [],
            "extracted_claims": [],
            "draft_plan": None,
            "human_feedback": None,
            "feedback_action": None,
            "final_brief": None
        }
        
        # Run graph until checkpoint
        last_state = None
        try:
            async for event in app_graph.astream(inputs, config=config):
                # Capture the last state from events
                for node_name, node_output in event.items():
                    if last_state is None:
                        last_state = inputs.copy()
                    last_state.update(node_output)
        except Exception as graph_error:
            print(f"Graph execution error: {graph_error}")
            import traceback
            traceback.print_exc()
            raise
        
        # Use the last captured state
        if last_state is None:
            last_state = inputs
        
        # Update thread status and store state
        threads[thread_id]["status"] = "waiting_for_input"
        threads[thread_id]["last_state"] = last_state  # Store state for resume
        
        return StartResponse(
            thread_id=thread_id,
            status="waiting_for_input",
            draft_plan=last_state.get("draft_plan"),
            claims=last_state.get("extracted_claims", []),  # Return all claims
            logs=last_state.get("logs", [])
        )
        
    except Exception as e:
        import traceback
        error_detail = f"Error starting research: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=f"Error starting research: {str(e)}")


@app.post("/resume", response_model=ResumeResponse)
async def resume_research(req: ResumeRequest):
    """
    Resume a paused workflow with human feedback.
    
    This endpoint:
    1. Updates the state with user feedback
    2. Resumes the graph from the checkpoint
    3. Runs refine and finalize nodes
    4. Returns the final brief
    """
    try:
        config = {"configurable": {"thread_id": req.thread_id}}
        
        # Verify thread exists
        if req.thread_id not in threads:
            raise HTTPException(status_code=404, detail="Thread ID not found")
        
        # Update thread status
        threads[req.thread_id]["status"] = "running"
        
        # Get the stored state and add feedback
        if "last_state" not in threads[req.thread_id]:
            raise HTTPException(status_code=400, detail="No state found for this thread")
        
        # Get the last state and add feedback
        last_state = threads[req.thread_id]["last_state"].copy()
        last_state["human_feedback"] = req.feedback
        last_state["feedback_action"] = req.action
        
        print(f"Resuming with action: {req.action}")
        print(f"Has draft_plan: {last_state.get('draft_plan') is not None}")
        
        all_logs = list(last_state.get("logs", []))
        
        # Check if action is "Approve" - only then proceed to final brief
        if req.action != "Approve":
            # For all non-Approve actions, iterate and ask for approval again
            from backend.graph import search_node, extract_node, author_prioritization_node, synthesis_node
            
            # For "More Sources", fetch additional sources
            if req.action == "More Sources":
                search_result = search_node(last_state)
                last_state.update(search_result)
                if "logs" in search_result:
                    all_logs.extend(search_result["logs"])
                
                extract_result = extract_node(last_state)
                last_state.update(extract_result)
                if "logs" in extract_result:
                    all_logs.extend(extract_result["logs"])
                
                prioritize_result = author_prioritization_node(last_state)
                last_state.update(prioritize_result)
                if "logs" in prioritize_result:
                    all_logs.extend(prioritize_result["logs"])
            
            # Re-synthesize with feedback (for all actions)
            synthesis_result = synthesis_node(last_state)
            last_state.update(synthesis_result)
            if "logs" in synthesis_result:
                all_logs.extend(synthesis_result["logs"])
            
            # Store updated state for next iteration
            threads[req.thread_id]["last_state"] = last_state
            threads[req.thread_id]["status"] = "waiting_for_input"
            
            # Return for another review
            return ResumeResponse(
                status="waiting_for_input",
                final_brief=None,
                draft_plan=last_state.get("draft_plan"),
                claims=last_state.get("extracted_claims", []),
                logs=all_logs
            )
        
        # ONLY for "Approve" action, proceed to finalize
        from backend.graph import refinement_node, final_brief_node
        
        final_output = None
        
        # Run refinement node
        refine_result = refinement_node(last_state)
        last_state.update(refine_result)
        if "logs" in refine_result:
            all_logs.extend(refine_result["logs"])
        print(f"After refine: {list(refine_result.keys())}")
        
        # Run finalize node
        finalize_result = final_brief_node(last_state)
        last_state.update(finalize_result)
        if "logs" in finalize_result:
            all_logs.extend(finalize_result["logs"])
        final_output = finalize_result.get("final_brief")
        print(f"After finalize: final_brief present = {final_output is not None}")
        
        print(f"Returning final_brief: {final_output is not None}")  # Debug
        if final_output:
            print(f"Brief keys: {list(final_output.keys())}")  # Debug
        
        # Update thread status
        threads[req.thread_id]["status"] = "completed"
        
        return ResumeResponse(
            status="completed",
            final_brief=final_output,
            logs=all_logs
        )
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"Error resuming research: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=f"Error resuming research: {str(e)}")


@app.get("/status/{thread_id}", response_model=StatusResponse)
async def get_status(thread_id: str):
    """
    Query the current status of a workflow.
    
    Returns:
    - status: running, waiting_for_input, or completed
    - current_node: the node currently being executed or next to execute
    - logs: execution trace
    - draft_plan: if available
    - final_brief: if completed
    """
    try:
        # Verify thread exists
        if thread_id not in threads:
            raise HTTPException(status_code=404, detail="Thread ID not found")
        
        # Get status from threads storage
        thread_data = threads[thread_id]
        status = thread_data["status"]
        
        return StatusResponse(
            status=status,
            current_node=None,  # Not tracking current node in this implementation
            logs=[],
            draft_plan=None,
            final_brief=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"Error getting status: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=f"Error getting status: {str(e)}")