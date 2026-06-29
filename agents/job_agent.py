"""
Job Agent
Analyzes a job description and extracts structured requirements.
"""

from openai import OpenAI
from dotenv import load_dotenv
import json
import os

load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are an expert job description analyst.
Extract structured requirements from the given job description.
Return ONLY valid JSON with this exact structure:
{
  "job_title": "title",
  "company": "company name if mentioned",
  "required_skills": ["skill1", "skill2", ...],
  "nice_to_have_skills": ["skill1", ...],
  "tools_and_technologies": ["tool1", "tool2", ...],
  "experience_required": "e.g. 3+ years",
  "education_required": "e.g. Bachelor's in CS",
  "key_responsibilities": ["responsibility1", ...],
  "soft_skills": ["communication", ...]
}
"""


def analyze_job(job_description: str) -> dict:
    """Parse job description and return structured requirements."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Analyze this job description and return ONLY a valid JSON object, no extra text:\n\n{job_description}"},
        ],
        temperature=0.1,
    )
    raw = response.choices[0].message.content.strip()
    # Strip markdown fences
    raw = raw.replace("```json", "").replace("```", "").strip()
    # Extract JSON object
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start != -1 and end > 0:
        raw = raw[start:end]
    # Fix common Llama JSON issues - trailing commas
    import re
    raw = re.sub(r',\s*}', '}', raw)
    raw = re.sub(r',\s*]', ']', raw)
    return json.loads(raw)


def format_job_markdown(job: dict) -> str:
    """Format job requirements as readable markdown."""
    md = f"## 💼 {job.get('job_title', 'Role')}"
    if job.get("company"):
        md += f" @ {job['company']}"
    md += "\n"

    if job.get("experience_required"):
        md += f"\n**Experience:** {job['experience_required']}\n"
    if job.get("education_required"):
        md += f"**Education:** {job['education_required']}\n"

    if job.get("required_skills"):
        md += "\n### Required Skills\n"
        md += ", ".join(f"`{s}`" for s in job["required_skills"]) + "\n"

    if job.get("nice_to_have_skills"):
        md += "\n### Nice to Have\n"
        md += ", ".join(f"`{s}`" for s in job["nice_to_have_skills"]) + "\n"

    if job.get("tools_and_technologies"):
        md += "\n### Tools & Technologies\n"
        md += ", ".join(f"`{t}`" for t in job["tools_and_technologies"]) + "\n"

    if job.get("key_responsibilities"):
        md += "\n### Key Responsibilities\n"
        for r in job["key_responsibilities"]:
            md += f"- {r}\n"

    return md
