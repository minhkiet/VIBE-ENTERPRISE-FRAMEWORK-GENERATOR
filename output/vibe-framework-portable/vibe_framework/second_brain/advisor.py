"""
Second Brain AI Advisor — Token Optimization, Grounded Verification & Anti-Repetition.

Phase 1 AI Engineering Upgrades:
1. Progressive Disclosure (2-tier): compact snippets for top `detail_top_k` hits + 1-line
   index pointers for remaining hits, paired with on-demand `get_chunk_details(chunk_id)`.
2. KV-Cache-Friendly Layout: deterministic verified facts first, dynamic session pointers last.
3. SessionMemory Linkage: automatically skips chunks whose local source file is already
   read and unchanged in the current coding session.
4. Deterministic Contradiction Guard in `verify_claim()`: detects numeric/version/date
   mismatches and negation polarity flips without burning LLM tokens.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from ..token_optimizer import TokenOptimizer
from .capture import capture_note, sha256_file, sha256_text, slugify
from .config import SecondBrainConfig, load_config
from .embeddings import (
    EmbeddingProvider,
    create_embedding_provider,
    fold_vietnamese,
    tokenize_multilingual,
)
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
# Matches standalone numbers, versions (v2.1, 248/2026), percentages (99.9%), and quantities (15m, 300ms)
_NUMERIC_TOKEN_RE = re.compile(r"(?<!\w)(?:v?\d+(?:[./-]\d+)*)(?:%|ms|s|m|h|d|kb|mb|gb)?(?!\w)", re.IGNORECASE)
_LEADING_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")

# Exact accented Vietnamese negation words (kept accented to avoid collisions like dùng/đúng vs đừng, chứa vs chưa, bộ vs bỏ)
_VI_ACCENTED_NEGATIONS: Set[str] = {
    "không",
    "chưa",
    "chẳng",
    "đừng",
    "cấm",
    "ngừng",
}
# Safe ASCII / English / collision-free folded negation tokens
_NEGATION_WORDS: Set[str] = {
    "khong",
    "not",
    "never",
    "no",
    "none",
    "without",
    "cannot",
    "cant",
    "wont",
    "dont",
    "doesnt",
    "didnt",
    "isnt",
    "arent",
    "wasnt",
    "werent",
    "disabled",
    "disable",
    "forbidden",
    "prohibited",
    "deprecated",
}
_NEGATION_PHRASES: Tuple[str, ...] = (
    "khong duoc",
    "khong phai",
    "khong dung",
    "khong su dung",
    "khong quan ly",
    "khong can",
    "chua duoc",
    "tuyet doi khong",
    "do not",
    "does not",
    "did not",
    "is not",
    "are not",
    "will not",
    "must not",
    "should not",
    "no longer",
)


def _check_source_freshness(
    source_ref: str,
    doc_id: str,
    store: VectorStore,
) -> FreshnessState:
    """Verify whether a retrieved chunk's local source file still matches its indexed hash."""
    ref = (source_ref or "").strip()
    if not ref:
        return "unverified"
    if ref.startswith(("http://", "https://", "notion://")):
        return "external"
    if _LOCAL_SCHEME_RE.match(ref):
        return "fresh"

    raw_path = ref.split("#", 1)[0]
    path = Path(raw_path)
    meta = store.get_document_metadata(doc_id)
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


