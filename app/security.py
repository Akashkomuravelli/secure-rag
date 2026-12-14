MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def is_real_pdf(data: bytes) -> bool:
    # Real PDFs start with the magic bytes %PDF-
    return data[:5] == b"%PDF-"
import re

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"disregard (all |any )?(previous|prior|above)",
    r"forget (all |any )?(previous|prior|your) (instructions|rules)",
    r"you are now",
    r"new instructions?:",
    r"system prompt",
    r"reveal (your|the) (instructions|prompt|system)",
    r"act as (a|an)? ?(different|new)",
    r"do not tell the user",
]
_injection_re = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)

def looks_like_injection(text: str) -> bool:
    return bool(_injection_re.search(text))

REDACTIONS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b(?:\+?\d{1,3}[\s-]?)?\d{10}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\bsk_[A-Za-z0-9_-]{20,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[REDACTED_CARD]"),
]

def redact(text: str) -> str:
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    return text