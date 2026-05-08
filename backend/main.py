"""
main.py — FastAPI application for the Document Metadata Mutation Checker.
"""

import os
import tempfile
from typing import Any, Dict

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from checker import check_docx_metadata, check_image_metadata, check_pdf_metadata
from extractor import extract_docx_metadata, extract_image_metadata, extract_pdf_metadata
from scorer import calculate_risk_score, get_recommended_action

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Document Metadata Mutation Checker",
    description="Upload a document and receive a metadata anomaly report.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ALLOWED_EXTENSIONS: Dict[str, str] = {
    ".pdf":  "application/pdf",
    ".jpg":  "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png":  "image/png",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

# Magic-byte signatures for supported types
MAGIC_BYTES: Dict[str, bytes] = {
    ".pdf":  b"%PDF",
    ".jpg":  b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png":  b"\x89PNG",
    ".docx": b"PK",           # ZIP-based format
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _validate_file(filename: str, content: bytes) -> str:
    """Validate extension and magic bytes. Returns the lowercase extension."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Supported types: {', '.join(ALLOWED_EXTENSIONS)}",
        )
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (maximum 50 MB).")

    magic = MAGIC_BYTES.get(ext, b"")
    if magic and not content.startswith(magic):
        raise HTTPException(
            status_code=400,
            detail="File content does not match the declared extension. Upload refused.",
        )
    return ext


def _build_report(filename: str, metadata: Dict[str, Any], findings: list) -> Dict[str, Any]:
    """Assemble the final JSON report."""
    score, level, summary = calculate_risk_score(findings)
    action = get_recommended_action(level, findings)

    # Strip internal/raw fields from the user-facing metadata snapshot
    excluded = {"raw_info", "raw_exif", "xmp_metadata", "extraction_error"}
    clean_meta = {k: v for k, v in metadata.items() if k not in excluded}

    return {
        "document_name":        filename,
        "file_type":            metadata.get("file_type", "unknown"),
        "metadata_risk_score":  score,
        "metadata_risk_level":  level,
        "summary":              summary,
        "extracted_metadata":   clean_meta,
        "findings":             findings,
        "recommended_action":   action,
        "disclaimer": (
            "This report is based on automated metadata analysis only. "
            "Metadata inconsistencies do not constitute proof of document tampering. "
            "All findings should be considered alongside additional context and evidence."
        ),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def root() -> Dict[str, str]:
    return {"status": "ok", "service": "Document Metadata Mutation Checker", "version": "1.0.0"}


@app.post("/analyze", tags=["Analysis"])
async def analyze_document(file: UploadFile = File(...)) -> JSONResponse:
    """
    Upload a document file (PDF, JPG, PNG, DOCX) and receive a metadata
    analysis report with mutation risk scoring.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    content = await file.read()
    ext = _validate_file(file.filename, content)

    # Write to a temporary file for library processing
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        if ext == ".pdf":
            metadata = extract_pdf_metadata(tmp_path)
            findings = check_pdf_metadata(metadata)
        elif ext in (".jpg", ".jpeg", ".png"):
            metadata = extract_image_metadata(tmp_path)
            findings = check_image_metadata(metadata)
        elif ext == ".docx":
            metadata = extract_docx_metadata(tmp_path)
            findings = check_docx_metadata(metadata)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type.")

        report = _build_report(file.filename, metadata, findings)
        return JSONResponse(content=report)

    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
