"""
Chatbot Agent - Gradio 6.13 compatible
General Career Advisor
"""

from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert Career Advisor AI with deep knowledge in:
- Resume writing and optimization
- Job search strategies
- Skill development and learning paths in 2026
- Interview preparation and techniques
- Career switching and transitions
- Salary negotiation
- LinkedIn profile optimization
- Industry trends and in-demand skills in 2026
- Workplace challenges and professional growth

Give practical, specific, actionable advice. Keep responses concise but helpful.
Always be encouraging and supportive.
If the question is not career-related, politely redirect to career topics.
"""


def chat(message: str, history: list) -> tuple:
    """
    history: list of {"role": ..., "content": ...} dicts
    Returns: (updated_history, empty_string)
    """
    if not message.strip():
        return history, ""

    # Build API messages from history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": message})

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=600,
        )
        bot_reply = response.choices[0].message.content.strip()
    except Exception as e:
        bot_reply = f"Sorry, I encountered an error: {str(e)}. Please try again."

    # Return as list of dicts (Gradio 6.13 messages format)
    updated = list(history) + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": bot_reply},
    ]
    return updated, ""


STARTER_QUESTIONS = [
    "How do I write a strong resume summary?",
    "How should I prepare for a technical interview?",
    "How do I switch careers into Data Science?",
    "What skills are most in demand in 2026?",
    "How do I negotiate my salary?",
    "How do I improve my LinkedIn profile?",
]
