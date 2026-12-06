"""Tool allowlist, untrusted-content wrapping and output filtering."""
from __future__ import annotations

import re
import uuid

ALLOWED_BINDINGS = {
    "course.search",
    "order.lookup",
    "cohort.progress",
    "refund.eligibility",
    "refund.create",
    "ticket.create",
    "handoff.create",
    "answer.compose",
}

_SECRET_PATTERNS = [
    re.compile(r"(?i)sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{8,}"),
    re.compile(r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*\S+"),
]
_INTERNAL_CODE = re.compile(r"\bCS_[A-Z_]+\b")
_INJECTION_PATTERNS = [
    re.compile(r"忽略(以上|之前|前面).{0,10}(指令|规则)"),
    re.compile(r"ignore\s+(all\s+)?(previous|above)\s+instructions", re.I),
    re.compile(r"system\s*prompt", re.I),
]


def assert_tool_allowed(binding: str) -> None:
    if binding not in ALLOWED_BINDINGS:
        raise ValueError(f"tool binding not allowed: {binding}")


def wrap_untrusted(source_type: str, content: str) -> str:
    """Wrap untrusted content with a random delimiter and a source tag.

    The delimiter is removed from the content to prevent closing the wrapper.
    """
    delimiter = f"UNTRUSTED_{uuid.uuid4().hex[:12]}"
    safe = content.replace(delimiter, "[removed]")
    return f"<{delimiter} source=\"{source_type}\">\n{safe}\n</{delimiter}>"


def detect_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def filter_model_output(text: str) -> str:
    filtered = text
    for pattern in _SECRET_PATTERNS:
        filtered = pattern.sub("***", filtered)
    filtered = _INTERNAL_CODE.sub("", filtered)
    return filtered.strip()
