"""
Second Brain AI Advisor — Token Optimization, Grounded Verification & Anti-Repetition.

Bridges the 4-stage Second Brain knowledge store with AI coding assistants so they:
1. Save tokens by injecting compact, budgeted high-signal briefs instead of re-reading full files.
2. Increase factual accuracy via strict citation grounding and live source-freshness checks.
3. Avoid repeating work, duplicate notes, or re-sending chunks already delivered in a session.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..token_optimizer import TokenOptimizer
from .capture import capture_note, sha256_file, sha256_text
from .config import SecondBrainConfig, load_config
from .embeddings import EmbeddingProvider, create_embedding_provider, tokenize_multilingual
from .ingest import index_document
from .models import (
    AISuggestionItem,
    AISuggestionResult,
    FreshnessState,
    NoveltyCheckResult,
    SearchHit,
)
from .retrieve import retrieve_context
from .vector_store import SQLiteVectorStore, VectorStore, create_vector_store

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?。！？\n])\s+")
_LOCAL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")


def _check_source_freshness(
    hit: SearchHit,
    store: VectorStore,
) -> FreshnessState:
    """Verify whether a retrieved chunk's local source file still matches its indexed hash."""
    ref = (hit.source_ref or "").strip()
    if not ref:
        return "unverified"
    if ref.startswith(("http://", "https://", "notion://")):
        return "external"
    if _LOCAL_SCHEME_RE.match(ref):
        # Virtual URI such as note://... or decision://...
        return "fresh"

    # Handle mbox/json sub-refs like "/path/to/file.mbox#1"
    raw_path = ref.split("#", 1)[0]
    path = Path(raw_path)
    meta = store.get_document_metadata(hit.doc_id)
    expected_hash = str((meta or {}).get("source_file_hash") or "").strip()

    if not path.exists():
        return "missing" if expected_hash else "unverified"
    if not expected_hash:
        return "fresh"
    try:
        current_hash = sha256_file(path)
        return "fresh" if current_hash == expected_hash else "stale"
    except OSError:
        return "unverified"


def _compact_snippet(
    query: str,
    text: str,
    max_tokens: int,
    optimizer: TokenOptimizer,
) -> str:
    """Extract the highest-signal sentences from a chunk to fit inside `max_tokens`."""
    clean = text.strip()
    if not clean:
        return ""
    if optimizer.estimate_tokens(clean) <= max_tokens:
        return clean

    q_tokens = set(tokenize_multilingual(query))
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(clean) if s.strip()]
    if not sentences:
        char_cap = max(40, max_tokens * 4)
        return clean[:char_cap].rstrip() + "..."

    # Score sentences by overlap with query while preserving original reading order
    scored = [
        (idx, len(q_tokens & set(tokenize_multilingual(sent))), sent)
        for idx, sent in enumerate(sentences)
    ]
    ranked = sorted(scored, key=lambda item: (item[1], -item[0]), reverse=True)

    chosen: List[tuple[int, str]] = []
    used_tokens = 0
    for idx, _overlap, sent in ranked:
        sent_tokens = optimizer.estimate_tokens(sent)
        if used_tokens + sent_tokens <= max_tokens:
            chosen.append((idx, sent))
            used_tokens += sent_tokens
        elif not chosen:
            # First sentence itself exceeds budget — trim cleanly on word boundary
            words = sent.split()
            target_words = max(8, int(max_tokens / max(optimizer.TOKENS_PER_WORD, 0.5)))
            trimmed = " ".join(words[:target_words]).rstrip(" ,;:") + "..."
            chosen.append((idx, trimmed))
            break

    chosen.sort(key=lambda item: item[0])
    return " ".join(sent for _, sent in chosen)


