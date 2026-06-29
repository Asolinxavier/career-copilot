"""
Parser Utility
Extracts text from uploaded PDF resumes.
"""

from pypdf import PdfReader
import tempfile
import os


def extract_text_from_pdf(file_path: str) -> str:
    """Extract all text from a PDF file."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip()
    except Exception as e:
        raise ValueError(f"Could not read PDF: {e}")


def extract_text_from_bytes(file_bytes: bytes, suffix: str = ".pdf") -> str:
    """Extract text from PDF bytes (useful for Gradio file uploads)."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        return extract_text_from_pdf(tmp_path)
    finally:
        os.unlink(tmp_path)
