# Document Metadata Mutation Checker

A full-stack tool that accepts a document file, extracts its embedded metadata,
and checks for patterns that may indicate post-creation editing or metadata
manipulation. Results are expressed as signals with severity and confidence
scores — not as proof of tampering.

---

## Tech Stack

| Layer     | Technology                                                 |
|-----------|------------------------------------------------------------|
| Backend   | Python 3.11+, FastAPI, Uvicorn                             |
| PDF       | pypdf (metadata + XMP + incremental-update detection)      |
| Image     | Pillow (EXIF extraction for JPG / PNG)                     |
| DOCX      | python-docx (core properties)                              |
| Frontend  | React 18, Vite, Tailwind CSS                               |

---

## Features

- **File upload** — drag-and-drop or file-browser, with client-side type and
  size validation (max 50 MB).
- **Metadata extraction** — PDF version, created/modified dates, author,
  creator, producer, title, subject, page count, encryption status,
  incremental-update detection, XMP presence, and XMP vs DocInfo date
  comparison. Bonus: EXIF for JPG/PNG and core properties for DOCX.
- **Rule-based mutation checks** — 15+ checks across four categories (see
  below).
- **Risk scoring** — weighted formula producing a 0–100 score mapped to
  Low / Medium / High.
- **Structured JSON report** — document name, file type, risk score,
  findings (title, severity, confidence, technical + plain-English
  explanations), recommended action, and disclaimer.
- **Downloadable JSON** — one-click export of the full report.
- **Simple / Technical toggle** — switch between plain-English and detailed
  technical explanations for every finding.

---

## Setup

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API is now available at `http://localhost:8000`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

> The Vite dev server proxies `/analyze` requests to `http://localhost:8000`
> automatically. No environment variables are needed in development.

---

## API

### `POST /analyze`

Upload a document and receive a metadata analysis report.

**Request** — `multipart/form-data` with a single `file` field.

**Supported extensions** — `.pdf`, `.jpg`, `.jpeg`, `.png`, `.docx`

**Response** — JSON report (see example below).

```json
{
  "document_name": "invoice_final.pdf",
  "file_type": "application/pdf",
  "metadata_risk_score": 64,
  "metadata_risk_level": "Medium",
  "summary": "...",
  "extracted_metadata": { ... },
  "findings": [
    {
      "title": "Modification date precedes creation date",
      "category": "date",
      "severity": "High",
      "confidence": 0.85,
      "explanation": "...",
      "simple_explanation": "..."
    }
  ],
  "recommended_action": "...",
  "disclaimer": "..."
}
```

---

## Metadata Fields Extracted

### PDF
`file_name`, `file_size`, `file_type`, `pdf_version`, `created_date`,
`modified_date`, `author`, `creator`, `producer`, `title`, `subject`,
`page_count`, `encrypted`, `incremental_updates`, `xmp_present`,
`xmp_date_mismatch`

### JPG / PNG (EXIF)
`file_name`, `file_size`, `file_type`, `width`, `height`, `created_date`,
`modified_date`, `camera_make`, `camera_model`, `software`, `has_gps`

### DOCX
`file_name`, `file_size`, `file_type`, `created_date`, `modified_date`,
`author`, `last_modified_by`, `title`, `subject`, `revision`

---

## Rules Implemented

### Date checks
| Rule | Severity | Confidence |
|------|----------|------------|
| Both created and modified dates absent | Medium | 0.70 |
| Created date missing, modified date present | Medium | 0.65 |
| Modified date precedes creation date (logically impossible) | High | 0.85 |
| Gap between dates > 2 years | Low | 0.40 |
| Gap between dates > 90 days | Medium | 0.55 |
| Gap between dates 1–90 days | Low | 0.45 |
| Created date in non-standard format | Low | 0.50 |
| Modified date in non-standard format | Low | 0.50 |

### Software / tool checks
| Rule | Severity | Confidence |
|------|----------|------------|
| Creator and producer reference different tool families | Low | 0.55 |
| Creator field references a known editing tool | Low | 0.50 |
| Producer field references a known editing tool | Low | 0.45 |
| Image EXIF Software field references an image-editing tool | Medium | 0.65 |
| DateTimeOriginal absent; only DateTime present (image) | Low | 0.45 |

### Missing metadata
| Rule | Severity | Confidence |
|------|----------|------------|
| Three or more fields absent simultaneously | Medium | 0.60 |
| Author and creator both absent | Low | 0.40 |
| Author only absent | Low | 0.35 |

### Structural
| Rule | Severity | Confidence |
|------|----------|------------|
| PDF is encrypted (limits analysis) | Low | 0.50 |
| Multiple `%%EOF` markers (incremental updates) | Medium | 0.65 |
| XMP dates differ from DocInfo dates | Medium | 0.60 |

---

## Scoring Logic

```
score = min(100, Σ(severity_weight × confidence) + cluster_bonus + high_bonus)
```

- **Severity weights** — Low: 10 · Medium: 25 · High: 45
- **Cluster bonus** — for each category with more than one finding,
  each additional finding adds +4 points (corroborating signals carry
  more weight than isolated ones).
- **High-severity bonus** — +6 if any finding is rated High.

| Score range | Risk level |
|-------------|------------|
| 0 – 30      | Low        |
| 31 – 65     | Medium     |
| 66 – 100    | High       |

**Design intent**

- A single weak signal (e.g. missing author) stays in Low territory (≤ 4).
- A single High-confidence High-severity signal (modified before created)
  reaches ~44 — Medium — appropriate because one metadata signal is not proof.
- Multiple corroborating signals from different categories push toward High.
- Use of common tools like Acrobat or Preview alone never triggers Medium or High.

---

## Limitations

- Metadata analysis produces signals, not verdicts. A document can have all
  fields present and still be tampered with; another can have missing fields
  due to a legitimate workflow.
- Encrypted PDFs cannot be fully analysed without the password.
- The incremental-update check is a heuristic (`%%EOF` count) and may produce
  false positives for digitally signed documents.
- XMP comparison is limited to the date fields exposed by pypdf's API.
- No cryptographic hash or digital-signature verification is performed.
- DOCX support does not inspect the internal XML revisions, only core
  properties.

---

## What I Would Improve With More Time

1. **Deeper XMP parsing** — compare all XMP fields against DocInfo, not
   just dates, using a dedicated XMP library (e.g. `xmpinspect`).
2. **PDF incremental-update diff** — extract and diff the objects added in
   each incremental section to identify what specifically changed.
3. **Digital signature verification** — check whether the document's
   signature covers all content (or was applied after modification).
4. **Hash comparison mode** — accept two versions of a file and diff their
   metadata side by side.
5. **Stricter file-type detection** — use `python-magic` for MIME sniffing
   instead of relying on extension + magic bytes alone.
6. **Rate limiting and auth** — add API key or session-based auth before
   any production deployment.
7. **Better PDF version coverage** — handle linearised ("fast web view")
   PDFs and XRef stream-based PDFs more robustly.
8. **CI/CD and automated tests** — unit tests for every rule and integration
   tests with crafted PDFs (known-good, known-tampered).
