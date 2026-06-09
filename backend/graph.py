import os
import json
from datetime import datetime
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv

from .state import ResearchState
from .prompts import PLANNER_PROMPT, REFINER_PROMPT, BRIEF_GENERATOR_PROMPT
from .utils import web_search, extract_json_from_llm_response, set_seed

# Load environment variables
load_dotenv()

# Set deterministic seed
set_seed(42)

# Setup Gemini LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",  # Using Gemini 2.0 Flash Experimental
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,  # Deterministic for testing
    convert_system_message_to_human=True
)

# Memory for checkpoint persistence
memory = MemorySaver()

# --- Node Implementations ---

def input_node(state: ResearchState):
    """Initialize the workflow and log the research topic."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    log_entry = f"[{timestamp}] INPUT: Started research on '{state['topic']}'"
    
    # Detailed logging
    detailed_log = log_node_execution(
        node_name="input",
        input_state=state,
        prompt=None,
        llm_output=None,
        model_settings=None,
        human_decision=None
    )
    
    # Save to file if thread_id is available
    thread_id = state.get("thread_id", "unknown")
    if thread_id != "unknown":
        save_log_to_file(thread_id, detailed_log)
    
    return {
        "logs": state.get("logs", []) + [log_entry]
    }


def search_node(state: ResearchState):
    """Perform web searches to gather initial context."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Use web search (Tavily if available, otherwise mock)
    results = web_search(state['topic'])
    
    log_entry = f"[{timestamp}] SEARCH: Found {len(results)} sources"
    
    # Detailed logging
    detailed_log = log_node_execution(
        node_name="search",
        input_state=state,
        prompt=f"Search query: {state['topic']}",
        llm_output=f"Found {len(results)} results",
        model_settings={"search_engine": "Tavily" if os.getenv("TAVILY_API_KEY") else "Mock"},
        human_decision=None
    )
    
    thread_id = state.get("thread_id", "unknown")
    if thread_id != "unknown":
        save_log_to_file(thread_id, detailed_log)
    
    return {
        "search_results": results,
        "logs": state.get("logs", []) + [log_entry]
    }


def extract_node(state: ResearchState):
    """Parse search results to extract key claims."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Extract claims from search results
    claims = []
    for result in state['search_results']:
        # Split on colon and take the content after it
        if ":" in result:
            claim = result.split(":", 1)[1].strip()
            claims.append(claim)
        else:
            claims.append(result)
    
    log_entry = f"[{timestamp}] EXTRACT: Parsed {len(claims)} claims"
    
    # Detailed logging
    detailed_log = log_node_execution(
        node_name="extract",
        input_state=state,
        prompt=f"Extracting claims from {len(state['search_results'])} search results",
        llm_output=f"Extracted {len(claims)} claims",
        model_settings=None,
        human_decision=None
    )
    
    thread_id = state.get("thread_id", "unknown")
    if thread_id != "unknown":
        save_log_to_file(thread_id, detailed_log)
    
    return {
        "extracted_claims": claims,
        "logs": state.get("logs", []) + [log_entry]
    }


def author_prioritization_node(state: ResearchState):
    """Filter and rank claims by author authority."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Prioritize claims from key authors/institutions
    # Look for keywords like "researchers", "institutions", "leading"
    prioritized = []
    for claim in state['extracted_claims']:
        if any(keyword in claim.lower() for keyword in ["researchers", "institutions", "leading", "experts"]):
            prioritized.append(claim)
    
    # If no prioritized claims, use all claims
    if not prioritized:
        prioritized = state['extracted_claims']
    
    log_entry = f"[{timestamp}] PRIORITIZE: Focused on {len(prioritized)} key claims"
    
    # Detailed logging
    detailed_log = log_node_execution(
        node_name="prioritize",
        input_state=state,
        prompt=f"Prioritizing {len(state['extracted_claims'])} claims by author authority",
        llm_output=f"Prioritized to {len(prioritized)} key claims",
        model_settings={"filter_keywords": ["researchers", "institutions", "leading", "experts"]},
        human_decision=None
    )
    
    thread_id = state.get("thread_id", "unknown")
    if thread_id != "unknown":
        save_log_to_file(thread_id, detailed_log)
    
    # Update extracted_claims with prioritized ones
    return {
        "extracted_claims": prioritized,
        "logs": state.get("logs", []) + [log_entry]
    }


