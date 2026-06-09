from typing import TypedDict, List, Dict, Optional


class ResearchState(TypedDict):
    """
    The shared state object that flows through all graph nodes.
    This state is persisted at checkpoints and updated by each node.
    """
    topic: str                          # User's research question
    thread_id: Optional[str]            # Thread ID for logging
    search_results: List[str]           # Raw search results from web
    extracted_claims: List[str]         # Parsed claims from sources
    draft_plan: Optional[str]           # Preliminary research plan
    human_feedback: Optional[str]       # User's custom notes from HITL
    feedback_action: Optional[str]      # User's selected action (Approve, More Sources, etc.)
    final_brief: Optional[Dict]         # Completed research document
    logs: List[str]                     # Execution trace logs with timestamps
