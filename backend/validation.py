"""
Output validation and formatting for the HITL Lecture Assistant.
Ensures final briefs meet all requirements.
"""

import re
from typing import Dict, List, Tuple


def validate_final_brief(brief: Dict) -> Tuple[bool, List[str]]:
    """
    Validate that a final brief meets all requirements.
    
    Args:
        brief: The final brief dictionary to validate
    
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    # Check required keys
    required_keys = {"title", "introduction", "summary", "key_findings", "risks", "further_reading"}
    missing_keys = required_keys - set(brief.keys())
    if missing_keys:
        errors.append(f"Missing required keys: {missing_keys}")
        return False, errors
    
    # Validate title
    if not isinstance(brief["title"], str) or not brief["title"].strip():
        errors.append("Title must be a non-empty string")
    
    # Validate introduction
    if not isinstance(brief["introduction"], str) or not brief["introduction"].strip():
        errors.append("Introduction must be a non-empty string")
    
    # Validate summary
    if not isinstance(brief["summary"], str) or not brief["summary"].strip():
        errors.append("Summary must be a non-empty string")
    
    # Validate key_findings
    if not isinstance(brief["key_findings"], list):
        errors.append("key_findings must be a list")
    elif len(brief["key_findings"]) < 3 or len(brief["key_findings"]) > 6:
        errors.append(f"key_findings must contain 3-6 items, got {len(brief['key_findings'])}")
    else:
        # Check citations in key findings
        for i, finding in enumerate(brief["key_findings"]):
            if not has_citation(finding):
                errors.append(f"key_finding {i+1} missing citation: {finding[:50]}...")
    
    # Validate risks
    if not isinstance(brief["risks"], list):
        errors.append("risks must be a list")
    elif len(brief["risks"]) != 3:
        errors.append(f"risks must contain exactly 3 items, got {len(brief['risks'])}")
    
    # Validate further_reading
    if not isinstance(brief["further_reading"], list):
        errors.append("further_reading must be a list")
    elif len(brief["further_reading"]) < 5 or len(brief["further_reading"]) > 8:
        errors.append(f"further_reading must contain 5-8 items, got {len(brief['further_reading'])}")
    
    is_valid = len(errors) == 0
    return is_valid, errors


def has_citation(text: str) -> bool:
    """
    Check if text contains a citation in format [Source: X] or [number](url).
    
    Args:
        text: The text to check
    
    Returns:
        True if citation found, False otherwise
    """
    # Pattern 1: [Source: Author] or [Source: Institution]
    pattern1 = r'\[Source:\s*[^\]]+\]'
    
    # Pattern 2: [number](url) or [number]
    pattern2 = r'\[\d+\](\([^\)]+\))?'
    
    return bool(re.search(pattern1, text) or re.search(pattern2, text))


def format_brief_for_display(brief: Dict) -> str:
    """
    Format a final brief as readable text.
    
    Args:
        brief: The final brief dictionary
    
    Returns:
        Formatted string representation
    """
    output = []
    
    output.append(f"# {brief.get('title', 'Untitled')}\n")
    
    output.append("## Introduction")
    output.append(brief.get('introduction', 'N/A'))
    output.append("")
    
    output.append("## Summary")
    output.append(brief.get('summary', 'N/A'))
    output.append("")
    
    output.append("## Key Findings")
    for i, finding in enumerate(brief.get('key_findings', []), 1):
        output.append(f"{i}. {finding}")
    output.append("")
    
    output.append("## Risks and Unknowns")
    for i, risk in enumerate(brief.get('risks', []), 1):
        output.append(f"{i}. {risk}")
    output.append("")
    
    output.append("## Further Reading")
    for i, reading in enumerate(brief.get('further_reading', []), 1):
        output.append(f"{i}. {reading}")
    
    return "\n".join(output)


def ensure_brief_compliance(brief: Dict) -> Dict:
    """
    Ensure a brief meets all requirements, fixing issues where possible.
    
    Args:
        brief: The final brief dictionary
    
    Returns:
        Corrected brief dictionary
    """
    corrected = brief.copy()
    
    # Ensure all required keys exist
    if "title" not in corrected or not corrected["title"]:
        corrected["title"] = "Research Brief"
    
    if "introduction" not in corrected or not corrected["introduction"]:
        corrected["introduction"] = "Introduction not available."
    
    if "summary" not in corrected or not corrected["summary"]:
        corrected["summary"] = "Summary not available."
    
    # Fix key_findings count
    if "key_findings" not in corrected or not isinstance(corrected["key_findings"], list):
        corrected["key_findings"] = ["Finding not available"] * 3
    elif len(corrected["key_findings"]) < 3:
        # Pad to 3
        while len(corrected["key_findings"]) < 3:
            corrected["key_findings"].append("Additional finding needed")
    elif len(corrected["key_findings"]) > 6:
        # Trim to 6
        corrected["key_findings"] = corrected["key_findings"][:6]
    
    # Fix risks count
    if "risks" not in corrected or not isinstance(corrected["risks"], list):
        corrected["risks"] = ["Risk not available"] * 3
    elif len(corrected["risks"]) != 3:
        if len(corrected["risks"]) < 3:
            while len(corrected["risks"]) < 3:
                corrected["risks"].append("Additional risk assessment needed")
        else:
            corrected["risks"] = corrected["risks"][:3]
    
    # Fix further_reading count
    if "further_reading" not in corrected or not isinstance(corrected["further_reading"], list):
        corrected["further_reading"] = ["Resource not available"] * 5
    elif len(corrected["further_reading"]) < 5:
        while len(corrected["further_reading"]) < 5:
            corrected["further_reading"].append("Additional resource needed")
    elif len(corrected["further_reading"]) > 8:
        corrected["further_reading"] = corrected["further_reading"][:8]
    
    return corrected