def synthesis_node(state: ResearchState):
    """Use LLM to draft preliminary research plan."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Prepare context from search results
    context = "\n".join(state['search_results'])
    
    # Format prompt
    prompt = PLANNER_PROMPT.format(topic=state['topic'], context=context)
    
    # Call LLM with error handling
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        draft_plan = response.content
        log_entry = f"[{timestamp}] SYNTHESIS: Drafted initial plan"
        
        # Detailed logging
        detailed_log = log_node_execution(
            node_name="synthesis",
            input_state=state,
            prompt=prompt,
            llm_output=draft_plan,
            model_settings={"model": "gemini-2.0-flash-exp", "temperature": 0},
            human_decision=None
        )
        
        thread_id = state.get("thread_id", "unknown")
        if thread_id != "unknown":
            save_log_to_file(thread_id, detailed_log)
            
    except Exception as e:
        # Handle API failures gracefully
        draft_plan = f"Error generating plan: {str(e)}\n\nFallback plan for {state['topic']}"
        log_entry = f"[{timestamp}] SYNTHESIS: ERROR - {str(e)}"
    
    return {
        "draft_plan": draft_plan,
        "logs": state.get("logs", []) + [log_entry]
    }


def refinement_node(state: ResearchState):
    """Incorporate human feedback to update the plan."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Get feedback from state
    feedback = state.get('human_feedback', 'None provided')
    action = state.get('feedback_action', 'Approve')
    
    # Format prompt
    prompt = REFINER_PROMPT.format(
        plan=state['draft_plan'],
        feedback=feedback,
        action=action
    )
    
    # Call LLM with error handling
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        refined_plan = response.content
        log_entry = f"[{timestamp}] REFINE: Updated plan based on '{action}' action"
        
        # Detailed logging with human decision
        detailed_log = log_node_execution(
            node_name="refinement",
            input_state=state,
            prompt=prompt,
            llm_output=refined_plan,
            model_settings={"model": "gemini-2.0-flash-exp", "temperature": 0},
            human_decision={"action": action, "feedback": feedback}
        )
        
        thread_id = state.get("thread_id", "unknown")
        if thread_id != "unknown":
            save_log_to_file(thread_id, detailed_log)
            
    except Exception as e:
        # Handle API failures gracefully
        refined_plan = state['draft_plan']  # Keep original plan
        log_entry = f"[{timestamp}] REFINE: ERROR - {str(e)}, keeping original plan"
    
    return {
        "draft_plan": refined_plan,
        "logs": state.get("logs", []) + [log_entry]
    }