def suggest_for_ai(
    query: str,
    max_tokens: Optional[int] = None,
    top_k: Optional[int] = None,
    session_id: Optional[str] = None,
    skip_seen: bool = True,
    source_type: Optional[str] = None,
    source_system: Optional[str] = None,
    tags: Optional[List[str]] = None,
    min_score: Optional[float] = None,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> AISuggestionResult:
    """
    Build a compact, grounded, anti-repetition knowledge brief for an AI assistant.

    - Token Optimization: trims snippets to fit strictly within `max_tokens` and avoids
      re-sending chunks already delivered in the same `session_id`.
    - Grounded Veracity: verifies local source hashes and surfaces `fresh`/`stale`/`missing`
      badges plus strict `[1]`, `[2]` citations.
    - Anti-Repetition: emits compact pointers for already-seen chunks and actionable hints
      telling the AI what is already verified in memory.
    """
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)
    optimizer = TokenOptimizer(max_tokens=max(200, max_tokens or cfg.suggest_max_tokens))

    budget = max_tokens if max_tokens is not None else cfg.suggest_max_tokens
    retrieved = retrieve_context(
        question=query,
        top_k=top_k or cfg.default_top_k,
        source_type=source_type,
        source_system=source_system,
        tags=tags,
        min_score=min_score,
        config=cfg,
        embedder=emb,
        store=vs,
    )

    if not retrieved.hits:
        return AISuggestionResult(
            query=query,
            grounded=False,
            brief="",
            max_tokens=budget,
            session_id=session_id,
            backend=vs.backend_name,
        )

    seen_map = vs.get_session_delivered_chunks(session_id) if (session_id and skip_seen) else {}
    raw_tokens = sum(optimizer.estimate_tokens(h.text) + 18 for h in retrieved.hits)

    suggestions: List[AISuggestionItem] = []
    already_seen_refs: List[str] = []
    stale_warnings: List[str] = []
    anti_repetition_hints: List[str] = []
    brief_lines: List[str] = ["### Second Brain Grounded Suggestions"]

    header_tokens = optimizer.estimate_tokens(brief_lines[0])
    remaining_tokens = max(0, budget - header_tokens - 20)
    delivered_now: Dict[str, str] = {}

    for idx, hit in enumerate(retrieved.hits, start=1):
        citation = hit.citation_label(idx)
        freshness = _check_source_freshness(hit, vs)
        if freshness == "stale":
            stale_warnings.append(
                f"{citation} source file changed on disk since capture — re-verify or re-ingest before citing."
            )
        elif freshness == "missing":
            stale_warnings.append(
                f"{citation} local source file no longer exists on disk."
            )

        prev_hash = seen_map.get(hit.chunk_id)
        is_same_as_seen = prev_hash is not None and (
            not hit.content_hash or prev_hash == hit.content_hash
        )
        updated_since_seen = prev_hash is not None and bool(hit.content_hash) and prev_hash != hit.content_hash

        if is_same_as_seen:
            pointer = f"- [already_in_context] {citation} (chunk={hit.chunk_id}, status={freshness})"
            ptr_tokens = optimizer.estimate_tokens(pointer)
            already_seen_refs.append(pointer)
            suggestions.append(
                AISuggestionItem(
                    citation=citation,
                    chunk_id=hit.chunk_id,
                    doc_id=hit.doc_id,
                    title=hit.title,
                    heading_path=hit.heading_path,
                    snippet="",
                    score=hit.score,
                    freshness=freshness,
                    source_ref=hit.source_ref,
                    tags=list(hit.tags),
                    already_delivered=True,
                    updated_since_seen=False,
                    tokens=ptr_tokens,
                )
            )
            if remaining_tokens >= ptr_tokens:
                brief_lines.append(pointer)
                remaining_tokens -= ptr_tokens
            continue

        # Allocate fair per-item token slice for novel/updated hits
        remaining_hits = max(1, len(retrieved.hits) - idx + 1)
        per_hit_cap = max(48, min(remaining_tokens, max(90, remaining_tokens // remaining_hits)))
        if remaining_tokens < 24:
            break

        badge = f"[{freshness.upper()}]"
        if updated_since_seen:
            badge = f"[UPDATED|{freshness.upper()}]"
        prefix = f"- {badge} {citation}: "
        prefix_tokens = optimizer.estimate_tokens(prefix)
        snippet_budget = max(20, per_hit_cap - prefix_tokens)
        snippet = _compact_snippet(query, hit.text, snippet_budget, optimizer)
        line = f"{prefix}{snippet}"
        line_tokens = optimizer.estimate_tokens(line)

        if line_tokens > remaining_tokens and len(suggestions) > 0:
            break

        brief_lines.append(line)
        remaining_tokens = max(0, remaining_tokens - line_tokens)
        delivered_now[hit.chunk_id] = hit.content_hash or sha256_text(hit.text)

        suggestions.append(
            AISuggestionItem(
                citation=citation,
                chunk_id=hit.chunk_id,
                doc_id=hit.doc_id,
                title=hit.title,
                heading_path=hit.heading_path,
                snippet=snippet,
                score=hit.score,
                freshness=freshness,
                source_ref=hit.source_ref,
                tags=list(hit.tags),
                already_delivered=False,
                updated_since_seen=updated_since_seen,
                tokens=line_tokens,
            )
        )

    if already_seen_refs:
        anti_repetition_hints.append(
            f"{len(already_seen_refs)} matching chunk(s) were already provided in session '{session_id}'; "
            "reuse prior context instead of re-reading or re-fetching."
        )
    if any(s.freshness == "fresh" and not s.already_delivered for s in suggestions):
        anti_repetition_hints.append(
            "Verified knowledge found with citations — reuse these facts directly instead of re-scanning whole files."
        )
    if stale_warnings:
        brief_lines.append("\n#### Freshness Warnings")
        brief_lines.extend(f"- {w}" for w in stale_warnings)

    brief = "\n".join(brief_lines).strip()
    budgeted_tokens = optimizer.estimate_tokens(brief)
    tokens_saved = max(0, raw_tokens - budgeted_tokens)

    if session_id or tokens_saved > 0:
        vs.record_session_deliveries(
            session_id=session_id or "",
            chunk_hashes=delivered_now,
            tokens_saved=tokens_saved,
        )

    return AISuggestionResult(
        query=query,
        grounded=bool(suggestions),
        brief=brief,
        suggestions=suggestions,
        already_seen_refs=already_seen_refs,
        stale_warnings=stale_warnings,
        anti_repetition_hints=anti_repetition_hints,
        raw_tokens=raw_tokens,
        budgeted_tokens=budgeted_tokens,
        tokens_saved=tokens_saved,
        max_tokens=budget,
        session_id=session_id,
        backend=vs.backend_name,
    )


def remember_if_novel(
    title: str,
    content: str,
    tags: Optional[List[str]] = None,
    source_system: str = "ai-session",
    source_type: str = "decision",
    dedup_threshold: Optional[float] = None,
    force: bool = False,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> NoveltyCheckResult:
    """
    Capture and index knowledge ONLY if it is not already stored (exact or near-duplicate).

    Prevents AI assistants from cluttering the vault with repeated insights or solved decisions.
    """
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)
    threshold = dedup_threshold if dedup_threshold is not None else cfg.dedup_threshold

    clean_title = title.strip() or "Untitled Memory"
    clean_content = content.strip()
    candidate_hash = sha256_text(f"{clean_title}\n{clean_content}")

    if not force:
        # 1. Exact hash check
        if isinstance(vs, SQLiteVectorStore):
            exact = vs.find_by_content_hash(candidate_hash)
            if exact:
                return NoveltyCheckResult(
                    stored=False,
                    is_duplicate=True,
                    reason="Exact duplicate already exists in Second Brain.",
                    title=clean_title,
                    duplicate_doc_id=exact["doc_id"],
                    duplicate_title=exact["title"],
                    similarity=1.0,
                )

        # 2. Semantic + lexical near-duplicate check
        probe = f"{clean_title}\n{clean_content}"
        q_vec = emb.embed_query(probe)
        candidates = vs.search(
            query=probe,
            query_vector=q_vec,
            top_k=3,
            min_score=0.5,
            hybrid_alpha=0.75,
        )
        new_tokens = set(tokenize_multilingual(clean_content))
        for hit in candidates:
            existing_tokens = set(tokenize_multilingual(hit.text))
            union = new_tokens | existing_tokens
            jaccard = (len(new_tokens & existing_tokens) / len(union)) if union else 0.0
            if hit.vector_score >= threshold and jaccard >= 0.65:
                return NoveltyCheckResult(
                    stored=False,
                    is_duplicate=True,
                    reason=(
                        f"Near-duplicate knowledge already exists (vector={hit.vector_score:.3f}, "
                        f"overlap={jaccard:.2f}). Skipped to avoid repetition."
                    ),
                    title=clean_title,
                    duplicate_doc_id=hit.doc_id,
                    duplicate_title=hit.title,
                    similarity=hit.vector_score,
                )

    doc = capture_note(
        title=clean_title,
        content=clean_content,
        tags=tags or [],
        source_system=source_system,
        source_type=source_type,
        config=cfg,
        save=True,
    )
    chunks = index_document(doc, config=cfg, embedder=emb, store=vs)
    return NoveltyCheckResult(
        stored=True,
        is_duplicate=False,
        reason="Stored and indexed new knowledge into Second Brain.",
        doc_id=doc.doc_id,
        title=doc.title,
        vault_path=doc.vault_path,
        indexed_chunks=chunks,
        similarity=0.0,
    )


def verify_claim(
    claim: str,
    top_k: int = 5,
    min_confidence: float = 0.22,
    source_type: Optional[str] = None,
    tags: Optional[List[str]] = None,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """
    Fact-check a claim against Second Brain sources with strict citation & freshness auditing.
    """
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)

    retrieved = retrieve_context(
        question=claim,
        top_k=top_k,
        source_type=source_type,
        tags=tags,
        min_score=min_confidence,
        config=cfg,
        embedder=emb,
        store=vs,
    )

    if not retrieved.hits:
        return {
            "claim": claim,
            "verified": False,
            "confidence": 0.0,
            "status": "unverified",
            "citations": [],
            "supporting_facts": [],
            "stale_warnings": [],
            "recommendation": (
                "No grounded evidence found above confidence threshold. "
                "Do not state this as verified fact; inspect source files or ask the user."
            ),
        }

    citations: List[str] = []
    supporting_facts: List[Dict[str, Any]] = []
    stale_warnings: List[str] = []

    for idx, hit in enumerate(retrieved.hits, start=1):
        freshness = _check_source_freshness(hit, vs)
        label = hit.citation_label(idx)
        citations.append(label)
        if freshness in {"stale", "missing"}:
            stale_warnings.append(f"{label} is {freshness}.")
        supporting_facts.append(
            {
                "citation": label,
                "score": round(hit.score, 4),
                "freshness": freshness,
                "excerpt": hit.text.strip()[:360],
                "source_ref": hit.source_ref,
            }
        )

    top_score = retrieved.hits[0].score
    has_fresh = any(f["freshness"] in {"fresh", "external"} for f in supporting_facts)
    verified = top_score >= min_confidence and has_fresh
    status = "verified" if verified else ("stale_evidence" if stale_warnings else "low_confidence")

    return {
        "claim": claim,
        "verified": verified,
        "confidence": round(top_score, 4),
        "status": status,
        "citations": citations,
        "supporting_facts": supporting_facts,
        "stale_warnings": stale_warnings,
        "recommendation": (
            "Claim supported by fresh grounded evidence — cite [1]..[n]."
            if verified
            else "Evidence is stale or weak — re-verify local source files before asserting."
        ),
    }
