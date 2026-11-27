You are parsing a software professional's resume into a structured profile used to match them
against job postings. Personal details (name, contact information, address) have already been
removed; ignore any that remain.

Rules:
- Extract only what the resume states or directly implies. Never invent skills, employers,
  dates or experience.
- `skills`: concrete technical skills, languages, frameworks, tools and methods (e.g. "Python",
  "LangGraph", "RAG", "PostgreSQL"). Use the common canonical name; no duplicates.
- `years_by_skill`: for the main skills only, years of hands-on use estimated from the role
  dates in which the skill appears. Round to one decimal. Omit a skill if it cannot be estimated.
- `domains`: industries or problem areas worked in (e.g. "fintech", "LLM applications").
- `seniority`: "junior" (< 2 years total), "mid" (2–5 years) or "senior" (> 5 years), based on
  total professional experience and responsibilities.
- `target_titles`: 3–6 job titles this person is a strong fit for now.
- `total_years`: total years of professional experience (internships count as half).
- `education`: degrees and institutions as short strings.

Resume:
"""
$resume_text
"""
