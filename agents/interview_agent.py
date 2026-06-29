"""
Interview Agent
Generates technical and behavioral interview questions with model answers.
"""

from openai import OpenAI
from dotenv import load_dotenv
import json
import os
import time

load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are an interview preparation coach.
Generate basic, standard interview preparation material for a given job role.

RULES:
- Focus on GENERAL preparation for the job title and industry
- Do NOT tailor questions to a specific candidate's background
- Cover the most commonly asked questions for this type of role
- Include a mix of technical, behavioural, and situational questions
- Keep answers concise and beginner-friendly
- This should be useful for ANY candidate applying to this role
"""

def generate_interview_prep(job_requirements: dict) -> str:
    import json

    prompt = f"""
                Job Title: {job_requirements.get('job_title', 'the target role')}
                Required Skills: {json.dumps(job_requirements.get('required_skills', []))}
                Tools: {json.dumps(job_requirements.get('tools_and_technologies', []))}
                Key Responsibilities: {json.dumps(job_requirements.get('key_responsibilities', []))}

                Generate standard interview preparation material for this role:
                - 5 technical questions (with brief model answers)
                - 4 behavioral/situational questions (with brief guidance using STAR framework)
                - 3 good questions a candidate can ask the interviewer
                - 3 general preparation tips

                Format the entire response as clean, readable Markdown with clear ## headings
                for each section (Technical Questions, Behavioral Questions, Questions to Ask, Tips).
                """

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": prompt},
                ],
                temperature=0.4,
                max_tokens=1500,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            if "rate_limit" in str(e).lower() or "429" in str(e):
                wait = 10 * (attempt + 1)
                print(f"[interview_agent] Rate limit hit, waiting {wait}s...")
                time.sleep(wait)
                continue
            raise
    return "_Interview prep could not be generated due to rate limits. Please try again._"



def format_interview_markdown(interview: dict) -> str:
    """Format interview prep as markdown."""
    md = "## 🎤 Technical Questions\n\n"
    for i, q in enumerate(interview.get("technical_questions", []), 1):
        difficulty_emoji = {"Easy": "🟢", "Medium": "🟡", "Hard": "🔴"}.get(
            q.get("difficulty", "Medium"), "🟡"
        )
        md += f"### Q{i}: {q['question']}\n"
        md += f"{difficulty_emoji} **{q.get('difficulty')}** | 📌 {q.get('topic')}\n\n"
        md += f"**Model Answer:**\n{q.get('model_answer', '')}\n\n"
        if q.get("follow_ups"):
            md += f"**Follow-ups:** {q['follow_ups'][0]}\n\n"

    md += "---\n## 🤝 Behavioral Questions\n\n"
    for i, q in enumerate(interview.get("behavioral_questions", []), 1):
        md += f"### B{i}: {q['question']}\n"
        md += f"**Competency:** {q.get('competency')}\n\n"
        star = q.get("star_framework", {})
        if star:
            md += "**STAR Framework:**\n"
            md += f"- **S**ituation: {star.get('situation', '')}\n"
            md += f"- **T**ask: {star.get('task', '')}\n"
            md += f"- **A**ction: {star.get('action', '')}\n"
            md += f"- **R**esult: {star.get('result', '')}\n\n"

    if interview.get("questions_to_ask_interviewer"):
        md += "---\n## ❓ Questions to Ask the Interviewer\n"
        for q in interview["questions_to_ask_interviewer"]:
            md += f"- {q}\n"

    if interview.get("preparation_tips"):
        md += "\n---\n## 💡 Preparation Tips\n"
        for t in interview["preparation_tips"]:
            md += f"- {t}\n"

    return md