def _resolve_session_read_files(
    cfg: SecondBrainConfig,
    session_memory_path: Optional[str | Path] = None,
    already_read_files: Optional[Iterable[str]] = None,
    respect_session_memory: bool = True,
) -> Set[str]:
    """Return resolved absolute paths of files already freshly read in the current coding session."""
    fresh_paths: Set[str] = set()
    for p in already_read_files or ():
        if p:
            try:
                fresh_paths.add(str(Path(p).resolve()).lower())
            except OSError:
                fresh_paths.add(str(p).lower())

    if not respect_session_memory:
        return fresh_paths

    candidates: List[Path] = []
    if session_memory_path is not None:
        candidates.append(Path(session_memory_path))
    else:
        # Default sibling `.cache/session_memory.json` next to `.second_brain/`
        candidates.append(cfg.state_dir.parent / ".cache" / "session_memory.json")

    for sm_path in candidates:
        if not sm_path.is_file():
            continue
        try:
            from ..session_memory import SessionMemory

            sm = SessionMemory(cache_path=sm_path)
            for path_str, read_rec in sm._reads.items():
                p = Path(path_str)
                if not p.exists():
                    continue
                if read_rec.hash:
                    try:
                        content = p.read_text(encoding="utf-8", errors="replace")
                        current_md5 = hashlib.md5(content.encode()).hexdigest()[:12]
                        if sm.check_file_changed(path_str, current_md5):
                            continue
                    except OSError:
                        continue
                fresh_paths.add(str(p.resolve()).lower())
        except Exception:
            continue

    return fresh_paths


def _source_matches_read_files(source_ref: str, read_files_lower: Set[str]) -> bool:
    if not read_files_lower or not source_ref:
        return False
    ref = source_ref.strip()
    if _LOCAL_SCHEME_RE.match(ref):
        return False
    raw_path = ref.split("#", 1)[0]
    try:
        resolved = str(Path(raw_path).resolve()).lower()
    except OSError:
        resolved = raw_path.lower()
    return resolved in read_files_lower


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
            words = sent.split()
            target_words = max(8, int(max_tokens / max(optimizer.TOKENS_PER_WORD, 0.5)))
            trimmed = " ".join(words[:target_words]).rstrip(" ,;:") + "..."
            chosen.append((idx, trimmed))
            break

    chosen.sort(key=lambda item: item[0])
    return " ".join(sent for _, sent in chosen)


def _extract_numeric_signatures(text: str) -> Set[str]:
    """Extract normalized numeric/version tokens (e.g. '15m' -> {'15m', '15'}, '248/2026' -> {'248/2026'})."""
    sigs: Set[str] = set()
    for match in _NUMERIC_TOKEN_RE.findall(text):
        tok = match.lower().lstrip("v")
        sigs.add(tok)
        # Also include base number for unit-suffixed quantities like 15m vs "15 minutes"
        if "/" not in tok and "-" not in tok and tok.count(".") <= 1:
            m_num = _LEADING_NUM_RE.match(tok)
            if m_num:
                sigs.add(m_num.group(1))
    return sigs


def _raw_numeric_tokens(text: str) -> List[str]:
    return [m.lower().lstrip("v") for m in _NUMERIC_TOKEN_RE.findall(text)]


def _has_negation_polarity(text: str) -> bool:
    lower = text.lower()
    raw_words = set(re.findall(r"[a-zA-Z0-9\u00C0-\u024F\u1E00-\u1EFF]+", lower))
    if raw_words & _VI_ACCENTED_NEGATIONS:
        return True
    folded = fold_vietnamese(lower)
    clean = re.sub(r"['’]", "", folded)
    for phrase in _NEGATION_PHRASES:
        if phrase in clean:
            return True
    ascii_words = set(re.findall(r"[a-z0-9]+", clean))
    return bool(ascii_words & _NEGATION_WORDS)


def _best_matching_sentence(claim: str, text: str) -> str:
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text.strip()) if s.strip()]
    if len(sentences) <= 1:
        return text.strip()
    stop = _NEGATION_WORDS | _VI_ACCENTED_NEGATIONS
    claim_tokens = set(tokenize_multilingual(claim)) - stop
    if not claim_tokens:
        return sentences[0]
    return max(
        sentences,
        key=lambda s: len(claim_tokens & (set(tokenize_multilingual(s)) - stop)),
    )


