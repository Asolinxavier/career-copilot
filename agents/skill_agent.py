"""
Skill Gap Agent
Compares candidate profile against job requirements and generates gap report + ATS score.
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

def normalize_skill_gap(data: dict) -> dict:
    """Handle cases where model returns skills as objects instead of plain strings."""

    def extract_names(items):
        if not items:
            return []
        if isinstance(items[0], dict):
            return [i.get("skill") or i.get("name") or str(i) for i in items]
        return [str(i) for i in items]

    required = data.get("required_skills", [])
    if required and isinstance(required, list) and len(required) > 0 and isinstance(required[0], dict):
        matching = [i.get("skill") for i in required if i.get("matched") or i.get("match") == "full"]
        missing  = [i.get("skill") for i in required if not i.get("matched") and i.get("match") != "full"]
        partial  = [i.get("skill") for i in required if i.get("match") in ("partial", "partially")]

        data["matching_skills"]    = matching or extract_names(data.get("matching_skills", []))
        data["missing_skills"]     = missing  or extract_names(data.get("missing_skills",  []))
        data["partially_matching"] = partial  or extract_names(data.get("partially_matching", []))
    else:
        data["matching_skills"]    = extract_names(data.get("matching_skills", []))
        data["missing_skills"]     = extract_names(data.get("missing_skills",  []))
        data["partially_matching"] = extract_names(data.get("partially_matching", []))

    return data

SYSTEM_PROMPT = """You are a career gap analyst and ATS scoring expert.
Given a candidate profile and job requirements, produce a detailed skill gap analysis.

ATS SCORING RULES — follow strictly:
- 90-100: Candidate matches 90%+ of required skills and experience
- 70-89:  Good match, minor gaps
- 50-69:  Moderate match, several missing skills
- 30-49:  Weak match, major gaps
- Below 30: Poor fit

Calculate the score mathematically:
- Count total required skills from job
- Count how many candidate has
- Base score = (matching / total) * 100
- Adjust ±10 for experience level match

CRITICAL JSON FORMAT — return ONLY this structure, no extra fields:
{
  "ats_score": <integer>,
  "ats_reasoning": "X out of Y required skills matched. Score adjusted for experience.",
  "matching_skills": ["Python", "Docker"],
  "missing_skills": ["Kubernetes", "Go"],
  "partially_matching": ["AWS"],
  "experience_gap": "...",
  "education_match": "...",
  "overall_assessment": "...",
  "top_recommendations": ["...", "..."]
}

RULES:
- matching_skills, missing_skills, partially_matching must be plain lists of strings
- Do NOT return skills as objects like {"skill": "Python", "matched": true}
- Do NOT nest or group skills in any way
"""


def analyze_skill_gap(candidate_profile: dict, job_requirements: dict) -> dict:
    prompt = f"""
Candidate Profile:
{json.dumps(candidate_profile, indent=2)}

Job Requirements:
{json.dumps(job_requirements, indent=2)}

Analyze the gap and return ONLY valid JSON, no extra text.
"""
    # Retry up to 3 times
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
            )

            raw = response.choices[0].message.content.strip()

            # Debug: print what came back
            print(f"[skill_agent] raw response (attempt {attempt+1}): {raw[:200]}")

            if not raw:
                print(f"[skill_agent] Empty response on attempt {attempt+1}, retrying...")
                continue

            # Strip markdown fences
            raw = raw.replace("```json", "").replace("```", "").strip()

            # Extract JSON object
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start == -1 or end == 0:
                print(f"[skill_agent] No JSON found, retrying...")
                continue

            parsed = json.loads(raw[start:end])
            return normalize_skill_gap(parsed)

        except json.JSONDecodeError as e:
            print(f"[skill_agent] JSON parse error on attempt {attempt+1}: {e}")
            continue

    # Fallback if all retries fail
    print("[skill_agent] All retries failed, returning fallback.")
    return {
        "ats_score": 0,
        "ats_reasoning": "Analysis failed — please try again.",
        "matching_skills": [],
        "missing_skills": [],
        "partially_matching": [],
        "experience_gap": "Unable to assess",
        "education_match": "Unable to assess",
        "overall_assessment": "Analysis could not be completed. Please retry.",
        "top_recommendations": ["Please try again in a few seconds."]
    }

def format_gap_markdown(skill_gap: dict) -> str:
    score = skill_gap.get("ats_score", 0)
    
    if score >= 80:
        emoji = "🟢"
    elif score >= 60:
        emoji = "🟡"
    else:
        emoji = "🔴"

    matching   = skill_gap.get("matching_skills", [])
    missing    = skill_gap.get("missing_skills", [])
    partial    = skill_gap.get("partially_matching", [])
    recs       = skill_gap.get("top_recommendations", [])
    reasoning  = skill_gap.get("ats_reasoning", "")
    assessment = skill_gap.get("overall_assessment", "")
    exp_gap    = skill_gap.get("experience_gap", "")
    edu_match  = skill_gap.get("education_match", "")

    md = f"""{emoji} **ATS Compatibility Score: {score}/100**

> {reasoning}

### Overall Assessment
{assessment}

---

### ✅ Matching Skills ({len(matching)})
{chr(10).join(f"- {s}" for s in matching) if matching else "_None found_"}

---

### ❌ Missing Skills ({len(missing)})
{chr(10).join(f"- {s}" for s in missing) if missing else "_None — great fit!_"}

---

### 🔶 Partial Matches ({len(partial)})
{chr(10).join(f"- {s}" for s in partial) if partial else "_None_"}

---

### 📋 Experience Gap
{exp_gap if exp_gap else "_Not assessed_"}

### 🎓 Education Match
{edu_match if edu_match else "_Not assessed_"}

---

### 🚀 Top Recommendations
{chr(10).join(f"{i+1}. {r}" for i, r in enumerate(recs)) if recs else "_No recommendations_"}
"""
    return md
