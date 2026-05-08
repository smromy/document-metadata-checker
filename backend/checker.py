"""
checker.py — Rule-based metadata mutation checks for PDF, image, and DOCX files.

Each check returns a finding dict:
{
    "title":              str,
    "category":           str,   # "date" | "software" | "missing_metadata" | "structural"
    "severity":           str,   # "Low" | "Medium" | "High"
    "confidence":         float, # 0.0 – 1.0
    "explanation":        str,   # Technical explanation
    "simple_explanation": str,   # Plain-language explanation
}

Important: findings are signals, not proof. Wording must remain measured.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Known post-creation / editing tool keywords
# ---------------------------------------------------------------------------

EDITING_TOOLS = [
    "preview", "acrobat", "photoshop", "illustrator", "canva",
    "online pdf", "pdf editor", "nitro", "foxit", "smallpdf",
    "ilovepdf", "pdf24", "libreoffice", "openoffice", "inkscape",
    "gimp", "wps", "pdfcreator", "pdf-xchange", "sejda",
    "pdfescape", "pdffiller", "scanner", "scansnap",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _parse_iso(date_str: Optional[str]) -> Optional[datetime]:
    if not date_str:
        return None
    try:
        return _to_naive_utc(datetime.fromisoformat(date_str.replace("Z", "+00:00")))
    except (ValueError, TypeError):
        return None


def _contains_editing_tool(text: str) -> Optional[str]:
    """Return the first matched editing-tool keyword, or None."""
    lower = text.lower()
    for tool in EDITING_TOOLS:
        if tool in lower:
            return tool
    return None


# ---------------------------------------------------------------------------
# PDF checks
# ---------------------------------------------------------------------------

def check_pdf_metadata(metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []

    created_raw  = metadata.get("created_date")
    modified_raw = metadata.get("modified_date")
    creator      = (metadata.get("creator")  or "").strip()
    producer     = (metadata.get("producer") or "").strip()
    author       = (metadata.get("author")   or "").strip()
    title        = (metadata.get("title")    or "").strip()

    created_dt  = _parse_iso(created_raw)
    modified_dt = _parse_iso(modified_raw)

    # ------------------------------------------------------------------ #
    # DATE CHECKS
    # ------------------------------------------------------------------ #

    if not created_raw and not modified_raw:
        findings.append({
            "title": "No date metadata found",
            "category": "date",
            "severity": "Medium",
            "confidence": 0.70,
            "explanation": (
                "Both the creation date and modification date are absent. "
                "Most document-creation tools embed at least one timestamp automatically. "
                "The complete absence of date metadata may indicate that the document "
                "was processed by a tool that strips metadata, or that it was generated "
                "by a non-standard workflow."
            ),
            "simple_explanation": "The document has no timestamps, which is unusual for most PDF tools.",
        })

    elif not created_raw and modified_raw:
        findings.append({
            "title": "Creation date missing; modification date present",
            "category": "date",
            "severity": "Medium",
            "confidence": 0.65,
            "explanation": (
                "A modification date exists without a corresponding creation date. "
                "This can occur when metadata is partially overwritten during re-export "
                "or conversion, or when a tool only writes the modification date. "
                "It may also indicate selective metadata editing."
            ),
            "simple_explanation": "The document records a last-modified date but not when it was originally created.",
        })

    elif created_dt and modified_dt:
        diff_days = (modified_dt - created_dt).days

        if modified_dt < created_dt:
            findings.append({
                "title": "Modification date precedes creation date",
                "category": "date",
                "severity": "High",
                "confidence": 0.85,
                "explanation": (
                    "The recorded modification date is earlier than the creation date, "
                    "which is logically impossible under normal circumstances. "
                    "This pattern is a strong indicator that one or both date fields "
                    "may have been manually altered, or that the document underwent a "
                    "conversion process that incorrectly assigned timestamps."
                ),
                "simple_explanation": "The document appears to have been changed before it was created — this is a red flag.",
            })

        elif diff_days > 730:  # > 2 years
            findings.append({
                "title": f"Creation and modification dates are far apart (~{diff_days} days)",
                "category": "date",
                "severity": "Low",
                "confidence": 0.40,
                "explanation": (
                    f"The document was modified approximately {diff_days} days after its creation date. "
                    "While this can occur in legitimate long-term document workflows, "
                    "a very large gap may also be worth noting if the document is "
                    "expected to be recently created."
                ),
                "simple_explanation": f"The document was last modified about {diff_days // 365} year(s) after it was created.",
            })

        elif diff_days > 90:
            findings.append({
                "title": f"Document modified significantly after creation (~{diff_days} days)",
                "category": "date",
                "severity": "Medium",
                "confidence": 0.55,
                "explanation": (
                    f"The modification date is {diff_days} days after the creation date. "
                    "This may reflect normal document revision activity, but in contexts "
                    "where a document is expected to be unaltered since creation, "
                    "this gap may warrant closer review."
                ),
                "simple_explanation": f"The document was last edited {diff_days} days after it was originally created.",
            })

        elif diff_days > 1:
            findings.append({
                "title": "Document shows evidence of post-creation modification",
                "category": "date",
                "severity": "Low",
                "confidence": 0.45,
                "explanation": (
                    f"The modification date is {diff_days} day(s) after the creation date. "
                    "This is common and expected for most documents that have been "
                    "reviewed or edited. It is noted here for completeness."
                ),
                "simple_explanation": f"The document was last edited {diff_days} day(s) after creation.",
            })

    # Invalid date format — flag only if raw strings exist but couldn't parse
    if created_raw and not created_dt:
        findings.append({
            "title": "Creation date format appears non-standard",
            "category": "date",
            "severity": "Low",
            "confidence": 0.50,
            "explanation": (
                f"The creation date field contains '{created_raw}', which does not "
                "match the standard PDF date format (D:YYYYMMDDHHmmSS). "
                "This may indicate manual editing of the metadata or an unusual document generator."
            ),
            "simple_explanation": "The document's creation date is in an unusual or unrecognised format.",
        })

    if modified_raw and not modified_dt:
        findings.append({
            "title": "Modification date format appears non-standard",
            "category": "date",
            "severity": "Low",
            "confidence": 0.50,
            "explanation": (
                f"The modification date field contains '{modified_raw}', which does not "
                "match the standard PDF date format. This may indicate metadata editing "
                "or a non-conformant PDF generator."
            ),
            "simple_explanation": "The document's modification date is in an unusual or unrecognised format.",
        })

    # ------------------------------------------------------------------ #
    # SOFTWARE / TOOL CHECKS
    # ------------------------------------------------------------------ #

    creator_tool  = _contains_editing_tool(creator)
    producer_tool = _contains_editing_tool(producer)

    # Creator–producer mismatch
    if creator and producer:
        creator_base  = creator.lower().split()[0] if creator else ""
        producer_base = producer.lower().split()[0] if producer else ""
        if creator_base != producer_base and creator.lower() != producer.lower():
            findings.append({
                "title": "Creator and producer software differ",
                "category": "software",
                "severity": "Low",
                "confidence": 0.55,
                "explanation": (
                    f"The document creator is listed as '{creator}' but the producer "
                    f"is listed as '{producer}'. This is common when a document is "
                    "created in one application and exported or printed to PDF via another, "
                    "but it may also indicate that the document was processed after its "
                    "initial creation."
                ),
                "simple_explanation": f"The document was made with '{creator}' but exported through '{producer}'.",
            })

    if creator_tool:
        findings.append({
            "title": "Creator field references a known editing or conversion tool",
            "category": "software",
            "severity": "Low",
            "confidence": 0.50,
            "explanation": (
                f"The creator field references '{creator_tool}', which is commonly "
                "associated with post-creation editing or PDF conversion. "
                "This alone does not indicate tampering and is frequently seen in "
                "legitimate workflows."
            ),
            "simple_explanation": f"The document was created or processed using '{creator_tool}', a known editing tool.",
        })

    if producer_tool and not creator_tool:
        findings.append({
            "title": "Producer field references a known PDF conversion or editing tool",
            "category": "software",
            "severity": "Low",
            "confidence": 0.45,
            "explanation": (
                f"The producer field references '{producer_tool}'. This tool is often "
                "used to convert, merge, or re-export PDFs. It is a common signal in "
                "documents that have been processed after initial creation, "
                "but not on its own an indicator of tampering."
            ),
            "simple_explanation": f"The document was processed through '{producer_tool}' during its production.",
        })

    # ------------------------------------------------------------------ #
    # MISSING METADATA CHECKS
    # ------------------------------------------------------------------ #

    missing: List[str] = []
    if not author:   missing.append("author")
    if not title:    missing.append("title")
    if not creator:  missing.append("creator")
    if not producer: missing.append("producer")

    if len(missing) >= 3:
        findings.append({
            "title": "Multiple metadata fields are absent",
            "category": "missing_metadata",
            "severity": "Medium",
            "confidence": 0.60,
            "explanation": (
                f"The following metadata fields are empty or missing: {', '.join(missing)}. "
                "When several fields are absent simultaneously, it may suggest that metadata "
                "was deliberately removed, or that the document was produced by an automated "
                "or non-standard tool that does not populate these fields."
            ),
            "simple_explanation": f"Several document properties are missing: {', '.join(missing)}.",
        })
    elif "author" in missing and "creator" in missing:
        findings.append({
            "title": "Author and creator information are both missing",
            "category": "missing_metadata",
            "severity": "Low",
            "confidence": 0.40,
            "explanation": (
                "Both the author and creator fields are empty. This can occur naturally "
                "depending on the software used, but combined with other metadata signals, "
                "it may indicate that identifying information was removed."
            ),
            "simple_explanation": "No author or creator is recorded in this document.",
        })
    elif "author" in missing:
        findings.append({
            "title": "Author field is empty",
            "category": "missing_metadata",
            "severity": "Low",
            "confidence": 0.35,
            "explanation": (
                "The author field is empty. This happens naturally with many PDF generation "
                "tools and should not be treated as a significant signal on its own."
            ),
            "simple_explanation": "No author name is listed in the document properties.",
        })

    # ------------------------------------------------------------------ #
    # STRUCTURAL CHECKS
    # ------------------------------------------------------------------ #

    if metadata.get("encrypted"):
        findings.append({
            "title": "Document is encrypted or password-protected",
            "category": "structural",
            "severity": "Low",
            "confidence": 0.50,
            "explanation": (
                "The PDF is encrypted, which prevents complete metadata extraction. "
                "Encryption is a normal security feature, but it limits the ability "
                "to verify document integrity through this tool."
            ),
            "simple_explanation": "This document is password-protected; not all properties could be checked.",
        })

    if metadata.get("incremental_updates"):
        findings.append({
            "title": "PDF contains incremental update sections",
            "category": "structural",
            "severity": "Medium",
            "confidence": 0.65,
            "explanation": (
                "Multiple end-of-file (%%EOF) markers were detected, indicating the PDF "
                "has undergone incremental updates. This is normal for digitally signed "
                "or annotated documents, but it can also occur when content or metadata "
                "has been appended to the original file."
            ),
            "simple_explanation": "This document has been updated or modified after its original creation.",
        })

    if metadata.get("xmp_date_mismatch"):
        findings.append({
            "title": "XMP metadata dates differ from document info dates",
            "category": "structural",
            "severity": "Medium",
            "confidence": 0.60,
            "explanation": (
                "The document contains two metadata layers — XMP and standard document info — "
                "and their date fields do not appear to match. This inconsistency can occur "
                "when only one metadata layer is updated during editing or conversion, "
                "which may indicate post-creation processing."
            ),
            "simple_explanation": "The document has two sets of metadata that record different dates.",
        })

    return findings


# ---------------------------------------------------------------------------
# Image checks
# ---------------------------------------------------------------------------

def check_image_metadata(metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []

    software  = (metadata.get("software") or "").strip()
    raw_exif  = metadata.get("raw_exif") or {}

    if not raw_exif:
        findings.append({
            "title": "No EXIF metadata found",
            "category": "missing_metadata",
            "severity": "Medium",
            "confidence": 0.60,
            "explanation": (
                "The image contains no EXIF metadata. EXIF data is typically embedded "
                "by cameras and many photo-editing applications. Its complete absence may "
                "indicate the image was edited and re-saved by software that strips metadata."
            ),
            "simple_explanation": "This image has no embedded camera or creation information.",
        })
    else:
        if software:
            tool = _contains_editing_tool(software)
            if tool:
                findings.append({
                    "title": "Image-editing software detected in EXIF",
                    "category": "software",
                    "severity": "Medium",
                    "confidence": 0.65,
                    "explanation": (
                        f"The EXIF Software field references '{software}', which is "
                        "commonly associated with image editing. The original image may "
                        "have been processed or altered after capture."
                    ),
                    "simple_explanation": f"This image was processed using '{software}', an image-editing tool.",
                })

        if "DateTimeOriginal" not in raw_exif and "DateTime" in raw_exif:
            findings.append({
                "title": "Original capture date is absent; only a general DateTime is present",
                "category": "date",
                "severity": "Low",
                "confidence": 0.45,
                "explanation": (
                    "The EXIF DateTimeOriginal field (which records the capture moment) "
                    "is missing, but a general DateTime exists. This can happen when an "
                    "image is re-saved by editing software that does not preserve the "
                    "original capture timestamp."
                ),
                "simple_explanation": "The original photo timestamp was not preserved; only a general date remains.",
            })

    return findings


# ---------------------------------------------------------------------------
# DOCX checks
# ---------------------------------------------------------------------------

def check_docx_metadata(metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []

    created_dt  = _parse_iso(metadata.get("created_date"))
    modified_dt = _parse_iso(metadata.get("modified_date"))
    author      = (metadata.get("author")           or "").strip()
    last_by     = (metadata.get("last_modified_by") or "").strip()
    revision    = metadata.get("revision")

    if created_dt and modified_dt:
        diff_days = (modified_dt - created_dt).days

        if modified_dt < created_dt:
            findings.append({
                "title": "Modification date precedes creation date",
                "category": "date",
                "severity": "High",
                "confidence": 0.85,
                "explanation": (
                    "The document's modification timestamp is earlier than its creation timestamp. "
                    "This is logically impossible under normal circumstances and suggests that "
                    "one or both timestamp fields may have been altered."
                ),
                "simple_explanation": "The document appears to have been changed before it was created.",
            })
        elif diff_days > 90:
            findings.append({
                "title": f"Document modified significantly after creation (~{diff_days} days)",
                "category": "date",
                "severity": "Medium",
                "confidence": 0.50,
                "explanation": (
                    f"The modification date is {diff_days} days after the creation date. "
                    "This may reflect normal revision activity or indicate that the document "
                    "was edited well after its original creation."
                ),
                "simple_explanation": f"This document was last edited about {diff_days} days after it was created.",
            })

    if author and last_by and author.lower() != last_by.lower():
        findings.append({
            "title": "Document last modified by a different user than the original author",
            "category": "software",
            "severity": "Low",
            "confidence": 0.50,
            "explanation": (
                f"The document was originally authored by '{author}' but was last modified "
                f"by '{last_by}'. This is common in collaborative workflows and does not "
                "by itself indicate tampering."
            ),
            "simple_explanation": f"'{last_by}' made the last edits, not the original author '{author}'.",
        })

    if not author:
        findings.append({
            "title": "Author field is empty",
            "category": "missing_metadata",
            "severity": "Low",
            "confidence": 0.35,
            "explanation": "No author is recorded in the document properties.",
            "simple_explanation": "No author name is listed in the document properties.",
        })

    if revision:
        try:
            rev_num = int(revision)
            if rev_num > 30:
                findings.append({
                    "title": f"High document revision count ({rev_num})",
                    "category": "structural",
                    "severity": "Low",
                    "confidence": 0.40,
                    "explanation": (
                        f"The document has been saved and revised {rev_num} times. "
                        "A high revision count may indicate extensive editing, though "
                        "it is also normal for heavily worked documents."
                    ),
                    "simple_explanation": f"This document has been saved {rev_num} times.",
                })
        except (ValueError, TypeError):
            pass

    return findings
