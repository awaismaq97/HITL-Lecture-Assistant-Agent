import os
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


# Set deterministic seed for reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)


def set_seed(seed: int = RANDOM_SEED):
    """Set random seed for reproducibility."""
    random.seed(seed)


def log_node_execution(
    node_name: str,
    input_state: Dict[str, Any],
    prompt: Optional[str] = None,
    llm_output: Optional[str] = None,
    model_settings: Optional[Dict[str, Any]] = None,
    human_decision: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create a structured log entry for node execution.
    
    Args:
        node_name: Name of the node being executed
        input_state: The state passed to the node
        prompt: The prompt sent to LLM (if applicable)
        llm_output: The response from LLM (if applicable)
        model_settings: LLM configuration (temperature, model name, etc.)
        human_decision: User feedback and action (if applicable)
    
    Returns:
        Dictionary containing structured log information
    """
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "node": node_name,
        "input_state": {
            "topic": input_state.get("topic", ""),
            "has_search_results": bool(input_state.get("search_results")),
            "has_claims": bool(input_state.get("extracted_claims")),
            "has_draft_plan": bool(input_state.get("draft_plan")),
        },
        "prompt": prompt,
        "llm_output": llm_output,
        "model_settings": model_settings,
        "human_decision": human_decision
    }
    return log_entry


def save_log_to_file(thread_id: str, log_entry: Dict[str, Any]):
    """
    Save a log entry to a JSON Lines file organized by thread_id.
    
    Args:
        thread_id: Unique identifier for the workflow
        log_entry: Structured log dictionary
    """
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"{thread_id}.jsonl"
    
    with open(log_file, "a") as f:
        f.write(json.dumps(log_entry) + "\n")


def web_search(query: str) -> list[str]:
    """
    Perform web search using Tavily API or fallback to mock.
    
    Args:
        query: The search query
    
    Returns:
        List of search results with URLs
    """
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    
    print(f"[SEARCH] Tavily API key present: {tavily_api_key is not None and len(tavily_api_key) > 0}")
    
    if tavily_api_key and len(tavily_api_key.strip()) > 0:
        try:
            print(f"[SEARCH] Attempting Tavily search for: {query}")
            from tavily import TavilyClient
            
            # Initialize Tavily client
            client = TavilyClient(api_key=tavily_api_key)
            
            # Perform search with more results
            response = client.search(query, max_results=10)
            print(f"[SEARCH] Tavily response received: {len(response.get('results', []))} results")
            
            # Format results with URLs
            results = []
            for item in response.get('results', []):
                title = item.get('title', 'No title')
                url = item.get('url', '')
                content = item.get('content', '')[:200]  # Limit content length
                results.append(f"{title} - {content} [URL: {url}]")
            
            print(f"[SEARCH] Returning {len(results)} Tavily results")
            return results if results else mock_search(query)
            
        except ImportError as e:
            print(f"[SEARCH] Tavily not installed: {e}. Install with: pip install tavily-python")
            return mock_search(query)
        except Exception as e:
            print(f"[SEARCH] Tavily search failed: {e}, falling back to mock")
            import traceback
            traceback.print_exc()
            return mock_search(query)
    else:
        print("[SEARCH] No TAVILY_API_KEY found in environment, using mock search")
        return mock_search(query)


def mock_search(query: str) -> list[str]:
    """
    Mock search function that returns deterministic results.
    Fallback when Tavily is not available.
    
    Args:
        query: The search query
    
    Returns:
        List of mock search results
    """
    # Deterministic mock results based on query
    return [
        f"Source A: {query} involves complex state management and workflow orchestration. [URL: https://example.com/source-a]",
        f"Source B: Key authors in {query} include researchers from leading AI institutions. [URL: https://example.com/source-b]",
        f"Source C: Risks of {query} include prompt injection and data privacy concerns. [URL: https://example.com/source-c]",
        f"Source D: Best practices for {query} emphasize modular design and testing. [URL: https://example.com/source-d]",
        f"Source E: Recent developments in {query} show promising applications in education. [URL: https://example.com/source-e]"
    ]


def extract_json_from_llm_response(response: str) -> Dict[str, Any]:
    """
    Extract JSON from LLM response, handling markdown code blocks.
    
    Args:
        response: Raw LLM response text
    
    Returns:
        Parsed JSON dictionary
    
    Raises:
        json.JSONDecodeError: If JSON cannot be parsed
    """
    # Remove markdown code blocks
    cleaned = response.replace("```json", "").replace("```", "").strip()
    
    # Try to parse JSON
    return json.loads(cleaned)
