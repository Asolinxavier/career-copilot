"""
Learning Agent
Generates a personalized 4-week learning roadmap based on skill gaps.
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

SYSTEM_PROMPT = """You are a technical learning roadmap designer.
Create a 4-week learning roadmap based purely on what the job requires.

RULES:
- Base the roadmap ONLY on the job description requirements
- Do NOT consider the candidate's existing skills
- Assume the learner is starting fresh on all required skills
- Be specific — name real tools, courses, and resources
- Each week must build on the previous week
- Week 4 must include a hands-on project using the job's tech stack
"""

def generate_roadmap(job_requirements: dict, rag_context: str = "") -> str:
    job_title  = job_requirements.get("job_title", "the role")
    skills     = ", ".join(job_requirements.get("required_skills", []))
    tech_stack = ", ".join(job_requirements.get("responsibilities", []))

    prompt = f"""
Job Title: {job_title}
Required Skills: {skills}
Key Responsibilities: {tech_stack}

Additional Context from Course Materials:
{rag_context if rag_context else "None available."}

Create a strict 4-week learning roadmap to prepare someone for THIS job from scratch.

Structure each week as:
Week N — [Theme]
- Daily Focus (Mon–Fri): what to study each day
- Key Topics: specific concepts to cover
- Resources: real course names (Udemy, YouTube, docs, freeCodeCamp etc.)
- Practice Task: hands-on exercise for the week
- Milestone: what the learner should be able to do by end of week

Week 4 must end with a capstone project using the exact tech stack from the JD.

Base this ONLY on what the job requires — not on any candidate's background.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def format_roadmap_markdown(roadmap: dict) -> str:
    """Format learning roadmap as markdown."""
    md = f"## 🗺️ {roadmap.get('title', 'Learning Roadmap')}\n"
    md += f"**Goal:** {roadmap.get('goal', '')}\n"
    md += f"**Estimated time:** ~{roadmap.get('estimated_hours_per_week', 10)} hours/week\n\n"

    for week in roadmap.get("weeks", []):
        md += f"---\n### Week {week['week']}: {week['theme']}\n"
        md += f"**Focus:** " + ", ".join(f"`{s}`" for s in week.get("focus_skills", [])) + "\n\n"

        md += "**Daily Tasks:**\n"
        for i, task in enumerate(week.get("daily_tasks", []), 1):
            md += f"- Day {i}: {task}\n"

        if week.get("resources"):
            md += "\n**Resources:**\n"
            for r in week["resources"]:
                md += f"- [{r.get('title')}]({r.get('url_or_platform', '#')}) _{r.get('type')}_\n"

        if week.get("project"):
            md += f"\n**🛠️ Project:** {week['project']}\n"

        if week.get("milestone"):
            md += f"\n**✅ Milestone:** {week['milestone']}\n"

    if roadmap.get("final_project"):
        md += f"\n---\n## 🏆 Capstone Project\n{roadmap['final_project']}\n"

    return md
