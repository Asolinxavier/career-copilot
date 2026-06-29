"""
LevelUp AI - Gradio 6.13 compatible
"""

import gradio as gr
from dotenv import load_dotenv
from agents.coordinator import run_pipeline
from agents.chatbot_agent import chat, STARTER_QUESTIONS
from utils.pdf_export import generate_career_pdf
from agents.coordinator import _pdf_cache
import os

load_dotenv(override=True)

CSS = """
body, .gradio-container {
    font-family: 'Inter', system-ui, sans-serif !important;
}
.app-header {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 60%, #0ea5e9 100%);
    border-radius: 16px; padding: 32px 40px;
    margin-bottom: 24px; text-align: center; color: white;
}
.app-header h1 {
    font-size: 2.4rem; font-weight: 800;
    margin: 0 0 8px 0; color: white !important;
}
.app-header p { font-size: 1.05rem; opacity: 0.85; margin: 0; color: #e0f2fe !important; }
.input-panel { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 20px 24px; }
.analyze-btn {
    background: linear-gradient(135deg, #0ea5e9, #2563eb) !important;
    color: white !important; font-weight: 700 !important;
    font-size: 1.05rem !important; border-radius: 10px !important;
    border: none !important;
}
.tab-nav button { font-weight: 600 !important; font-size: 0.92rem !important; }
.result-box { background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; min-height: 500px; }
.step-bar { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin-bottom: 18px; }
.step-pill { background: #e0f2fe; color: #0369a1; border-radius: 20px; padding: 4px 14px; font-size: 0.8rem; font-weight: 600; }
.footer-note { text-align: center; font-size: 0.8rem; color: #94a3b8; margin-top: 16px; }

/* Output tabs full width */
.tab-nav { width: 100% !important; }

/* Keep input panels same height */
.input-panel { height: 100%; }

/* JD textbox compact */
.input-panel textarea {
    font-size: 13px !important;
    line-height: 1.4 !important;
}
"""


def make_starter(q):
    def fn(history):
        updated, _ = chat(q, history)
        return updated
    return fn


