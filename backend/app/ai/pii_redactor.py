"""PII detection and redaction for Hindi, Hinglish, and English grievance text."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class RedactionResult:
    redacted_text: str
    redacted_count: int
    detected_categories: List[str] = field(default_factory=list)


class PIIRedactor:
    """Deterministic privacy scrubber removing citizen identifiers prior to storage/analytics."""

    _AADHAAR_RE = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")
    _PHONE_RE = re.compile(r"(?<!\d)(?:\+91[-\s]?|0)?[6-9]\d{9}(?!\d)")
    _EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
    _HOUSE_EN_RE = re.compile(
        r"\b(?:H\.?\s*No\.?|House\s*No\.?|Plot\s*No\.?|Flat\s*No\.?)\s*[:#-]?\s*[A-Za-z0-9/-]{1,16}\b",
        re.IGNORECASE,
    )
    _HOUSE_HI_RE = re.compile(
        r"(?:मकान\s*(?:नंबर|नं\.?|क्रमांक)|घर\s*नं\.?|गली\s*(?:नंबर|नं\.?))\s*[:#-]?\s*[0-9A-Za-z/-]{1,16}"
    )
    _NAME_EN_RE = re.compile(
        r"(?:\b(?:my name is|applicant|complainant|name|s/o|w/o|d/o|c/o|shri|smt|mr\.?|mrs\.?|ms\.?)\s*[:\-]?\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})",
        re.IGNORECASE,
    )
    _NAME_HI_RE = re.compile(
        r"(?:मेरा\s+नाम|शिकायतकर्ता\s+का\s+नाम|नाम\s*[:\-]|श्री|श्रीमती)\s+([^\s,।]{2,20}(?:\s+[^\s,।]{2,20})?)"
    )

    def redact(self, text: str | None) -> RedactionResult:
        """Scrub PII fields from free text and count redacted entities."""
        if not text:
            return RedactionResult(redacted_text="", redacted_count=0, detected_categories=[])

        working = text
        total_count = 0
        categories: List[str] = []

        patterns: List[Tuple[str, re.Pattern[str], str]] = [
            ("aadhaar", self._AADHAAR_RE, "[REDACTED_AADHAAR]"),
            ("phone", self._PHONE_RE, "[REDACTED_PHONE]"),
            ("email", self._EMAIL_RE, "[REDACTED_EMAIL]"),
            ("address", self._HOUSE_EN_RE, "[REDACTED_ADDRESS]"),
            ("address_hi", self._HOUSE_HI_RE, "[REDACTED_ADDRESS]"),
        ]

        for label, pattern, replacement in patterns:
            working, count = pattern.subn(replacement, working)
            if count > 0:
                total_count += count
                categories.append(label)

        def _replace_en_name(match: re.Match[str]) -> str:
            nonlocal total_count
            total_count += 1
            if "name" not in categories:
                categories.append("name")
            full = match.group(0)
            captured = match.group(1)
            return full.replace(captured, "[REDACTED_NAME]")

        def _replace_hi_name(match: re.Match[str]) -> str:
            nonlocal total_count
            total_count += 1
            if "name_hi" not in categories:
                categories.append("name_hi")
            full = match.group(0)
            captured = match.group(1)
            return full.replace(captured, "[REDACTED_NAME]")

        working = self._NAME_EN_RE.sub(_replace_en_name, working)
        working = self._NAME_HI_RE.sub(_replace_hi_name, working)

        return RedactionResult(
            redacted_text=working.strip(),
            redacted_count=total_count,
            detected_categories=categories,
        )
