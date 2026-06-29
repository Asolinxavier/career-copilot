"""
RAG Retriever
Fetches relevant context from the ChromaDB vector store.
Falls back gracefully if no vector store exists yet.
"""

import os
from pathlib import Path
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv(override=True)

DB_NAME = str(Path(__file__).parent.parent / "vector_db")
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

_vectorstore = None


def _load_vectorstore():
    global _vectorstore
    if _vectorstore is None and os.path.exists(DB_NAME):
        try:
            _vectorstore = Chroma(persist_directory=DB_NAME, embedding_function=embeddings)
        except Exception:
            _vectorstore = None
    return _vectorstore


def get_rag_context(query: str, k: int = 5) -> str:
    """
    Retrieve relevant context for the query.
    Returns empty string if no vector store is available.
    """
    vs = _load_vectorstore()
    if vs is None:
        return ""
    try:
        docs = vs.similarity_search(query, k=k)
        return "\n\n".join(doc.page_content for doc in docs)
    except Exception:
        return ""
