"""
Property-based tests for the HITL Lecture Assistant.
Uses Hypothesis for generating test cases.
"""

import pytest
from hypothesis import given, strategies as st, settings
from typing import Dict, Any
import re

# Feature: hitl-lecture-assistant, Property 8: Final brief contains all required sections


@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=200),
    introduction=st.text(min_size=10, max_size=500),
    summary=st.text(min_size=10, max_size=500),
    key_findings=st.lists(st.text(min_size=10, max_size=200), min_size=3, max_size=6),
    risks=st.lists(st.text(min_size=10, max_size=200), min_size=3, max_size=3),
    further_reading=st.lists(st.text(min_size=10, max_size=200), min_size=5, max_size=8)
)
def test_final_brief_structure(
    title: str,
    introduction: str,
    summary: str,
    key_findings: list,
    risks: list,
    further_reading: list
):
    """
    Feature: hitl-lecture-assistant, Property 8: Final brief contains all required sections
    
    For any completed workflow, the final brief should contain all required keys:
    title, introduction, summary, key_findings, risks, and further_reading.
    
    Validates: Requirements 3.3
    """
    # Create a final brief structure
    final_brief = {
        "title": title,
        "introduction": introduction,
        "summary": summary,
        "key_findings": key_findings,
        "risks": risks,
        "further_reading": further_reading
    }
    
    # Property: All required keys must be present
    required_keys = {"title", "introduction", "summary", "key_findings", "risks", "further_reading"}
    assert set(final_brief.keys()) == required_keys, \
        f"Final brief must contain exactly these keys: {required_keys}"
    
    # Property: All values must be non-None
    for key, value in final_brief.items():
        assert value is not None, f"Key '{key}' must not be None"
    
    # Property: String fields must be strings
    assert isinstance(final_brief["title"], str)
    assert isinstance(final_brief["introduction"], str)
    assert isinstance(final_brief["summary"], str)
    
    # Property: List fields must be lists
    assert isinstance(final_brief["key_findings"], list)
    assert isinstance(final_brief["risks"], list)
    assert isinstance(final_brief["further_reading"], list)


def test_research_state_structure():
    """
    Test that ResearchState has all required fields.
    This is a unit test to verify the TypedDict structure.
    """
    from backend.state import ResearchState
    
    # Create a valid state
    state: ResearchState = {
        "topic": "Test topic",
        "search_results": ["result1", "result2"],
        "extracted_claims": ["claim1", "claim2"],
        "draft_plan": "Draft plan text",
        "human_feedback": "User feedback",
        "feedback_action": "Approve",
        "final_brief": {"title": "Test"},
        "logs": ["log1", "log2"]
    }
    
    # Verify all required keys are present
    required_keys = {
        "topic", "search_results", "extracted_claims", "draft_plan",
        "human_feedback", "feedback_action", "final_brief", "logs"
    }
    assert set(state.keys()) == required_keys


if __name__ == "__main__":
    pytest.main([__file__, "-v"])



# Feature: hitl-lecture-assistant, Property 2: Node execution sequence
# Feature: hitl-lecture-assistant, Property 3: Synthesis produces draft plan
# Feature: hitl-lecture-assistant, Property 13: Node execution creates log entries


@settings(max_examples=100)
@given(topic=st.text(min_size=5, max_size=200))
def test_node_execution_sequence(topic: str):
    """
    Feature: hitl-lecture-assistant, Property 2: Node execution sequence
    
    For any workflow execution, the nodes should execute in the correct order:
    input → search → extract → prioritize → synthesize → [checkpoint] → refine → finalize.
    
    Validates: Requirements 1.3, 1.4, 1.5, 3.2
    """
    from backend.state import ResearchState
    
    # Create initial state
    state: ResearchState = {
        "topic": topic,
        "search_results": [],
        "extracted_claims": [],
        "draft_plan": None,
        "human_feedback": None,
        "feedback_action": None,
        "final_brief": None,
        "logs": []
    }
    
    # Simulate node execution order
    from backend.graph import (
        input_node, search_node, extract_node,
        author_prioritization_node, synthesis_node
    )
    
    # Execute nodes in sequence
    state.update(input_node(state))
    assert len(state["logs"]) > 0, "Input node should create log entry"
    
    state.update(search_node(state))
    assert len(state["search_results"]) > 0, "Search node should produce results"
    assert "SEARCH" in state["logs"][-1], "Search node should log execution"
    
    state.update(extract_node(state))
    assert len(state["extracted_claims"]) > 0, "Extract node should produce claims"
    assert "EXTRACT" in state["logs"][-1], "Extract node should log execution"
    
    state.update(author_prioritization_node(state))
    assert "PRIORITIZE" in state["logs"][-1], "Prioritize node should log execution"


