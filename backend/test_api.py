"""
API endpoint tests for the HITL Lecture Assistant.
Tests the FastAPI endpoints with property-based testing.
"""

import pytest
from fastapi.testclient import TestClient
from hypothesis import given, strategies as st, settings
from unittest.mock import patch, MagicMock

from backend.main import app

client = TestClient(app)


# Feature: hitl-lecture-assistant, Property 5: Start endpoint signals HITL requirement


@settings(max_examples=50)
@given(query=st.text(min_size=5, max_size=200))
def test_start_endpoint_signals_hitl_requirement(query: str):
    """
    Feature: hitl-lecture-assistant, Property 5: Start endpoint signals HITL requirement
    
    For any research question submitted to /start, the response should include
    status "waiting_for_input" along with draft_plan and claims.
    
    Validates: Requirements 2.2
    
    Note: This test mocks the graph execution to avoid actual LLM calls.
    """
    with patch('backend.main.app_graph') as mock_graph:
        # Mock the graph execution
        mock_state = MagicMock()
        mock_state.values = {
            "draft_plan": "Mock draft plan",
            "extracted_claims": ["claim1", "claim2", "claim3"],
            "logs": ["[00:00:00] INPUT: Started"]
        }
        mock_graph.get_state.return_value = mock_state
        
        # Mock astream to return empty async generator
        async def mock_astream(*args, **kwargs):
            yield {}
        mock_graph.astream = mock_astream
        
        # Make request
        response = client.post("/start", json={"query": query})
        
        # Property: Should return 200 OK
        assert response.status_code == 200, "Start endpoint should return 200"
        
        data = response.json()
        
        # Property: Response should include required fields
        assert "thread_id" in data, "Response should include thread_id"
        assert "status" in data, "Response should include status"
        assert "draft_plan" in data, "Response should include draft_plan"
        assert "claims" in data, "Response should include claims"
        assert "logs" in data, "Response should include logs"
        
        # Property: Status should be waiting_for_input
        assert data["status"] == "waiting_for_input", \
            "Status should be waiting_for_input after reaching checkpoint"


# Feature: hitl-lecture-assistant, Property 6: Resume endpoint continues workflow


def test_resume_endpoint_continues_workflow():
    """
    Feature: hitl-lecture-assistant, Property 6: Resume endpoint continues workflow
    
    For any paused workflow, when /resume is called with feedback,
    the workflow should continue execution and eventually reach the finalize node.
    
    Validates: Requirements 2.7, 5.4
    """
    with patch('backend.main.app_graph') as mock_graph:
        # Mock thread storage
        from backend.main import threads
        test_thread_id = "test-thread-123"
        threads[test_thread_id] = {"status": "waiting_for_input", "query": "test"}
        
        # Mock astream to simulate finalize node execution
        async def mock_astream(*args, **kwargs):
            yield {"finalize": {"final_brief": {"title": "Test"}, "logs": ["[00:00:00] FINAL: Done"]}}
        mock_graph.astream = mock_astream
        mock_graph.update_state = MagicMock()
        
        # Make request
        response = client.post("/resume", json={
            "thread_id": test_thread_id,
            "action": "Approve",
            "feedback": "Looks good"
        })
        
        # Property: Should return 200 OK
        assert response.status_code == 200, "Resume endpoint should return 200"
        
        data = response.json()
        
        # Property: Response should include required fields
        assert "status" in data, "Response should include status"
        assert "final_brief" in data, "Response should include final_brief"
        assert "logs" in data, "Response should include logs"
        
        # Property: Status should be completed
        assert data["status"] == "completed", "Status should be completed after finalize"
        
        # Property: Should have called update_state with feedback
        mock_graph.update_state.assert_called_once()


# Feature: hitl-lecture-assistant, Property 19: Status endpoint returns current state


def test_status_endpoint_returns_current_state():
    """
    Feature: hitl-lecture-assistant, Property 19: Status endpoint returns current state
    
    For any thread_id, the /status endpoint should return the current workflow status
    and whether human input is required.
    
    Validates: Requirements 5.6
    """
    with patch('backend.main.app_graph') as mock_graph:
        # Mock thread storage
        from backend.main import threads
        test_thread_id = "test-thread-456"
        threads[test_thread_id] = {"status": "waiting_for_input", "query": "test"}
        
        # Mock get_state
        mock_state = MagicMock()
        mock_state.values = {
            "draft_plan": "Test plan",
            "logs": ["[00:00:00] INPUT: Started"],
            "final_brief": None
        }
        mock_state.next = ["refine"]
        mock_graph.get_state.return_value = mock_state
        
        # Make request
        response = client.get(f"/status/{test_thread_id}")
        
        # Property: Should return 200 OK
        assert response.status_code == 200, "Status endpoint should return 200"
        
        data = response.json()
        
        # Property: Response should include required fields
        assert "status" in data, "Response should include status"
        assert "current_node" in data, "Response should include current_node"
        assert "logs" in data, "Response should include logs"
        
        # Property: Should indicate waiting for input
        assert data["status"] == "waiting_for_input", \
            "Status should reflect waiting_for_input state"


def test_status_endpoint_invalid_thread():
    """Test that status endpoint returns 404 for invalid thread ID."""
    response = client.get("/status/invalid-thread-id")
    
    # Property: Should return 404 for non-existent thread
    assert response.status_code == 404, "Should return 404 for invalid thread ID"


def test_resume_endpoint_invalid_thread():
    """Test that resume endpoint returns 404 for invalid thread ID."""
    response = client.post("/resume", json={
        "thread_id": "invalid-thread-id",
        "action": "Approve",
        "feedback": "Test"
    })
    
    # Property: Should return 404 for non-existent thread
    assert response.status_code == 404, "Should return 404 for invalid thread ID"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
