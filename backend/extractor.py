"""
extractor.py — Metadata extraction for PDF, JPG/PNG, and DOCX files.
"""

import os
import re
from datetime import datetime
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_pdf_date(date_str: str) -> Optional[str]:
    """
    Parse a PDF date string (D:YYYYMMDDHHmmSSOHH'mm') into ISO-8601.
    Returns the raw string if parsing fails.
    """
    if not date_str or str(date_str).strip() in ("None", "", "null"):
        return None

    s = str(date_str).strip()
    if s.startswith("D:"):
        s = s[2:]

    # Strip surrounding quotes / apostrophes
    s = s.replace("'", "").replace('"', "")

    # Extract the numeric date/time portion (up to 14 digits)
    m = re.match(r"^(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?", s)
    if not m:
        return s  # Return as-is; checker will flag as unusual

    parts = [g for g in m.groups() if g is not None]
    year   = int(parts[0]) if len(parts) > 0 else 1970
    month  = int(parts[1]) if len(parts) > 1 else 1
    day    = int(parts[2]) if len(parts) > 2 else 1
    hour   = int(parts[3]) if len(parts) > 3 else 0
    minute = int(parts[4]) if len(parts) > 4 else 0
    second = int(parts[5]) if len(parts) > 5 else 0

    try:
        dt = datetime(year, month, day, hour, minute, second)
        return dt.isoformat()
    except ValueError:
        return s


def _normalise_str(value: Any) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    # pypdf sometimes returns b'...' byte-string representations
    if s.startswith("b'") and s.endswith("'"):
        s = s[2:-1]
    return s


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def extract_pdf_metadata(file_path: str) -> Dict[str, Any]:
    """Extract metadata from a PDF file using pypdf."""
    metadata: Dict[str, Any] = {
        "file_name":       os.path.basename(file_path),
        "file_size":       os.path.getsize(file_path),
        "file_type":       "application/pdf",
        "pdf_version":     None,
        "created_date":    None,
        "modified_date":   None,
        "author":          None,
        "creator":         None,
        "producer":        None,
        "title":           None,
        "subject":         None,
        "page_count":      None,
        "encrypted":       False,
        "incremental_updates": False,
        "xmp_present":     False,
        "xmp_date_mismatch": False,
        "raw_info":        {},
    }

    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(file_path)
        metadata["encrypted"] = reader.is_encrypted

        # Try to decrypt with an empty password if encrypted
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                return metadata  # Cannot read further without password

        metadata["page_count"] = len(reader.pages)

        # PDF version from file header
        with open(file_path, "rb") as fh:
            header = fh.read(16).decode("latin-1", errors="ignore")
            if header.startswith("%PDF-"):
                metadata["pdf_version"] = header[5:8].strip()

        # Incremental updates: more than one %%EOF marker
        with open(file_path, "rb") as fh:
            raw_bytes = fh.read()
        metadata["incremental_updates"] = raw_bytes.count(b"%%EOF") > 1

        # DocInfo metadata
        info = reader.metadata
        if info:
            raw: Dict[str, str] = {}
            for key in info:
                try:
                    raw[str(key)] = str(info[key])
                except Exception:
                    pass
            metadata["raw_info"] = raw

            # Dates: try the typed pypdf API first, fall back to string parsing
            try:
                cd = info.creation_date
                metadata["created_date"] = cd.isoformat() if cd else None
            except Exception:
                raw_cd = info.get("/CreationDate")
                metadata["created_date"] = _parse_pdf_date(str(raw_cd)) if raw_cd else None

            try:
                md = info.modification_date
                metadata["modified_date"] = md.isoformat() if md else None
            except Exception:
                raw_md = info.get("/ModDate")
                metadata["modified_date"] = _parse_pdf_date(str(raw_md)) if raw_md else None

            metadata["author"]   = _normalise_str(info.get("/Author"))
            metadata["creator"]  = _normalise_str(info.get("/Creator"))
            metadata["producer"] = _normalise_str(info.get("/Producer"))
            metadata["title"]    = _normalise_str(info.get("/Title"))
            metadata["subject"]  = _normalise_str(info.get("/Subject"))

        # XMP metadata
        try:
            xmp = reader.xmp_metadata
            if xmp:
                metadata["xmp_present"] = True
                # Compare XMP dates with DocInfo dates (simple heuristic)
                xmp_cd = getattr(xmp, "xmp_create_date", None)
                xmp_md = getattr(xmp, "xmp_modify_date", None)

                doc_cd = metadata.get("created_date")
                doc_md = metadata.get("modified_date")

                if xmp_cd and doc_cd:
                    try:
                        xmp_cd_str = xmp_cd.isoformat()[:16] if hasattr(xmp_cd, "isoformat") else str(xmp_cd)[:16]
                        if xmp_cd_str[:10] != doc_cd[:10]:
                            metadata["xmp_date_mismatch"] = True
                    except Exception:
                        pass

                if not metadata["xmp_date_mismatch"] and xmp_md and doc_md:
                    try:
                        xmp_md_str = xmp_md.isoformat()[:16] if hasattr(xmp_md, "isoformat") else str(xmp_md)[:16]
                        if xmp_md_str[:10] != doc_md[:10]:
                            metadata["xmp_date_mismatch"] = True
                    except Exception:
                        pass
        except Exception:
            pass

    except Exception as exc:
        metadata["extraction_error"] = str(exc)

    return metadata


