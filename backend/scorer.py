"""
scorer.py — Risk scoring logic for metadata mutation findings.

Scoring formula
---------------
Each finding contributes:
    points = SEVERITY_WEIGHT[severity] * confidence

Severity weights:
    Low    →  10
    Medium →  25
    High   →  45

Additional adjustments:
    - Cluster bonus: if 2+ findings share the same category, each extra
      finding in that cluster adds +4 points (signals that reinforce each
      other carry more weight).
    - High-severity presence bonus: +6 if any finding is rated High.

The raw total is capped at 100.

Risk levels:
    0 – 30  → Low
    31 – 65 → Medium
    66 – 100→ High

Design rationale
----------------
- A single weak signal (e.g. missing author alone) stays in Low territory.
- A single High-confidence High-severity signal (e.g. modified_dt < created_dt)
  reaches ~44 points — Medium — which is appropriate: it's suspicious but
  a single metadata signal is not proof.
- Multiple corroborating signals from different categories push the score
  toward High, reflecting that a cluster of anomalies is more meaningful
  than any one anomaly in isolation.
"""

from typing import Any, Dict, List, Tuple

SEVERITY_WEIGHTS: Dict[str, float] = {
    "Low":    10.0,
    "Medium": 25.0,
    "High":   45.0,
}

RISK_THRESHOLDS = [
    (30,  "Low"),
    (65,  "Medium"),
    (100, "High"),
]


def calculate_risk_score(
    findings: List[Dict[str, Any]]
) -> Tuple[int, str, str]:
    """
    Calculate the overall risk score, level, and a summary sentence.

    Returns
    -------
    (score: int, level: str, summary: str)
    """
    if not findings:
        return (
            0,
            "Low",
            "No suspicious metadata patterns were detected. "
            "The document metadata appears consistent with its stated origin.",
        )

    # Base score
    raw_score: float = 0.0
    for finding in findings:
        severity   = finding.get("severity", "Low")
        confidence = float(finding.get("confidence", 0.5))
        weight     = SEVERITY_WEIGHTS.get(severity, 10.0)
        raw_score += weight * confidence

    # Cluster bonus: extra signals in the same category reinforce each other
    category_counts: Dict[str, int] = {}
    for finding in findings:
        cat = finding.get("category", "other")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    cluster_bonus: float = sum(
        (count - 1) * 4.0
        for count in category_counts.values()
        if count > 1
    )

    # High-severity presence bonus
    has_high = any(f.get("severity") == "High" for f in findings)
    high_bonus: float = 6.0 if has_high else 0.0

    final_score = min(100, int(round(raw_score + cluster_bonus + high_bonus)))

    # Determine level
    level = "High"
    for threshold, label in RISK_THRESHOLDS:
        if final_score <= threshold:
            level = label
            break

    # Summary text
    if level == "Low":
        summary = (
            "The document metadata shows minor anomalies that are consistent with "
            "normal document handling practices. No strong indicators of post-creation "
            "modification were identified."
        )
    elif level == "Medium":
        summary = (
            "The document contains metadata patterns that may indicate post-creation "
            "modification or processing. These signals should be reviewed in context, "
            "but they do not confirm tampering."
        )
    else:
        summary = (
            "Multiple metadata indicators suggest possible post-creation editing or "
            "manipulation. This document should be reviewed carefully alongside additional "
            "evidence before being treated as authoritative."
        )

    return final_score, level, summary


def get_recommended_action(
    risk_level: str, findings: List[Dict[str, Any]]
) -> str:
    """Return a plain-language recommended action based on risk level."""
    has_high = any(f.get("severity") == "High" for f in findings)

    if risk_level == "Low":
        return (
            "No immediate action is required. The document metadata is consistent "
            "with normal creation and handling practices."
        )
    elif risk_level == "Medium":
        if has_high:
            return (
                "Review the flagged metadata fields manually. If this document is "
                "part of a sensitive or high-value process, consider requesting the "
                "original file or verifying its provenance through independent means."
            )
        return (
            "Review the document manually if it is part of a sensitive workflow. "
            "The findings noted are relatively common and do not require escalation "
            "on their own, but context matters."
        )
    else:  # High
        return (
            "Do not rely solely on this document without additional verification. "
            "Consult the original source or request supporting documentation. "
            "This document should be treated with caution until reviewed by a "
            "qualified person with access to the full context."
        )
