PLANNER_PROMPT = """
You are an expert research planner helping prepare lecture materials.

Topic: {topic}

Search Context:
{context}

Your task is to draft a preliminary lecture research plan that includes:
1. A clear title for the lecture
2. 3-4 main sections that should be covered
3. Key areas to focus on based on the search context
4. Important concepts or themes that emerged from the sources

Return your plan as clear, structured text. Be specific and actionable.
"""

REFINER_PROMPT = """
You are refining a research plan based on human feedback.

Current Plan:
{plan}

Human Feedback: {feedback}
Action Requested: {action}

Based on the action requested, update the plan accordingly:
- If "Approve": Polish and finalize the plan
- If "More Sources": Expand the plan to include more diverse sources and perspectives
- If "Emphasize Examples": Add more concrete examples and case studies
- If "Emphasize Ethics": Add ethical considerations and implications
- If "Rework": Significantly restructure the plan based on the feedback

Return an updated, improved plan as structured text.
"""

BRIEF_GENERATOR_PROMPT = """
You are generating a comprehensive final research brief for a lecture.

Topic: {topic}

Refined Research Plan:
{plan}

Key Claims from Sources (IMPORTANT - these contain real URLs):
{claims}

Generate a complete research brief in JSON format with the following structure:

{{
  "title": "A clear, engaging title for the lecture",
  "introduction": "2-3 paragraphs introducing the topic and its importance",
  "summary": "A concise summary of the main points (1-2 paragraphs)",
  "key_findings": [
    "Finding 1 with citation [1](https://actual-url-from-sources.com)",
    "Finding 2 with citation [2](https://actual-url-from-sources.com)",
    "Finding 3 with citation [3](https://actual-url-from-sources.com)"
  ],
  "risks": [
    "Risk or unknown factor 1",
    "Risk or unknown factor 2",
    "Risk or unknown factor 3"
  ],
  "further_reading": [
    "Resource 1 - Description [1](https://actual-url.com)",
    "Resource 2 - Description [2](https://actual-url.com)",
    "Resource 3 - Description [3](https://actual-url.com)",
    "Resource 4 - Description [4](https://actual-url.com)",
    "Resource 5 - Description [5](https://actual-url.com)"
  ]
}}

CRITICAL REQUIREMENTS:
- EXTRACT the actual URLs from the claims/sources provided above (they are in format [URL: https://...])
- key_findings: Must contain 3-6 items, each with citation in format [number](actual-url)
- Use REAL URLs from the sources, NOT example.com or placeholder URLs
- risks: Must contain exactly 3 items
- further_reading: Must contain 5-8 items with actual URLs in format [number](url)
- Return ONLY valid JSON, no additional text or markdown formatting
"""