# ---------------------------------------------------------------------------
# Image (JPG / PNG)
# ---------------------------------------------------------------------------

def extract_image_metadata(file_path: str) -> Dict[str, Any]:
    """Extract EXIF metadata from JPEG or PNG files using Pillow."""
    ext = os.path.splitext(file_path)[1].lower()
    metadata: Dict[str, Any] = {
        "file_name":    os.path.basename(file_path),
        "file_size":    os.path.getsize(file_path),
        "file_type":    "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png",
        "created_date": None,
        "modified_date": None,
        "width":        None,
        "height":       None,
        "camera_make":  None,
        "camera_model": None,
        "software":     None,
        "has_gps":      False,
        "raw_exif":     {},
    }

    try:
        from PIL import Image  # type: ignore
        from PIL.ExifTags import TAGS  # type: ignore

        with Image.open(file_path) as img:
            metadata["width"]  = img.width
            metadata["height"] = img.height

            exif_data = img._getexif() if hasattr(img, "_getexif") else None
            if exif_data:
                raw: Dict[str, str] = {}
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, str(tag_id))
                    try:
                        if not isinstance(value, bytes):
                            raw[str(tag_name)] = str(value)
                    except Exception:
                        pass
                metadata["raw_exif"]      = raw
                metadata["software"]      = raw.get("Software", "") or ""
                metadata["camera_make"]   = raw.get("Make", "") or ""
                metadata["camera_model"]  = raw.get("Model", "") or ""
                metadata["created_date"]  = (
                    raw.get("DateTimeOriginal") or raw.get("DateTime") or None
                )
                metadata["modified_date"] = raw.get("DateTime") or None
                metadata["has_gps"]       = "GPSInfo" in raw or any(
                    "GPS" in k for k in raw
                )

    except Exception as exc:
        metadata["extraction_error"] = str(exc)

    return metadata


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------

def extract_docx_metadata(file_path: str) -> Dict[str, Any]:
    """Extract core properties from a DOCX file using python-docx."""
    metadata: Dict[str, Any] = {
        "file_name":        os.path.basename(file_path),
        "file_size":        os.path.getsize(file_path),
        "file_type":        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "created_date":     None,
        "modified_date":    None,
        "author":           None,
        "last_modified_by": None,
        "title":            None,
        "subject":          None,
        "revision":         None,
        "raw_info":         {},
    }

    try:
        from docx import Document  # type: ignore

        doc   = Document(file_path)
        props = doc.core_properties

        metadata["author"]           = props.author or ""
        metadata["last_modified_by"] = props.last_modified_by or ""
        metadata["title"]            = props.title or ""
        metadata["subject"]          = props.subject or ""
        metadata["revision"]         = str(props.revision) if props.revision else None

        if props.created:
            metadata["created_date"]  = props.created.isoformat()
        if props.modified:
            metadata["modified_date"] = props.modified.isoformat()

        metadata["raw_info"] = {
            "author":           metadata["author"],
            "last_modified_by": metadata["last_modified_by"],
            "title":            metadata["title"],
            "subject":          metadata["subject"],
            "revision":         metadata["revision"],
            "created":          metadata["created_date"],
            "modified":         metadata["modified_date"],
        }

    except Exception as exc:
        metadata["extraction_error"] = str(exc)

    return metadata
