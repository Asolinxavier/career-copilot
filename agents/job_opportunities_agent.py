from openai import OpenAI
import os

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.1-8b-instant"

def find_job_opportunities(candidate_profile: dict, skill_gap: dict) -> str:
    skills = ", ".join(candidate_profile.get("skills", []))
    missing = ", ".join(skill_gap.get("missing_skills", []))
    
    prompt = f"""
    Candidate Skills: {skills}
    Missing Skills: {missing}
    ATS Score: {skill_gap.get('ats_score')}
    
    Suggest 5 realistic job roles this candidate should apply to RIGHT NOW,
    and 3 roles to target after closing skill gaps.
    Include job title, why they're a fit, and where to search (LinkedIn/Naukri/Wellfound).
    """
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
    )
    return response.choices[0].message.content.strip()