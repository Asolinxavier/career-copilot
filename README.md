# 🚀 AI Career Copilot

> Multi-Agent AI system for resume analysis, skill gap detection, learning roadmaps, and interview preparation.

Built using patterns from the **llm_engineering** course: OpenAI GPT-4o-mini, LangChain, ChromaDB RAG, and Gradio.

---

## Features

| Agent | What it does |
|---|---|
| **Resume Agent** | Parses PDF → extracts skills, experience, education, strengths |
| **Job Agent** | Analyzes job description → extracts required skills, tools, responsibilities |
| **Skill Gap Agent** | Compares candidate vs job → ATS score (0-100) + gap report |
| **Learning Agent** | Generates 4-week personalized roadmap + resources (RAG-enhanced) |
| **Interview Agent** | Creates technical + behavioral questions with model answers |

---

## Quickstart

```bash
# 1. Clone / copy this folder
cd career-copilot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your OpenAI key
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 4. (Optional) Add your own course PDFs/notes to data/courses/
#    Then index them:
python -m rag.ingest

# 5. Run the app
python app.py
```

The Gradio UI opens at http://localhost:7860

---

## Project Structure

```
career-copilot/
├── app.py                    ← Gradio UI entry point
├── requirements.txt
├── .env.example
│
├── agents/
│   ├── coordinator.py        ← Orchestrates all agents
│   ├── resume_agent.py       ← Resume parsing & profiling
│   ├── job_agent.py          ← Job description analysis
│   ├── skill_agent.py        ← Skill gap + ATS scoring
│   ├── learning_agent.py     ← 4-week learning roadmap
│   └── interview_agent.py    ← Interview prep generator
│
├── rag/
│   ├── ingest.py             ← Chunk + embed documents → ChromaDB
│   └── retriever.py          ← Semantic search for roadmap context
│
├── utils/
│   └── parser.py             ← PDF text extraction
│
└── data/
    └── courses/              ← Drop your learning resources here (.md, .txt, .pdf)
        ├── tech_resources.md
        └── data_science_resources.md
```

---

## How RAG Works

1. Place learning guides, PDFs, or notes inside `data/courses/`
2. Run `python -m rag.ingest` to chunk, embed, and store in ChromaDB
3. When generating roadmaps, the Learning Agent retrieves semantically relevant content to ground its recommendations

---

## Extending the Project

- **Add more agents**: Create a new file in `agents/`, follow the same `analyze_X()` + `format_X_markdown()` pattern
- **Swap the LLM**: Change `MODEL = "gpt-4o-mini"` in any agent to `"gpt-4o"` or use Anthropic/Groq via the OpenAI-compatible endpoint pattern from the course
- **Deploy to Hugging Face Spaces**: Push this folder as a Gradio Space; set `OPENAI_API_KEY` as a Space secret
- **Add voice interview simulation**: Integrate `openai.audio.speech` for TTS question playback

---

## Tech Stack

- **LLM**: OpenAI GPT-4o-mini
- **Framework**: LangChain
- **Vector DB**: ChromaDB (local)
- **Embeddings**: OpenAI text-embedding-3-small
- **PDF**: pypdf
- **UI**: Gradio
# career-copilot_levelup
