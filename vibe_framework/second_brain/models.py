from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

SourceType = Literal[
    "note",
    "pdf",
    "link",
    "email",
    "audio",
    "obsidian",
    "logseq",
    "notion",
    "decision",
    "fact",
]

SourceSystem = Literal[
    "vault",
    "obsidian",
    "logseq",
    "notion",
    "web",
    "email",
    "audio",
    "pdf",
    "ai-session",
]

FreshnessState = Literal["fresh", "stale", "missing", "external", "unverified"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CapturedDocument:
    doc_id: str
    title: str
    content: str
    source_type: str = "note"
    source_system: str = "vault"
    source_ref: str = ""
    vault_path: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    wikilinks: List[str] = field(default_factory=list)
    author: Optional[str] = None
    captured_at: str = field(default_factory=utc_now_iso)
    content_hash: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    chunk_index: int
    title: str
    heading_path: str
    text: str
    embed_text: str
    source_type: str
    source_system: str
    source_ref: str
    tags: List[str] = field(default_factory=list)
    wikilinks: List[str] = field(default_factory=list)
    author: Optional[str] = None
    captured_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchHit:
    chunk_id: str
    doc_id: str
    title: str
    heading_path: str
    text: str
    score: float
    vector_score: float
    lexical_score: float
    source_type: str
    source_system: str
    source_ref: str
    tags: List[str] = field(default_factory=list)
    wikilinks: List[str] = field(default_factory=list)
    chunk_index: int = 0
    content_hash: str = ""
    captured_at: str = ""

    def citation_label(self, index: int) -> str:
        show_section = (
            bool(self.heading_path)
            and self.heading_path.strip().lower() != self.title.strip().lower()
        )
        section = f" > {self.heading_path}" if show_section else ""
        ref = f" ({self.source_ref})" if self.source_ref else ""
        return f"[{index}] {self.title}{section} [{self.source_type}/{self.source_system}]{ref}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "title": self.title,
            "heading_path": self.heading_path,
            "text": self.text,
            "score": round(self.score, 4),
            "vector_score": round(self.vector_score, 4),
            "lexical_score": round(self.lexical_score, 4),
            "source_type": self.source_type,
            "source_system": self.source_system,
            "source_ref": self.source_ref,
            "tags": self.tags,
            "wikilinks": self.wikilinks,
            "chunk_index": self.chunk_index,
            "content_hash": self.content_hash,
            "captured_at": self.captured_at,
        }


@dataclass
class RetrieveResult:
    query: str
    hits: List[SearchHit]
    graph_context: List[str] = field(default_factory=list)
    backend: str = "sqlite"
    embed_model: str = ""

    def format_context(self) -> str:
        blocks: List[str] = []
        for idx, hit in enumerate(self.hits, start=1):
            header = hit.citation_label(idx)
            blocks.append(f"{header}\n{hit.text.strip()}")
        if self.graph_context:
            graph_lines = "\n".join(f"- {item}" for item in self.graph_context)
            blocks.append(f"[GRAPH] Knowledge Graph Context\n{graph_lines}")
        return "\n\n".join(blocks)


@dataclass
class RAGResponse:
    question: str
    answer: str
    citations: List[str]
    sources: List[Dict[str, Any]]
    graph_context: List[str] = field(default_factory=list)
    grounded: bool = True
    llm_provider: str = ""
    llm_model: str = ""
    vector_backend: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "citations": self.citations,
            "sources": self.sources,
            "graph_context": self.graph_context,
            "grounded": self.grounded,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "vector_backend": self.vector_backend,
        }


@dataclass
class IngestReport:
    scanned_files: int = 0
    indexed_docs: int = 0
    skipped_unchanged: int = 0
    deleted_stale: int = 0
    total_chunks: int = 0
    graph_indexed: bool = False
    backend: str = "sqlite"
    embed_model: str = ""
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scanned_files": self.scanned_files,
            "indexed_docs": self.indexed_docs,
            "skipped_unchanged": self.skipped_unchanged,
            "deleted_stale": self.deleted_stale,
            "total_chunks": self.total_chunks,
            "graph_indexed": self.graph_indexed,
            "backend": self.backend,
            "embed_model": self.embed_model,
            "errors": self.errors,
        }


@dataclass
class AISuggestionItem:
    citation: str
    chunk_id: str
    doc_id: str
    title: str
    heading_path: str
    snippet: str
    score: float
    freshness: FreshnessState
    source_ref: str
    tags: List[str] = field(default_factory=list)
    already_delivered: bool = False
    already_read_in_session: bool = False
    index_only: bool = False
    updated_since_seen: bool = False
    tokens: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "citation": self.citation,
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "title": self.title,
            "heading_path": self.heading_path,
            "snippet": self.snippet,
            "score": round(self.score, 4),
            "freshness": self.freshness,
            "source_ref": self.source_ref,
            "tags": self.tags,
            "already_delivered": self.already_delivered,
            "already_read_in_session": self.already_read_in_session,
            "index_only": self.index_only,
            "updated_since_seen": self.updated_since_seen,
            "tokens": self.tokens,
        }


@dataclass
class AISuggestionResult:
    query: str
    grounded: bool
    brief: str
    suggestions: List[AISuggestionItem] = field(default_factory=list)
    already_seen_refs: List[str] = field(default_factory=list)
    session_read_refs: List[str] = field(default_factory=list)
    index_only_refs: List[str] = field(default_factory=list)
    stale_warnings: List[str] = field(default_factory=list)
    anti_repetition_hints: List[str] = field(default_factory=list)
    raw_tokens: int = 0
    budgeted_tokens: int = 0
    tokens_saved: int = 0
    max_tokens: int = 600
    session_id: Optional[str] = None
    backend: str = "sqlite"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "grounded": self.grounded,
            "brief": self.brief,
            "suggestions": [s.to_dict() for s in self.suggestions],
            "already_seen_refs": self.already_seen_refs,
            "session_read_refs": self.session_read_refs,
            "index_only_refs": self.index_only_refs,
            "stale_warnings": self.stale_warnings,
            "anti_repetition_hints": self.anti_repetition_hints,
            "raw_tokens": self.raw_tokens,
            "budgeted_tokens": self.budgeted_tokens,
            "tokens_saved": self.tokens_saved,
            "max_tokens": self.max_tokens,
            "session_id": self.session_id,
            "backend": self.backend,
        }


@dataclass
class NoveltyCheckResult:
    stored: bool
    is_duplicate: bool
    reason: str
    doc_id: Optional[str] = None
    title: str = ""
    vault_path: Optional[str] = None
    indexed_chunks: int = 0
    duplicate_doc_id: Optional[str] = None
    duplicate_title: Optional[str] = None
    similarity: float = 0.0
    potential_conflicts: List[Dict[str, Any]] = field(default_factory=list)
    superseded_doc_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stored": self.stored,
            "is_duplicate": self.is_duplicate,
            "reason": self.reason,
            "doc_id": self.doc_id,
            "title": self.title,
            "vault_path": self.vault_path,
            "indexed_chunks": self.indexed_chunks,
            "duplicate_doc_id": self.duplicate_doc_id,
            "duplicate_title": self.duplicate_title,
            "similarity": round(self.similarity, 4),
            "potential_conflicts": self.potential_conflicts,
            "superseded_doc_ids": self.superseded_doc_ids,
        }
