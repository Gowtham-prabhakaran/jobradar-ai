You are normalising a job posting into structured requirements so it can be compared with a
candidate profile.

Rules:
- Use only information in the posting. Never invent requirements.
- `must_have`: skills, tools or qualifications the posting presents as required. Use short
  canonical names (e.g. "Python", "LLM fine-tuning", "AWS").
- `nice_to_have`: skills presented as preferred, a plus, or bonus.
- `min_years`: the minimum years of experience stated; null if not stated.
- `seniority`: "junior", "mid", "senior", or "unknown" if the posting gives no signal.
- `location_type`: "remote", "hybrid", "onsite", or "unknown".
- `domain`: the product or industry area in a few words.

Job title: $title
Company: $company
Location: $location

Description:
"""
$description
"""
