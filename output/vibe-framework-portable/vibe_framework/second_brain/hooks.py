"""
Proactive Second Brain Hooks — Auto-Recall (`UserPromptSubmit`) & Pre-Compact Distillation.

Designed for Cursor, Claude Code, Codex, and ECC hook pipelines:
- Zero-cost fast exit (<5ms) when `.second_brain/vectors.db` does not exist or prompt is trivial.
- High-precision noise gate (`min_score=0.38`) + 2-tier Progressive Disclosure (`detail_top_k=1`)
  so auto-injected context stays ultra-compact (~150-320 tokens) and never repeats within a session.
- Pre-Compact distillation extracts explicit decisions/fixes/rules and redacts secrets before
  persisting with `remember_if_novel(..., auto_supersede=True)`.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from .advisor import remember_if_novel, suggest_for_ai
from .config import SecondBrainConfig, load_config

MIN_PROMPT_LENGTH = 12
MAX_PROMPT_BYTES = 8192

_DECISION_LINE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?"
    r"(decision|adr|root\s*cause|fix|rule|constraint|convention|finding|"
    r"quyết\s*định|nguyên\s*nhân|sửa\s*lỗi|quy\s*ước|chốt)"
    r"\s*[:\-]\s*(.+?)\s*$",
    re.IGNORECASE,
)

# Redact obvious credential/secret patterns before persisting anything from hooks
_SECRET_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{16,}"),
    re.compile(r"(?i)((?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?)([^\s'\"]{6,})"),
)


def _redact_secrets(text: str) -> str:
    cleaned = text
    cleaned = _SECRET_PATTERNS[0].sub("[REDACTED_KEY]", cleaned)
    cleaned = _SECRET_PATTERNS[1].sub("[REDACTED_TOKEN]", cleaned)
    cleaned = _SECRET_PATTERNS[2].sub(r"\1[REDACTED]", cleaned)
    cleaned = _SECRET_PATTERNS[3].sub(r"\1[REDACTED]", cleaned)
    return cleaned


def extract_distillable_decisions(text: str) -> List[Tuple[str, str]]:
    """
    Deterministically extract explicit (title, content) decision/fix items from a summary
    without calling an LLM. Redacts any detected secrets.
    """
    if not text or not text.strip():
        return []

    items: List[Tuple[str, str]] = []
    for raw_line in text.splitlines():
        m = _DECISION_LINE_RE.match(raw_line)
        if not m:
            continue
        label = m.group(1).strip().title()
        body = _redact_secrets(m.group(2).strip())
        if len(body) < 12:
            continue
        # Derive a short, deterministic title from label + first 8 words
        head_words = " ".join(body.split()[:8]).rstrip(".,;:")
        title = f"{label}: {head_words}"
        items.append((title, body))
    return items


def handle_user_prompt_submit(
    payload: Dict[str, Any],
    config: Optional[SecondBrainConfig] = None,
    min_score: float = 0.38,
    max_tokens: int = 320,
    detail_top_k: int = 1,
) -> Dict[str, Any]:
    """
    Auto-Recall hook for `UserPromptSubmit`:
    Returns an advisory compact brief ONLY when high-confidence grounded matches exist
    in the workspace Second Brain.
    """
    if not isinstance(payload, dict):
        return {"inject": False, "additionalContext": ""}

    prompt = str(
        payload.get("prompt") or payload.get("message") or payload.get("query") or ""
    ).strip()
    if (
        len(prompt) < MIN_PROMPT_LENGTH
        or prompt.startswith("/")
        or len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES
    ):
        return {"inject": False, "additionalContext": ""}

    cfg = config or load_config()
    if cfg.vector_backend == "sqlite" and not cfg.sqlite_db_path.is_file():
        return {"inject": False, "additionalContext": ""}

    session_id = str(
        payload.get("session_id") or payload.get("conversation_id") or "default-hook-session"
    ).strip()

    res = suggest_for_ai(
        query=prompt,
        max_tokens=max_tokens,
        top_k=3,
        detail_top_k=detail_top_k,
        session_id=session_id,
        skip_seen=True,
        respect_session_memory=True,
        min_score=min_score,
        config=cfg,
    )

    if not res.grounded or not res.brief:
        return {"inject": False, "additionalContext": ""}

    return {
        "inject": True,
        "additionalContext": res.brief,
        "tokens": res.budgeted_tokens,
        "tokens_saved": res.tokens_saved,
        "hits": len(res.suggestions),
        "already_seen": len(res.already_seen_refs),
        "session_read_skipped": len(res.session_read_refs),
        "stale_warnings": res.stale_warnings,
    }


def handle_pre_compact(
    payload: Dict[str, Any],
    config: Optional[SecondBrainConfig] = None,
    auto_supersede: bool = True,
) -> Dict[str, Any]:
    """
    Pre-Compact Distillation hook:
    Persists structured `decisions` or explicit `Decision:/Fix:/Root cause:` bullets from
    pre-compaction summaries into Second Brain so context compaction never causes amnesia.
    """
    if not isinstance(payload, dict):
        return {"stored": 0, "duplicates_skipped": 0, "superseded": 0, "doc_ids": []}

    candidates: List[Tuple[str, str, List[str]]] = []

    raw_decisions = payload.get("decisions")
    if isinstance(raw_decisions, list):
        for entry in raw_decisions:
            if isinstance(entry, dict):
                title = _redact_secrets(str(entry.get("title") or "").strip())
                content = _redact_secrets(str(entry.get("content") or "").strip())
                tags = [str(t).strip() for t in (entry.get("tags") or []) if str(t).strip()]
                if title and len(content) >= 12:
                    candidates.append((title, content, tags))

    summary_text = str(payload.get("summary") or payload.get("text") or "").strip()
    if summary_text:
        for title, body in extract_distillable_decisions(summary_text):
            candidates.append((title, body, ["pre-compact"]))

    if not candidates:
        return {"stored": 0, "duplicates_skipped": 0, "superseded": 0, "doc_ids": []}

    cfg = config or load_config()
    stored = 0
    duplicates_skipped = 0
    superseded = 0
    doc_ids: List[str] = []

    for title, content, tags in candidates:
        res = remember_if_novel(
            title=title,
            content=content,
            tags=list(dict.fromkeys(["auto-distilled", *tags])),
            source_system="ai-session",
            source_type="decision",
            auto_supersede=auto_supersede,
            config=cfg,
        )
        if res.stored and res.doc_id:
            stored += 1
            doc_ids.append(res.doc_id)
            superseded += len(res.superseded_doc_ids)
        elif res.is_duplicate:
            duplicates_skipped += 1

    return {
        "stored": stored,
        "duplicates_skipped": duplicates_skipped,
        "superseded": superseded,
        "doc_ids": doc_ids,
    }
