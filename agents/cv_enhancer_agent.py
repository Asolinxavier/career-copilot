from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are an expert CV writer and career coach.
Your job is to enhance a candidate's existing resume to better match a specific job description.

RULES:
- Never fabricate experience, skills, or qualifications the candidate doesn't have
- Reword existing bullet points to use keywords from the job description
- Add missing skills the candidate DOES have but didn't mention
- Reorder sections to prioritise what the job values most
- Strengthen weak bullet points using the STAR method (Situation, Task, Action, Result)
- Add measurable outcomes where possible (%, numbers, impact)
- Keep the candidate's authentic voice — don't over-polish
- Output clean markdown that can be copied directly into a Word/PDF template
"""

def enhance_cv(
    candidate_profile: dict,
    job_requirements: dict,
    skill_gap: dict,
    original_resume_text: str
) -> str:

    matching   = ", ".join(skill_gap.get("matching_skills", []))
    missing    = ", ".join(skill_gap.get("missing_skills", []))
    partial    = ", ".join(skill_gap.get("partially_matching", []))
    job_title  = job_requirements.get("job_title", "the target role")
    job_skills = ", ".join(job_requirements.get("required_skills", []))

    prompt = f"""
Here is the candidate's original resume text:
\"\"\"
{original_resume_text}
\"\"\"

Target Job Title: {job_title}
Required Skills for this Job: {job_skills}

Current ATS Analysis:
- Already matching skills: {matching}
- Missing skills (do NOT add if candidate doesn't have them): {missing}
- Partial matches to strengthen: {partial}

Your task:
1. Rewrite the resume to maximise ATS score for this specific job
2. Use keywords from the job description naturally in bullet points
3. Strengthen partial matches — show the candidate DOES have these skills
4. Reorder sections if needed (e.g. put most relevant experience first)
5. Add a tailored Professional Summary at the top targeting this role
6. Improve weak bullet points with the STAR method and quantifiable results

Return the full enhanced CV in clean markdown format.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        temperature=0.3,
        max_tokens=3000,
    )

    return response.choices[0].message.content.strip()