def _detect_contradictions(claim: str, evidence_texts: List[str]) -> List[str]:
    """
    Deterministic zero-token guard catching:
    1. Numeric / version / date / port mismatches between claim and supporting evidence.
    2. Sentence-level negation polarity flips (e.g. "Hương không quản lý ERP" vs "Hương quản lý ERP").
    """
    if not evidence_texts:
        return []

    contradictions: List[str] = []
    combined_evidence = "\n".join(evidence_texts)

    # 1. Numeric/version mismatch check
    claim_raw_nums = _raw_numeric_tokens(claim)
    if claim_raw_nums:
        ev_sigs = _extract_numeric_signatures(combined_evidence)
        missing_nums: List[str] = []
        for raw_num in claim_raw_nums:
            m_num = _LEADING_NUM_RE.match(raw_num)
            base = m_num.group(1) if (m_num and "/" not in raw_num and "-" not in raw_num) else raw_num
            if raw_num not in ev_sigs and base not in ev_sigs:
                missing_nums.append(raw_num)
        if missing_nums and ev_sigs:
            ev_sample = ", ".join(sorted(ev_sigs)[:6])
            contradictions.append(
                f"Numeric/version mismatch: claim specifies {missing_nums}, "
                f"while evidence contains [{ev_sample}]."
            )

    # 2. Sentence-level negation polarity check against the closest sentence in top evidence
    target_sentence = _best_matching_sentence(claim, evidence_texts[0])
    claim_neg = _has_negation_polarity(claim)
    ev_neg = _has_negation_polarity(target_sentence)
    if claim_neg != ev_neg:
        stop = _NEGATION_WORDS | _VI_ACCENTED_NEGATIONS
        claim_content = set(tokenize_multilingual(claim)) - stop
        ev_content = set(tokenize_multilingual(target_sentence)) - stop
        if len(claim_content & ev_content) >= 2:
            if claim_neg and not ev_neg:
                contradictions.append(
                    "Polarity mismatch: claim is negated, while matching evidence sentence is affirmative."
                )
            else:
                contradictions.append(
                    "Polarity mismatch: claim is affirmative, while matching evidence sentence contains a negation/prohibition."
                )

    return contradictions