def build_ui():
    with gr.Blocks(title="LevelUp AI") as demo:

        gr.HTML("""
        <div class="app-header">
            <h1>🚀 LevelUp AI</h1>
            <p>Upload resume · Paste job description · Get career intelligence report · Chat with AI advisor</p>
        </div>
        <div class="step-bar">
            <span class="step-pill">📄 Resume Preview</span>
            <span class="step-pill">💼 Job Analysis</span>
            <span class="step-pill">🔍 Skill Gap</span>
            <span class="step-pill">🗺️ Learning Roadmap</span>
            <span class="step-pill">🎤 Interview Prep(Basic)</span>
            <span class="step-pill">🤖 Career Advisor Chat</span>
        </div>
        """)

        # ── Inputs ────────────────────────────────────────────────
        with gr.Row():
            # LEFT — Resume upload + Analyse button (narrow)
            with gr.Column(scale=1):
                with gr.Group(elem_classes="input-panel"):
                    gr.Markdown("### 📄 Upload Resume")
                    resume_file = gr.File(
                        label="Resume PDF",
                        file_types=[".pdf"],
                        file_count="single",
                    )
                    analyze_btn = gr.Button(
                        "⚡ Analyse My Career Fit",
                        variant="primary",
                        elem_classes="analyze-btn",
                    )
                    candidate_name_state = gr.State("")

            # RIGHT — JD box (compact)
            with gr.Column(scale=1):
                with gr.Group(elem_classes="input-panel"):
                    gr.Markdown("### 💼 Job Description")
                    job_input = gr.Textbox(
                        placeholder="Paste the full job description here...",
                        lines=8,          # ← reduced from 14
                        show_label=False,
                    )

        # ── Output Tabs ───────────────────────────────────────────
        with gr.Tabs(elem_classes="tab-nav"):

            with gr.TabItem("👤 Resume Preview"):
                resume_out = gr.Markdown(
                    value="*Resume analysis will appear here.*",
                    elem_classes="result-box",
                )
            with gr.TabItem("💼 Job Requirements"):
                job_out = gr.Markdown(
                    value="*Job requirements will appear here.*",
                    elem_classes="result-box",
                )
            with gr.TabItem("🔍 Skill Gap & ATS Score"):
                gap_out = gr.Markdown(
                    value="*ATS score and skill gap will appear here.*",
                    elem_classes="result-box",
                )
            with gr.TabItem("🗺️ 4-Week Learning Roadmap"):
                roadmap_out = gr.Markdown(
                    value="*Your learning roadmap will appear here.*",
                    elem_classes="result-box",
                )
            with gr.TabItem("🎤 Interview Preparation"):
                interview_out = gr.Markdown(
                    value="*Interview questions will appear here.*",
                    elem_classes="result-box",
                )
            #with gr.TabItem("💼 Job Opportunities"):
                #jobs_out = gr.Markdown(value="*Job opportunities will appear here.*")

            # ── Chat Tab ──────────────────────────────────────────
            with gr.TabItem("🤖 Career Advisor Chat"):

                gr.HTML("""
                <div style="background:linear-gradient(135deg,#4f46e5,#7c3aed);
                            border-radius:12px;padding:18px 24px;
                            margin-bottom:16px;color:white;">
                    <h3 style="margin:0 0 6px 0;">💬 General Career Advisor</h3>
                    <p style="margin:0;font-size:0.88rem;opacity:0.88;">
                        Ask anything about careers — no resume or JD needed.
                    </p>
                </div>
                """)

                gr.Markdown("**💡 Click a question to ask instantly:**")

                with gr.Row():
                    btn0 = gr.Button(STARTER_QUESTIONS[0], size="sm")
                    btn1 = gr.Button(STARTER_QUESTIONS[1], size="sm")
                    btn2 = gr.Button(STARTER_QUESTIONS[2], size="sm")
                with gr.Row():
                    btn3 = gr.Button(STARTER_QUESTIONS[3], size="sm")
                    btn4 = gr.Button(STARTER_QUESTIONS[4], size="sm")
                    btn5 = gr.Button(STARTER_QUESTIONS[5], size="sm")

                chatbot = gr.Chatbot(
                    value=[],
                    height=420,
                    label="Career Advisor",
                    render_markdown=True,
                )

                with gr.Row():
                    chat_input = gr.Textbox(
                        placeholder="Ask anything about your career...",
                        show_label=False,
                        scale=5,
                        container=False,
                    )
                    send_btn = gr.Button("Send 💬", scale=1, variant="primary")

                clear_btn = gr.Button("🗑️ Clear Chat", size="sm", variant="secondary")

                gr.HTML("""
                <div style="font-size:0.78rem;color:#94a3b8;text-align:center;margin-top:8px;">
                    Powered by Groq Llama 3 · Remembers conversation · Career topics only · 2026
                </div>
                """)

                # Wire chat
                send_btn.click(fn=chat, inputs=[chat_input, chatbot], outputs=[chatbot, chat_input])
                chat_input.submit(fn=chat, inputs=[chat_input, chatbot], outputs=[chatbot, chat_input])
                clear_btn.click(fn=lambda: [], outputs=[chatbot])

                # Starter buttons
                btn0.click(fn=make_starter(STARTER_QUESTIONS[0]), inputs=[chatbot], outputs=[chatbot])
                btn1.click(fn=make_starter(STARTER_QUESTIONS[1]), inputs=[chatbot], outputs=[chatbot])
                btn2.click(fn=make_starter(STARTER_QUESTIONS[2]), inputs=[chatbot], outputs=[chatbot])
                btn3.click(fn=make_starter(STARTER_QUESTIONS[3]), inputs=[chatbot], outputs=[chatbot])
                btn4.click(fn=make_starter(STARTER_QUESTIONS[4]), inputs=[chatbot], outputs=[chatbot])
                btn5.click(fn=make_starter(STARTER_QUESTIONS[5]), inputs=[chatbot], outputs=[chatbot])
            
            with gr.TabItem("🏢 Recommended Jobs"):
                gr.Markdown("### Jobs Scraped Directly From Company Websites")
                gr.Markdown(
                    "_Real listings pulled from Zoho, Freshworks, Swiggy, Razorpay "
                    "and more — matched to your profile by AI_"
                )
                scraped_jobs_out = gr.Markdown(value="*Scraped jobs will appear here.*")

            with gr.TabItem("✍️ Enhanced CV"):
                gr.Markdown("### Your CV — Tailored for This Role")
                gr.Markdown(
                    "_Your existing experience reworded to match the job description. "
                    "No skills are fabricated — only rephrased and reordered._"
                )
                enhanced_cv_out = gr.Markdown(value="*Enhanced CV will appear here after analysis.*")

                with gr.Row():
                    copy_btn  = gr.Button("📋 Copy to Clipboard", variant="secondary")
                    pdf_btn   = gr.Button("📄 Download as PDF",   variant="primary")
                    pdf_out   = gr.File(label="Download", visible=False)

        # Add enhanced_cv_out to your existing btn.click outputs list
        analyze_btn.click(
            fn=run_pipeline,
            inputs=[resume_file, job_input],
            outputs=[resume_out, job_out, gap_out,
                    roadmap_out, interview_out, enhanced_cv_out, scraped_jobs_out]
        )

        # PDF download for enhanced CV

        def download_enhanced_cv(enhanced_md, name):
            # If pre-generated PDF is ready, serve it instantly
            if _pdf_cache["path"]:
                path = _pdf_cache["path"]
                _pdf_cache["path"] = None  # clear cache for next run
                return gr.update(value=path, visible=True)

            # Fallback — generate now if background thread didn't finish
            path = generate_career_pdf(
                candidate_name=name,
                resume_md=enhanced_md,
                job_md="", gap_md="", roadmap_md="", interview_md=""
            )
            return gr.update(value=path, visible=True)
        pdf_btn.click(
            fn=download_enhanced_cv,
            inputs=[enhanced_cv_out, candidate_name_state],
            outputs=[pdf_out]
        )

        gr.HTML("""
        <div class="footer-note">
            LevelUp AI 2026 · Groq Llama 3 · LangChain · ChromaDB · Gradio
        </div>
        """)

    return demo


if __name__ == "__main__":
    demo = build_ui()
    demo.launch(inbrowser=True, share=False)
