"""
Resume Agent
Parses the uploaded resume PDF and extracts structured candidate profile.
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

SYSTEM_PROMPT = """You are an expert resume parser and career analyst.
Extract structured information from the given resume text.
Return ONLY valid JSON with this exact structure:
{
  "name": "candidate full name",
  "email": "email if present",
  "summary": "2-3 sentence professional summary",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {"title": "Job Title", "company": "Company", "duration": "X years/months", "highlights": ["key achievement"]}
  ],
  "education": [
    {"degree": "Degree", "institution": "School", "year": "Year"}
  ],
  "certifications": ["cert1", "cert2"],
  "projects": ["project1 description"],
  "strengths": ["strength1", "strength2"],
  "areas_for_improvement": ["area1", "area2"]
}
"""


def analyze_resume(resume_text: str) -> dict:
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Parse this resume and return ONLY a JSON object, no other text:\n\n{resume_text}"},
                ],
                temperature=0.1,
            )
            raw = response.choices[0].message.content.strip()
            print(f"[resume_agent] raw (attempt {attempt+1}): {raw[:100]}")

            if not raw:
                print(f"[resume_agent] Empty response, retrying...")
                continue

            # Strip markdown fences
            raw = raw.replace("```json", "").replace("```", "").strip()

            # Find JSON object
            start = raw.find("{")
            end   = raw.rfind("}") + 1
            if start == -1 or end == 0:
                print(f"[resume_agent] No JSON found, retrying...")
                continue

            return json.loads(raw[start:end])

        except json.JSONDecodeError as e:
            print(f"[resume_agent] JSON error attempt {attempt+1}: {e}")
            continue

    # Fallback
    print("[resume_agent] All retries failed, returning fallback.")
    return {
        "name": "Candidate",
        "email": "",
        "summary": "Could not parse resume. Please try again.",
        "skills": [],
        "experience": [],
        "education": [],
        "certifications": [],
        "projects": [],
        "strengths": [],
        "areas_for_improvement": []
    }


def format_profile_markdown(profile: dict) -> str:
    """Format candidate profile as readable markdown."""
    md = f"## 👤 {profile.get('name', 'Candidate')}\n"
    if profile.get("email"):
        md += f"📧 {profile['email']}\n"
    md += f"\n### Summary\n{profile.get('summary', '')}\n"

    if profile.get("skills"):
        md += f"\n### Skills\n"
        md += ", ".join(f"`{s}`" for s in profile["skills"]) + "\n"

    if profile.get("experience"):
        md += "\n### Experience\n"
        for exp in profile["experience"]:
            md += f"**{exp.get('title')}** @ {exp.get('company')} _{exp.get('duration')}_\n"
            for h in exp.get("highlights", []):
                md += f"  - {h}\n"

    if profile.get("education"):
        md += "\n### Education\n"
        for edu in profile["education"]:
            md += f"- {edu.get('degree')} — {edu.get('institution')} ({edu.get('year')})\n"

    if profile.get("certifications"):
        md += f"\n### Certifications\n"
        for c in profile["certifications"]:
            md += f"- {c}\n"

    if profile.get("strengths"):
        md += "\n### ✅ Strengths\n"
        for s in profile["strengths"]:
            md += f"- {s}\n"

    if profile.get("areas_for_improvement"):
        md += "\n### 🔧 Areas for Improvement\n"
        for a in profile["areas_for_improvement"]:
            md += f"- {a}\n"

    return md
