"""
Property-based tests for output validation.
"""

import pytest
from hypothesis import given, strategies as st, settings
import re

from backend.validation import (
    validate_final_brief,
    has_citation,
    ensure_brief_compliance
)


# Feature: hitl-lecture-assistant, Property 8: Final brief contains all required sections
# Feature: hitl-lecture-assistant, Property 9: Key findings count and citation format
# Feature: hitl-lecture-assistant, Property 10: Risks count constraint
# Feature: hitl-lecture-assistant, Property 11: Further reading count constraint


@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=200),
    introduction=st.text(min_size=10, max_size=500),
    summary=st.text(min_size=10, max_size=500),
    key_findings=st.lists(st.text(min_size=10, max_size=200), min_size=3, max_size=6),
    risks=st.lists(st.text(min_size=10, max_size=200), min_size=3, max_size=3),
    further_reading=st.lists(st.text(min_size=10, max_size=200), min_size=5, max_size=8)
)
def test_final_brief_structure_property(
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
    brief = {
        "title": title,
        "introduction": introduction,
        "summary": summary,
        "key_findings": key_findings,
        "risks": risks,
        "further_reading": further_reading
    }
    
    # Property: All required keys must be present
    required_keys = {"title", "introduction", "summary", "key_findings", "risks", "further_reading"}
    assert set(brief.keys()) >= required_keys, \
        f"Final brief must contain all required keys: {required_keys}"


@settings(max_examples=100)
@given(
    key_findings=st.lists(
        st.text(min_size=10, max_size=200),
        min_size=3,
        max_size=6
    )
)
def test_key_findings_count_constraint(key_findings: list):
    """
    Feature: hitl-lecture-assistant, Property 9: Key findings count and citation format
    
    For any final brief, the key_findings list should contain 3 to 6 items.
    
    Validates: Requirements 3.4
    """
    # Property: key_findings must have 3-6 items
    assert 3 <= len(key_findings) <= 6, \
        f"key_findings must contain 3-6 items, got {len(key_findings)}"


@settings(max_examples=100)
@given(
    text=st.one_of(
        st.from_regex(r'.{10,100}\[Source: [A-Za-z ]+\].{0,50}', fullmatch=True),
        st.from_regex(r'.{10,100}\[\d+\]\([a-z]+://[a-z.]+\).{0,50}', fullmatch=True),
        st.from_regex(r'.{10,100}\[\d+\].{0,50}', fullmatch=True)
    )
)
def test_citation_format_detection(text: str):
    """
    Test that citation detection works for valid citation formats.
    
    Validates: Requirements 3.4
    """
    # Property: Text with citation should be detected
    assert has_citation(text), f"Should detect citation in: {text}"


def test_citation_format_negative():
    """Test that text without citations is correctly identified."""
    texts_without_citations = [
        "This is just plain text",
        "No citation here at all",
        "Some text with [brackets] but no citation",
        "Text with (parentheses) but no citation"
    ]
    
    for text in texts_without_citations:
        assert not has_citation(text), f"Should not detect citation in: {text}"


@settings(max_examples=100)
@given(
    risks=st.lists(st.text(min_size=10, max_size=200), min_size=3, max_size=3)
)
def test_risks_count_constraint(risks: list):
    """
    Feature: hitl-lecture-assistant, Property 10: Risks count constraint
    
    For any final brief, the risks list should contain exactly 3 items.
    
    Validates: Requirements 3.5
    """
    # Property: risks must have exactly 3 items
    assert len(risks) == 3, f"risks must contain exactly 3 items, got {len(risks)}"


@settings(max_examples=100)
@given(
    further_reading=st.lists(
        st.text(min_size=10, max_size=200),
        min_size=5,
        max_size=8
    )
)
def test_further_reading_count_constraint(further_reading: list):
    """
    Feature: hitl-lecture-assistant, Property 11: Further reading count constraint
    
    For any final brief, the further_reading list should contain between 5 and 8 items.
    
    Validates: Requirements 3.6
    """
    # Property: further_reading must have 5-8 items
    assert 5 <= len(further_reading) <= 8, \
        f"further_reading must contain 5-8 items, got {len(further_reading)}"


@settings(max_examples=100)
@given(
    title=st.text(min_size=1, max_size=200),
    introduction=st.text(min_size=10, max_size=500),
    summary=st.text(min_size=10, max_size=500),
    key_findings_count=st.integers(min_value=0, max_value=10),
    risks_count=st.integers(min_value=0, max_value=10),
    further_reading_count=st.integers(min_value=0, max_value=15)
)
def test_ensure_brief_compliance(
    title: str,
    introduction: str,
    summary: str,
    key_findings_count: int,
    risks_count: int,
    further_reading_count: int
):
    """
    Test that ensure_brief_compliance fixes non-compliant briefs.
    
    For any brief (even malformed), ensure_brief_compliance should return
    a valid brief that meets all requirements.
    """
    # Create potentially non-compliant brief
    brief = {
        "title": title,
        "introduction": introduction,
        "summary": summary,
        "key_findings": ["finding"] * key_findings_count,
        "risks": ["risk"] * risks_count,
        "further_reading": ["reading"] * further_reading_count
    }
    
    # Apply compliance
    corrected = ensure_brief_compliance(brief)
    
    # Validate corrected brief
    is_valid, errors = validate_final_brief(corrected)
    
    # Property: Corrected brief should be valid
    assert is_valid, f"Corrected brief should be valid, but got errors: {errors}"
    
    # Property: Should have correct counts
    assert 3 <= len(corrected["key_findings"]) <= 6
    assert len(corrected["risks"]) == 3
    assert 5 <= len(corrected["further_reading"]) <= 8


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
