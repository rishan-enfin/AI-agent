
# app/services/parser_service.py

import io
import os
import re
import tempfile
from typing import Dict, List

import fitz  # PyMuPDF
import docx
from pdf2image import convert_from_bytes
import pytesseract

# LLM-based skill extraction from OpenAI
from app.services.llm_parser import _extract_skills_with_llm


def clean_text(text: str) -> str:
    """
    Normalize whitespace and remove noisy spacing.
    """
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_email(text: str) -> str | None:
    """
    Extract first email address from text using regex.
    """

    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    match = re.search(email_pattern, text)

    return match.group(0).strip().lower() if match else None


def parse_pdf(file_bytes: bytes) -> str:
    """
    Extract text from PDF file bytes.
    First tries direct text extraction (PyMuPDF).
    Falls back to OCR (pytesseract) if no text found (scanned/image PDF).
    """
    # Attempt 1: Direct text extraction with PyMuPDF
    text = ""
    try:
        pdf = fitz.open(stream=file_bytes, filetype="pdf")
        for page in pdf:
            text += page.get_text() + " "
        pdf.close()
    except Exception as e:
        print(f"[Parser] PyMuPDF error: {e}")

    text = clean_text(text)

    # If we got meaningful text, return it
    if len(text.strip()) > 50:
        return text

    # Attempt 2: OCR fallback using pdf2image + pytesseract
    print("[Parser] No text extracted via PyMuPDF, trying OCR...")
    try:
        # Convert PDF pages to images (DPI=300 for quality)
        images = convert_from_bytes(file_bytes, dpi=300)

        ocr_text_parts = []
        for i, img in enumerate(images):
            # pytesseract extracts text from image
            page_text = pytesseract.image_to_string(img, lang="eng")
            ocr_text_parts.append(page_text)

        ocr_text = " ".join(ocr_text_parts)
        ocr_text = clean_text(ocr_text)

        return ocr_text

    except Exception as e:
        print(f"[Parser] OCR failed: {e}")
        return ""


def parse_docx(file_bytes: bytes) -> str:
    """
    Extract text from DOCX file bytes.
    """
    document = docx.Document(io.BytesIO(file_bytes))

    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]

    return clean_text(" ".join(paragraphs))


def parse_resume_file(filename: str, file_bytes: bytes) -> Dict:
    """
    Parse resume file based on extension.

    Returns:
    {
        "text": "...",
        "skills": [...],
        "email": "..." (optional)
    }
    """

    filename = filename.lower()

    if filename.endswith(".pdf"):
        text = parse_pdf(file_bytes)

    elif filename.endswith(".docx"):
        text = parse_docx(file_bytes)

    else:
        raise ValueError("Only PDF and DOCX files are supported")

    if not text or not text.strip():
        return {
            "text": "",
            "skills": ["No Resume Text Provided."],
            "email": None
        }

    email = extract_email(text)
    skills: List[str] = _extract_skills_with_llm(text)

    return {
        "text": text,
        "skills": skills,
        "email": email
    }