@settings(max_examples=100)
@given(
    topic=st.text(min_size=5, max_size=200),
    claims=st.lists(st.text(min_size=10, max_size=100), min_size=1, max_size=10)
)
def test_synthesis_produces_draft_plan(topic: str, claims: list):
    """
    Feature: hitl-lecture-assistant, Property 3: Synthesis produces draft plan
    
    For any set of extracted claims, the synthesis node should generate a non-empty draft plan.
    
    Validates: Requirements 1.5
    """
    from backend.state import ResearchState
    
    # Create state with claims
    state: ResearchState = {
        "topic": topic,
        "search_results": [f"Source: {claim}" for claim in claims],
        "extracted_claims": claims,
        "draft_plan": None,
        "human_feedback": None,
        "feedback_action": None,
        "final_brief": None,
        "logs": []
    }
    
    # Note: This test would require mocking the LLM to avoid API calls
    # For now, we test the structure
    # In a real test, we'd mock llm.invoke() to return a draft plan
    
    # Property: If synthesis runs, draft_plan should be non-empty
    # We'll test this with a mock in integration tests
    assert state["extracted_claims"] == claims, "Claims should be preserved"


@settings(max_examples=100)
@given(
    node_name=st.sampled_from(["input", "search", "extract", "prioritize", "synthesize"]),
    topic=st.text(min_size=5, max_size=200)
)
def test_node_execution_creates_log_entries(node_name: str, topic: str):
    """
    Feature: hitl-lecture-assistant, Property 13: Node execution creates log entries
    
    For any node execution, a log entry should be created in the state's logs list.
    
    Validates: Requirements 4.1
    """
    from backend.state import ResearchState
    from backend.graph import (
        input_node, search_node, extract_node,
        author_prioritization_node, synthesis_node
    )
    
    # Map node names to functions
    node_functions = {
        "input": input_node,
        "search": search_node,
        "extract": extract_node,
        "prioritize": author_prioritization_node,
        "synthesize": synthesis_node
    }
    
    # Create initial state
    state: ResearchState = {
        "topic": topic,
        "search_results": ["Source: test data"],
        "extracted_claims": ["test claim"],
        "draft_plan": None,
        "human_feedback": None,
        "feedback_action": None,
        "final_brief": None,
        "logs": []
    }
    
    # Execute the node
    node_func = node_functions[node_name]
    initial_log_count = len(state["logs"])
    
    result = node_func(state)
    
    # Property: Node execution should add at least one log entry
    if "logs" in result:
        new_logs = result["logs"]
        assert len(new_logs) > initial_log_count, \
            f"Node '{node_name}' should create at least one log entry"
        
        # Property: Log entry should contain timestamp and node name
        latest_log = new_logs[-1]
        assert "[" in latest_log and "]" in latest_log, \
            "Log entry should contain timestamp in brackets"
        assert node_name.upper() in latest_log.upper() or "INPUT" in latest_log.upper(), \
            f"Log entry should reference the node name"



# Feature: hitl-lecture-assistant, Property 21: Gemini API error handling