def final_brief_node(state: ResearchState):
    """Generate structured JSON output with citations."""
    from .utils import log_node_execution, save_log_to_file
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    # Import validation functions
    try:
        from .validation import ensure_brief_compliance, validate_final_brief
    except ImportError:
        from backend.validation import ensure_brief_compliance, validate_final_brief
    
    # Format prompt
    prompt = BRIEF_GENERATOR_PROMPT.format(
        topic=state['topic'],
        plan=state['draft_plan'],
        claims="\n".join(state['extracted_claims'])
    )
    
    # Call LLM with error handling
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        llm_output = response.content
        
        # Parse JSON from response
        try:
            brief_json = extract_json_from_llm_response(llm_output)
            
            # Ensure compliance with requirements
            brief_json = ensure_brief_compliance(brief_json)
            
            # Validate the brief
            is_valid, errors = validate_final_brief(brief_json)
            if not is_valid:
                log_entry = f"[{timestamp}] FINAL: Generated brief with validation warnings: {'; '.join(errors)}"
            else:
                log_entry = f"[{timestamp}] FINAL: Generated valid research brief"
            
            # Detailed logging for successful generation
            detailed_log = log_node_execution(
                node_name="finalize",
                input_state=state,
                prompt=prompt,
                llm_output=llm_output[:500] + "..." if len(llm_output) > 500 else llm_output,  # Truncate long output
                model_settings={"model": "gemini-2.0-flash-exp", "temperature": 0},
                human_decision=None
            )
            
            thread_id = state.get("thread_id", "unknown")
            if thread_id != "unknown":
                save_log_to_file(thread_id, detailed_log)
                
        except json.JSONDecodeError as e:
            # Fallback structure if parsing fails
            brief_json = {
                "title": state['topic'],
                "introduction": "Error parsing LLM response",
                "summary": state['draft_plan'][:200] if state['draft_plan'] else "No summary available",
                "key_findings": [f"Claim: {c}" for c in state['extracted_claims'][:5]],
                "risks": ["Parsing error occurred", "Data may be incomplete", "Please retry"],
                "further_reading": ["N/A"] * 5,
                "error": "Failed to parse JSON",
                "parse_error": str(e)
            }
            brief_json = ensure_brief_compliance(brief_json)
            log_entry = f"[{timestamp}] FINAL: ERROR parsing JSON - {str(e)}"
            
            # Detailed logging for parsing error
            detailed_log = log_node_execution(
                node_name="finalize",
                input_state=state,
                prompt=prompt,
                llm_output=f"JSON Parse Error: {str(e)}",
                model_settings={"model": "gemini-2.0-flash-exp", "temperature": 0},
                human_decision=None
            )
            
            thread_id = state.get("thread_id", "unknown")
            if thread_id != "unknown":
                save_log_to_file(thread_id, detailed_log)
            
    except Exception as e:
        # Handle API failures gracefully
        brief_json = {
            "title": state['topic'],
            "introduction": f"Error generating brief: {str(e)}",
            "summary": state['draft_plan'][:200] if state['draft_plan'] else "No plan available",
            "key_findings": [f"Claim: {c}" for c in state['extracted_claims'][:5]],
            "risks": ["API error occurred", "Brief generation failed", "Please retry"],
            "further_reading": ["N/A"] * 5,
            "error": str(e)
        }
        brief_json = ensure_brief_compliance(brief_json)
        log_entry = f"[{timestamp}] FINAL: ERROR - {str(e)}"
        
        # Detailed logging for API error
        detailed_log = log_node_execution(
            node_name="finalize",
            input_state=state,
            prompt=prompt,
            llm_output=f"API Error: {str(e)}",
            model_settings={"model": "gemini-2.0-flash-exp", "temperature": 0},
            human_decision=None
        )
        
        thread_id = state.get("thread_id", "unknown")
        if thread_id != "unknown":
            save_log_to_file(thread_id, detailed_log)
    
    return {
        "final_brief": brief_json,
        "logs": state.get("logs", []) + [log_entry]
    }

# --- Graph Definition ---

# Create the workflow graph
workflow = StateGraph(ResearchState)

# Add all nodes
workflow.add_node("input", input_node)
workflow.add_node("search", search_node)
workflow.add_node("extract", extract_node)
workflow.add_node("prioritize", author_prioritization_node)
workflow.add_node("synthesize", synthesis_node)
workflow.add_node("refine", refinement_node)
workflow.add_node("finalize", final_brief_node)

# Define the workflow edges
workflow.set_entry_point("input")
workflow.add_edge("input", "search")
workflow.add_edge("search", "extract")
workflow.add_edge("extract", "prioritize")
workflow.add_edge("prioritize", "synthesize")
workflow.add_edge("synthesize", "refine")
workflow.add_edge("refine", "finalize")
workflow.add_edge("finalize", END)

# Compile with checkpoint and HITL interruption
# The interrupt_before=["refine"] creates the HITL checkpoint
# The workflow will pause before executing the refine node
app_graph = workflow.compile(
    checkpointer=memory,
    interrupt_before=["refine"]  # HITL checkpoint: pause for human review
)