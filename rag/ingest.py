"""
RAG Ingest
Chunks documents from the data/courses directory and stores them in ChromaDB.
"""

import os
import glob
from pathlib import Path
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv(override=True)

DB_NAME = str(Path(__file__).parent.parent / "vector_db")
COURSES_DIR = str(Path(__file__).parent.parent / "data" / "courses")

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")


def fetch_documents():
    """Load all .txt, .md and .pdf files from the courses directory."""
    documents = []

    # Load text/markdown files
    for pattern in ["**/*.txt", "**/*.md"]:
        for filepath in glob.glob(os.path.join(COURSES_DIR, pattern), recursive=True):
            try:
                loader = TextLoader(filepath, encoding="utf-8")
                docs = loader.load()
                for doc in docs:
                    doc.metadata["source_type"] = "course_material"
                documents.extend(docs)
            except Exception as e:
                print(f"Skipping {filepath}: {e}")

    # Load PDFs
    for filepath in glob.glob(os.path.join(COURSES_DIR, "**/*.pdf"), recursive=True):
        try:
            loader = PyPDFLoader(filepath)
            docs = loader.load()
            for doc in docs:
                doc.metadata["source_type"] = "pdf"
            documents.extend(docs)
        except Exception as e:
            print(f"Skipping {filepath}: {e}")

    return documents


def create_chunks(documents):
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    return splitter.split_documents(documents)


def create_vectorstore(chunks=None):
    """Create or load vectorstore. If chunks provided, (re)index them."""
    if chunks:
        if os.path.exists(DB_NAME):
            Chroma(persist_directory=DB_NAME, embedding_function=embeddings).delete_collection()
        vectorstore = Chroma.from_documents(
            documents=chunks, embedding=embeddings, persist_directory=DB_NAME
        )
        print(f"Indexed {len(chunks)} chunks into ChromaDB at {DB_NAME}")
        return vectorstore
    else:
        # Load existing
        return Chroma(persist_directory=DB_NAME, embedding_function=embeddings)


if __name__ == "__main__":
    docs = fetch_documents()
    if not docs:
        print("No documents found in data/courses/. Add .txt, .md, or .pdf files and re-run.")
    else:
        chunks = create_chunks(docs)
        create_vectorstore(chunks)
        print("Ingestion complete.")