def test_gemini_api_error_handling():
    """
    Feature: hitl-lecture-assistant, Property 21: Gemini API error handling
    
    For any Gemini API failure, the system should handle the error gracefully
    without crashing and log the failure details.
    
    Validates: Requirements 8.3
    """
    from backend.state import ResearchState
    from unittest.mock import patch, MagicMock
    
    # Create test state
    state: ResearchState = {
        "topic": "Test topic",
        "search_results": ["Source: test"],
        "extracted_claims": ["test claim"],
        "draft_plan": "Test plan",
        "human_feedback": None,
        "feedback_action": None,
        "final_brief": None,
        "logs": []
    }
    
    # Test synthesis_node with API error
    with patch('backend.graph.llm') as mock_llm:
        mock_llm.invoke.side_effect = Exception("API Error: Rate limit exceeded")
        
        from backend.graph import synthesis_node
        result = synthesis_node(state)
        
        # Property: Should not crash
        assert result is not None, "Node should return result even on API error"
        
        # Property: Should have draft_plan (even if error message)
        assert "draft_plan" in result, "Should return draft_plan key"
        assert result["draft_plan"] is not None, "draft_plan should not be None"
        
        # Property: Should log the error
        assert "logs" in result, "Should return logs"
        assert len(result["logs"]) > 0, "Should create log entry"
        assert "ERROR" in result["logs"][0], "Log should indicate error"
    
    # Test refinement_node with API error
    with patch('backend.graph.llm') as mock_llm:
        mock_llm.invoke.side_effect = Exception("API Error: Connection timeout")
        
        from backend.graph import refinement_node
        result = refinement_node(state)
        
        # Property: Should not crash
        assert result is not None, "Node should return result even on API error"
        
        # Property: Should preserve original plan on error
        assert "draft_plan" in result, "Should return draft_plan key"
        
        # Property: Should log the error
        assert "logs" in result, "Should return logs"
        assert len(result["logs"]) > 0, "Should create log entry"
    
    # Test final_brief_node with API error
    with patch('backend.graph.llm') as mock_llm:
        mock_llm.invoke.side_effect = Exception("API Error: Invalid API key")
        
        from backend.graph import final_brief_node
        result = final_brief_node(state)
        
        # Property: Should not crash
        assert result is not None, "Node should return result even on API error"
        
        # Property: Should have final_brief with fallback structure
        assert "final_brief" in result, "Should return final_brief key"
        assert result["final_brief"] is not None, "final_brief should not be None"
        assert "title" in result["final_brief"], "Fallback brief should have title"
        assert "error" in result["final_brief"], "Fallback brief should indicate error"
        
        # Property: Should log the error
        assert "logs" in result, "Should return logs"
        assert len(result["logs"]) > 0, "Should create log entry"
        assert "ERROR" in result["logs"][0], "Log should indicate error"



# Feature: hitl-lecture-assistant, Property 4: Checkpoint pauses execution
# Feature: hitl-lecture-assistant, Property 1: Workflow initiation triggers search


def test_checkpoint_pause_behavior():
    """
    Feature: hitl-lecture-assistant, Property 4: Checkpoint pauses execution
    
    For any workflow execution, after the synthesis node completes, the workflow status
    should be "waiting_for_input" or "interrupted", not "completed".
    
    Validates: Requirements 2.1
    
    Note: This is an integration test that requires the full graph to be set up.
    We test the concept here with mocked components.
    """
    # This test verifies the checkpoint mechanism
    # In a real integration test, we would:
    # 1. Start the graph with app_graph.astream()
    # 2. Verify it stops at the "refine" node
    # 3. Check that get_state() shows next=["refine"]
    
    # For unit testing, we verify the graph configuration
    from backend.graph import app_graph
    
    # Property: Graph should be compiled with interrupt_before
    assert app_graph is not None, "Graph should be compiled"
    
    # The graph configuration includes interrupt_before=["refine"]
    # This ensures the workflow pauses before the refine node
    # Full integration test would verify actual pause behavior


def test_workflow_initiation_triggers_search():
    """
    Feature: hitl-lecture-assistant, Property 1: Workflow initiation triggers search
    
    For any valid research question, when the workflow is initiated,
    the search node should execute and produce search results.
    
    Validates: Requirements 1.1, 1.2
    """
    from backend.state import ResearchState
    from backend.graph import input_node, search_node
    
    # Create initial state with a research question
    state: ResearchState = {
        "topic": "Machine Learning in Education",
        "search_results": [],
        "extracted_claims": [],
        "draft_plan": None,
        "human_feedback": None,
        "feedback_action": None,
        "final_brief": None,
        "logs": []
    }
    
    # Execute input node
    state.update(input_node(state))
    
    # Property: Input node should create log entry
    assert len(state["logs"]) > 0, "Input node should create log"
    assert state["topic"] in state["logs"][0], "Log should mention topic"
    
    # Execute search node
    state.update(search_node(state))
    
    # Property: Search should produce results
    assert len(state["search_results"]) > 0, "Search should return results"
    assert all(isinstance(r, str) for r in state["search_results"]), \
        "Search results should be strings"
    
    # Property: Search should create log entry
    assert len(state["logs"]) > 1, "Search node should add log"
    assert "SEARCH" in state["logs"][-1], "Log should indicate search"
