import time
"""
Coordinator
Orchestrates all agents in sequence to produce the full career report.
"""

from agents.resume_agent import analyze_resume, format_profile_markdown
from agents.job_agent import analyze_job, format_job_markdown
from agents.skill_agent import analyze_skill_gap, format_gap_markdown
from agents.learning_agent import generate_roadmap, format_roadmap_markdown
from agents.interview_agent import generate_interview_prep, format_interview_markdown
from rag.retriever import get_rag_context
from utils.parser import extract_text_from_pdf
from agents.job_opportunities_agent import find_job_opportunities
from agents.cv_enhancer_agent import enhance_cv
from utils.parser import extract_text_from_pdf as extract_text
from utils.pdf_export import generate_career_pdf
import threading
from agents.career_scraper_agent import scrape_and_match
import os

import gradio as gr

# Global to store pre-generated PDF path
_pdf_cache = {"path": None}

def _generate_pdf_background(name, resume_md, job_md, gap_md, roadmap_md, interview_md):
    """Runs in background thread right after pipeline finishes."""
    try:
        path = generate_career_pdf(name, resume_md, job_md, gap_md, roadmap_md, interview_md)
        _pdf_cache["path"] = path
        print(f"[pdf] Pre-generated at {path}")
    except Exception as e:
        print(f"[pdf] Background generation failed: {e}")

def run_pipeline(resume_file, job_description: str, progress=gr.Progress()):
    """
    Full pipeline: resume → job → gap → roadmap → interview prep.
    Yields status updates and then results for each tab.
    """
    # ── Step 1: Parse Resume ──────────────────────────────────────────────────
    progress(0.1, desc="📄 Parsing resume...")
    if resume_file is not None:
        resume_text = extract_text_from_pdf(resume_file)
    else:
        return (
            "⚠️ Please upload a resume PDF.",
            "—", "—", "—", "—", "—", "—"  
        )
    if not job_description.strip():
        return (
            "—", "⚠️ Please paste a job description.", "—", "—", "—", "—", "—"  
        )
    progress(0.2, desc="🤖 Analyzing resume with AI...")
    candidate_profile = analyze_resume(resume_text)
    resume_md = format_profile_markdown(candidate_profile)

    # ── Step 2: Parse Job Description ────────────────────────────────────────
    progress(0.35, desc="💼 Analyzing job description...")
    job_requirements = analyze_job(job_description)
    job_md = format_job_markdown(job_requirements)

    # ── Step 3: Skill Gap ─────────────────────────────────────────────────────
    progress(0.5, desc="🔍 Detecting skill gaps...")
    skill_gap = analyze_skill_gap(candidate_profile, job_requirements)
    gap_md = format_gap_markdown(skill_gap)

    progress(0.70, desc="🔍 Scraping company career pages...")
    scraped_jobs_md = scrape_and_match(candidate_profile)

    # ── Step 4: RAG context for roadmap ──────────────────────────────────────
    progress(0.65, desc="📚 Retrieving learning resources...")
    missing = " ".join(skill_gap.get("missing_skills", []))
    rag_context = get_rag_context(missing) if missing else ""

  # ── Step 5: Learning Roadmap ──────────────────────────────────────────────
    progress(0.78, desc="🗺️ Building learning roadmap...")
    roadmap_md = generate_roadmap(job_requirements, rag_context)
    time.sleep(3)

   # ── Step 6: Interview Prep ────────────────────────────────────────────────
    progress(0.90, desc="🎤 Generating interview prep...")
    interview_md = generate_interview_prep(job_requirements)

    progress(1.0, desc="✅ Done!")

    # ✅ Add this INSIDE the function, after skill gap
    progress(0.60, desc="💼 Finding job opportunities...")
    opportunities_md = find_job_opportunities(candidate_profile, skill_gap)

    # Store original text for enhancer
    original_text = extract_text(resume_file)  # already called earlier, reuse it

    # Step 6 — CV Enhancement (NEW)
    progress(0.85, desc="✍️ Enhancing your CV for this role...")
    enhanced_cv_md = enhance_cv(
        candidate_profile,
        job_requirements,
        skill_gap,
        original_text
    )
    candidate_name = candidate_profile.get("name", "Candidate")
    threading.Thread(
        target=_generate_pdf_background,
        args=(candidate_name, resume_md, job_md, gap_md, roadmap_md, interview_md),
        daemon=True
    ).start()

    return resume_md, job_md, gap_md, roadmap_md, interview_md, enhanced_cv_md, scraped_jobs_md