def get_chunk_details(
    chunk_id: str,
    config: Optional[SecondBrainConfig] = None,
    store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """
    Progressive Disclosure Layer 2: expand a single chunk_id into its full text
    plus live freshness verification.
    """
    cfg = config or load_config()
    if store is None:
        emb = create_embedding_provider(cfg)
        vs = create_vector_store(cfg, vector_size=emb.dimension)
    else:
        vs = store

    chunk = vs.get_chunk(chunk_id)
    if not chunk:
        return {"found": False, "chunk_id": chunk_id, "error": "Chunk not found."}

    freshness = _check_source_freshness(
        source_ref=chunk.get("source_ref", ""),
        doc_id=chunk.get("doc_id", ""),
        store=vs,
    )
    if freshness in {"stale", "missing"}:
        vs.increment_metric("stale_hits", 1)

    return {
        "found": True,
        **chunk,
        "freshness": freshness,
    }


def suggest_for_ai(
    query: str,
    max_tokens: Optional[int] = None,
    top_k: Optional[int] = None,
    detail_top_k: Optional[int] = None,
    session_id: Optional[str] = None,
    skip_seen: bool = True,
    session_memory_path: Optional[str | Path] = None,
    already_read_files: Optional[Iterable[str]] = None,
    respect_session_memory: bool = True,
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

    - Progressive Disclosure (2-tier): delivers compact snippets for the top `detail_top_k`
      novel hits and 1-line index pointers (`second_brain_get_chunk`) for secondary hits.
    - KV-Cache-Friendly Ordering: static verified facts ordered deterministically first,
      followed by secondary index pointers, dynamic session pointers, and warnings.
    - SessionMemory Linkage: skips chunks from local files already freshly read in session.
    - Grounded Veracity: verifies local source hashes and records `stale_hits` telemetry.
    """
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)
    budget = max_tokens if max_tokens is not None else cfg.suggest_max_tokens
    detail_limit = detail_top_k if detail_top_k is not None else cfg.suggest_detail_top_k
    optimizer = TokenOptimizer(max_tokens=max(200, budget))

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
    session_read_files = _resolve_session_read_files(
        cfg=cfg,
        session_memory_path=session_memory_path,
        already_read_files=already_read_files,
        respect_session_memory=respect_session_memory,
    )
    raw_tokens = sum(optimizer.estimate_tokens(h.text) + 18 for h in retrieved.hits)

    suggestions: List[AISuggestionItem] = []
    already_seen_refs: List[str] = []
    session_read_refs: List[str] = []
    index_only_refs: List[str] = []
    stale_warnings: List[str] = []
    anti_repetition_hints: List[str] = []

    # KV-cache-friendly buckets: static verified details first, dynamic pointers last
    static_detail_entries: List[Tuple[str, int, str]] = []  # (doc_id, chunk_index, line)
    index_lines: List[str] = []
    dynamic_pointer_lines: List[str] = []

    header = "### Second Brain Grounded Suggestions"
    header_tokens = optimizer.estimate_tokens(header)
    remaining_tokens = max(0, budget - header_tokens - 24)
    delivered_now: Dict[str, str] = {}
    detailed_count = 0
    stale_count = 0

    for idx, hit in enumerate(retrieved.hits, start=1):
        citation = hit.citation_label(idx)
        freshness = _check_source_freshness(hit.source_ref, hit.doc_id, vs)
        if freshness == "stale":
            stale_count += 1
            stale_warnings.append(
                f"{citation} source file changed on disk since capture — re-verify or re-ingest before citing."
            )
        elif freshness == "missing":
            stale_count += 1
            stale_warnings.append(
                f"{citation} local source file no longer exists on disk."
            )

        # 1. Check SessionMemory: file already read verbatim and unchanged in current coding session
        if _source_matches_read_files(hit.source_ref, session_read_files):
            pointer = (
                f"- [already_read_in_session] {citation} "
                f"(chunk={hit.chunk_id}, status={freshness})"
            )
            ptr_tokens = optimizer.estimate_tokens(pointer)
            session_read_refs.append(pointer)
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
                    already_read_in_session=True,
                    tokens=ptr_tokens,
                )
            )
            if remaining_tokens >= ptr_tokens:
                dynamic_pointer_lines.append(pointer)
                remaining_tokens -= ptr_tokens
            continue

        # 2. Check Second Brain session delivery history
        prev_hash = seen_map.get(hit.chunk_id)
        is_same_as_seen = prev_hash is not None and (
            not hit.content_hash or prev_hash == hit.content_hash
        )
        updated_since_seen = (
            prev_hash is not None
            and bool(hit.content_hash)
            and prev_hash != hit.content_hash
        )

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
                    tokens=ptr_tokens,
                )
            )
            if remaining_tokens >= ptr_tokens:
                dynamic_pointer_lines.append(pointer)
                remaining_tokens -= ptr_tokens
            continue

        # 3. Progressive Disclosure: full compact snippet for top `detail_limit`, index-only for rest
        if detailed_count >= detail_limit:
            idx_line = (
                f"- [index_only] {citation} "
                f"(chunk={hit.chunk_id}, score={hit.score:.2f}, status={freshness}) "
                f"-> call second_brain_get_chunk to expand"
            )
            idx_tokens = optimizer.estimate_tokens(idx_line)
            if remaining_tokens >= idx_tokens:
                index_lines.append(idx_line)
                index_only_refs.append(idx_line)
                remaining_tokens -= idx_tokens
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
                        index_only=True,
                        updated_since_seen=updated_since_seen,
                        tokens=idx_tokens,
                    )
                )
            continue

        if remaining_tokens < 24:
            break

        slots_left = max(1, detail_limit - detailed_count)
        per_hit_cap = max(48, min(remaining_tokens, max(90, remaining_tokens // slots_left)))

        badge = f"[UPDATED|{freshness.upper()}]" if updated_since_seen else f"[{freshness.upper()}]"
        prefix = f"- {badge} {citation}: "
        prefix_tokens = optimizer.estimate_tokens(prefix)
        snippet_budget = max(20, per_hit_cap - prefix_tokens)
        snippet = _compact_snippet(query, hit.text, snippet_budget, optimizer)
        line = f"{prefix}{snippet}"
        line_tokens = optimizer.estimate_tokens(line)

        if line_tokens > remaining_tokens and detailed_count > 0:
            break

        static_detail_entries.append((hit.doc_id, hit.chunk_index, line))
        remaining_tokens = max(0, remaining_tokens - line_tokens)
        detailed_count += 1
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
                index_only=False,
                updated_since_seen=updated_since_seen,
                tokens=line_tokens,
            )
        )

    # Assemble brief in KV-cache-friendly order:
    # 1) Deterministic verified facts (sorted by doc_id, chunk_index)
    # 2) Secondary index pointers (Progressive Disclosure)
    # 3) Dynamic session pointers (already_in_context / already_read_in_session)
    # 4) Freshness warnings
    brief_lines: List[str] = [header]
    static_detail_entries.sort(key=lambda item: (item[0], item[1]))
    brief_lines.extend(line for _, _, line in static_detail_entries)
    if index_lines:
        brief_lines.append("\n#### Related Index (Expand on Demand)")
        brief_lines.extend(index_lines)
    if dynamic_pointer_lines:
        brief_lines.append("\n#### Already In Context")
        brief_lines.extend(dynamic_pointer_lines)
    if stale_warnings:
        brief_lines.append("\n#### Freshness Warnings")
        brief_lines.extend(f"- {w}" for w in stale_warnings)

    if already_seen_refs:
        anti_repetition_hints.append(
            f"{len(already_seen_refs)} matching chunk(s) were already provided in session '{session_id}'; "
            "reuse prior context instead of re-reading or re-fetching."
        )
    if session_read_refs:
        anti_repetition_hints.append(
            f"{len(session_read_refs)} matching chunk(s) belong to file(s) already freshly read in SessionMemory; "
            "skipped redundant text injection."
        )
    if index_only_refs:
        anti_repetition_hints.append(
            f"{len(index_only_refs)} secondary chunk(s) returned as 1-line index pointers; "
            "call second_brain_get_chunk(chunk_id) only if deeper detail is required."
        )
    if any(
        s.freshness == "fresh" and not s.already_delivered and not s.already_read_in_session and not s.index_only
        for s in suggestions
    ):
        anti_repetition_hints.append(
            "Verified knowledge found with citations — reuse these facts directly instead of re-scanning whole files."
        )

    brief = "\n".join(brief_lines).strip()
    budgeted_tokens = optimizer.estimate_tokens(brief)
    tokens_saved = max(0, raw_tokens - budgeted_tokens)

    if stale_count > 0:
        vs.increment_metric("stale_hits", stale_count)
    if session_id or tokens_saved > 0 or delivered_now:
        vs.record_session_deliveries(
            session_id=session_id or "",
            chunk_hashes=delivered_now,
            tokens_saved=tokens_saved,
        )
    if suggestions:
        vs.touch_documents([s.doc_id for s in suggestions])

    return AISuggestionResult(
        query=query,
        grounded=bool(suggestions),
        brief=brief,
        suggestions=suggestions,
        already_seen_refs=already_seen_refs,
        session_read_refs=session_read_refs,
        index_only_refs=index_only_refs,
        stale_warnings=stale_warnings,
        anti_repetition_hints=anti_repetition_hints,
        raw_tokens=raw_tokens,
        budgeted_tokens=budgeted_tokens,
        tokens_saved=tokens_saved,
        max_tokens=budget,
        session_id=session_id,
        backend=vs.backend_name,
    )


def supersede_knowledge(
    old_doc_id: str,
    new_doc_id: str,
    config: Optional[SecondBrainConfig] = None,
    store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """Explicitly mark an outdated document as superseded by a newer document."""
    cfg = config or load_config()
    if store is None:
        emb = create_embedding_provider(cfg)
        vs = create_vector_store(cfg, vector_size=emb.dimension)
    else:
        vs = store

    ok = vs.supersede_document(old_doc_id, new_doc_id)
    return {
        "superseded": ok,
        "old_doc_id": old_doc_id,
        "new_doc_id": new_doc_id,
        "message": (
            f"Marked {old_doc_id} as superseded by {new_doc_id}."
            if ok
            else f"Could not supersede {old_doc_id} (not found or already inactive)."
        ),
    }


def run_memory_hygiene(
    max_age_days: int = 30,
    min_hits: int = 0,
    config: Optional[SecondBrainConfig] = None,
    store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """Archive old unused temporary ai-session notes while protecting durable decisions/ADRs."""
    cfg = config or load_config()
    if store is None:
        emb = create_embedding_provider(cfg)
        vs = create_vector_store(cfg, vector_size=emb.dimension)
    else:
        vs = store
    return vs.prune_stale_session_memories(max_age_days=max_age_days, min_hits=min_hits)


def remember_if_novel(
    title: str,
    content: str,
    tags: Optional[List[str]] = None,
    source_system: str = "ai-session",
    source_type: str = "decision",
    dedup_threshold: Optional[float] = None,
    force: bool = False,
    supersede_doc_ids: Optional[List[str]] = None,
    auto_supersede: bool = False,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> NoveltyCheckResult:
    """
    Capture and index knowledge ONLY if it is not already stored (exact or near-duplicate).

    Phase 2 upgrade: detects potential conflicts with existing active knowledge (medium-high
    similarity or numeric/polarity contradiction) and supports explicit or automatic
    `supersede` so outdated facts do not coexist with updated decisions.
    """
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)
    threshold = dedup_threshold if dedup_threshold is not None else cfg.dedup_threshold

    clean_title = title.strip() or "Untitled Memory"
    clean_content = content.strip()
    candidate_hash = sha256_text(f"{clean_title}\n{clean_content}")
    potential_conflicts: List[Dict[str, Any]] = []

    if not force:
        if isinstance(vs, SQLiteVectorStore):
            exact = vs.find_by_content_hash(candidate_hash)
            if exact:
                vs.increment_metric("duplicates_blocked", 1)
                return NoveltyCheckResult(
                    stored=False,
                    is_duplicate=True,
                    reason="Exact duplicate already exists in Second Brain.",
                    title=clean_title,
                    duplicate_doc_id=exact["doc_id"],
                    duplicate_title=exact["title"],
                    similarity=1.0,
                )

        probe = f"{clean_title}\n{clean_content}"
        q_vec = emb.embed_query(probe)
        candidates = vs.search(
            query=probe,
            query_vector=q_vec,
            top_k=5,
            min_score=0.35,
            hybrid_alpha=0.75,
            mmr_lambda=1.0,
        )
        new_tokens = set(tokenize_multilingual(clean_content))
        seen_conflict_docs: Set[str] = set()
        for hit in candidates:
            existing_tokens = set(tokenize_multilingual(hit.text))
            union = new_tokens | existing_tokens
            jaccard = (len(new_tokens & existing_tokens) / len(union)) if union else 0.0
            if hit.vector_score >= threshold and jaccard >= 0.65:
                vs.increment_metric("duplicates_blocked", 1)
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

            # Check for potential contradiction / outdated version on same topic
            if hit.doc_id in seen_conflict_docs:
                continue
            contradictions = _detect_contradictions(clean_content, [hit.text])
            same_title = hit.title.strip().lower() == clean_title.lower()
            if contradictions or same_title or hit.vector_score >= 0.55:
                seen_conflict_docs.add(hit.doc_id)
                potential_conflicts.append(
                    {
                        "doc_id": hit.doc_id,
                        "title": hit.title,
                        "similarity": round(hit.vector_score, 4),
                        "contradictions": contradictions,
                        "excerpt": hit.text.strip()[:220],
                    }
                )

    # Give updated/superseding notes a unique source_ref when same title conflicts so old doc can be superseded cleanly
    source_ref: Optional[str] = None
    if potential_conflicts and any(
        c["title"].strip().lower() == clean_title.lower() for c in potential_conflicts
    ):
        source_ref = f"{source_type}://{slugify(clean_title)}-{candidate_hash[:8]}"

    doc = capture_note(
        title=clean_title,
        content=clean_content,
        tags=tags or [],
        source_system=source_system,
        source_type=source_type,
        source_ref=source_ref,
        config=cfg,
        save=True,
    )
    chunks = index_document(doc, config=cfg, embedder=emb, store=vs)

    # Apply explicit or automatic superseding of outdated conflicting documents
    to_supersede: List[str] = list(supersede_doc_ids or [])
    if auto_supersede and potential_conflicts:
        for conflict in potential_conflicts:
            cid = conflict["doc_id"]
            if cid != doc.doc_id and (conflict["contradictions"] or conflict["similarity"] >= 0.55):
                if cid not in to_supersede:
                    to_supersede.append(cid)

    superseded_ids: List[str] = []
    for old_id in to_supersede:
        if vs.supersede_document(old_id, doc.doc_id):
            superseded_ids.append(old_id)

    return NoveltyCheckResult(
        stored=True,
        is_duplicate=False,
        reason=(
            f"Stored new knowledge and superseded {len(superseded_ids)} outdated document(s)."
            if superseded_ids
            else "Stored and indexed new knowledge into Second Brain."
        ),
        doc_id=doc.doc_id,
        title=doc.title,
        vault_path=doc.vault_path,
        indexed_chunks=chunks,
        similarity=0.0,
        potential_conflicts=potential_conflicts,
        superseded_doc_ids=superseded_ids,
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
    Fact-check a claim against Second Brain sources with strict citation, freshness auditing,
    and deterministic numeric/negation contradiction detection.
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
            "contradictions": [],
            "stale_warnings": [],
            "recommendation": (
                "No grounded evidence found above confidence threshold. "
                "Do not state this as verified fact; inspect source files or ask the user."
            ),
        }

    citations: List[str] = []
    supporting_facts: List[Dict[str, Any]] = []
    stale_warnings: List[str] = []
    fresh_texts: List[str] = []
    all_texts: List[str] = []
    stale_count = 0

    for idx, hit in enumerate(retrieved.hits, start=1):
        freshness = _check_source_freshness(hit.source_ref, hit.doc_id, vs)
        label = hit.citation_label(idx)
        citations.append(label)
        all_texts.append(hit.text)
        if freshness in {"fresh", "external"}:
            fresh_texts.append(hit.text)
        if freshness in {"stale", "missing"}:
            stale_count += 1
            stale_warnings.append(f"{label} is {freshness}.")
        supporting_facts.append(
            {
                "citation": label,
                "chunk_id": hit.chunk_id,
                "score": round(hit.score, 4),
                "freshness": freshness,
                "excerpt": hit.text.strip()[:360],
                "source_ref": hit.source_ref,
            }
        )

    if stale_count > 0:
        vs.increment_metric("stale_hits", stale_count)

    contradictions = _detect_contradictions(claim, fresh_texts or all_texts)
    if contradictions:
        vs.increment_metric("contradictions_caught", 1)

    top_score = retrieved.hits[0].score
    has_fresh = bool(fresh_texts)
    verified = top_score >= min_confidence and has_fresh and not contradictions

    if contradictions:
        status = "contradicted"
        recommendation = (
            "Potential contradiction detected between claim and grounded evidence — "
            "inspect cited chunks and correct numbers or polarity before asserting."
        )
    elif verified:
        status = "verified"
        recommendation = "Claim supported by fresh grounded evidence — cite [1]..[n]."
    elif stale_warnings:
        status = "stale_evidence"
        recommendation = "Evidence is stale or missing on disk — re-verify local source files before asserting."
    else:
        status = "low_confidence"
        recommendation = "Evidence confidence is too low — verify directly against primary sources."

    return {
        "claim": claim,
        "verified": verified,
        "confidence": round(top_score, 4),
        "status": status,
        "citations": citations,
        "supporting_facts": supporting_facts,
        "contradictions": contradictions,
        "stale_warnings": stale_warnings,
        "recommendation": recommendation,
    }
