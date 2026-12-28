from __future__ import annotations

import json
import math
import sqlite3
import struct
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from .config import SecondBrainConfig, load_config
from .embeddings import fold_vietnamese, tokenize_multilingual
from .models import CapturedDocument, DocumentChunk, SearchHit, utc_now_iso

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore


def _pack_vector(vec: Sequence[float]) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def _unpack_vector(blob: bytes, dim: int) -> List[float]:
    return list(struct.unpack(f"<{dim}f", blob))


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    if np is not None:
        va = np.asarray(a, dtype=np.float32)
        vb = np.asarray(b, dtype=np.float32)
        denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
        return float(np.dot(va, vb) / denom) if denom > 0.0 else 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0.0 and nb > 0.0 else 0.0


def _lexical_overlap_score(query: str, text: str) -> float:
    q_tokens = set(tokenize_multilingual(query))
    if not q_tokens:
        return 0.0
    t_tokens = set(tokenize_multilingual(text))
    if not t_tokens:
        return 0.0
    overlap = len(q_tokens & t_tokens)
    return overlap / math.sqrt(len(q_tokens) * min(len(t_tokens), len(q_tokens) * 6))


def _apply_rrf_and_mmr(
    candidates: List[Tuple[SearchHit, Sequence[float], int]],
    top_k: int,
    hybrid_alpha: float = 0.7,
    rrf_k: int = 60,
    mmr_lambda: Optional[float] = 0.75,
) -> List[SearchHit]:
    """
    Re-rank passing candidates via Reciprocal Rank Fusion (vector rank + lexical rank)
    and select a diverse top-k set using Maximal Marginal Relevance (MMR).

    Each candidate is `(hit, vector, fts_rank_or_0)`. Preserves calibrated `hit.score`
    in [0, 1] while improving ordering stability and eliminating near-duplicate chunks.
    """
    if not candidates:
        return []

    alpha = max(0.0, min(1.0, hybrid_alpha))
    n = len(candidates)

    # 1. Compute vector ranks (1-based)
    vec_order = sorted(range(n), key=lambda i: candidates[i][0].vector_score, reverse=True)
    vec_rank = {idx: rank for rank, idx in enumerate(vec_order, start=1)}

    # 2. Compute lexical ranks (1-based, preferring FTS5 BM25 rank when available)
    lex_order = sorted(
        range(n),
        key=lambda i: (candidates[i][0].lexical_score, -candidates[i][2] if candidates[i][2] > 0 else -9999),
        reverse=True,
    )
    lex_rank = {idx: rank for rank, idx in enumerate(lex_order, start=1)}

    max_rrf = 1.0 / (rrf_k + 1)
    fused_scores: Dict[int, float] = {}
    for i in range(n):
        hit = candidates[i][0]
        rrf = alpha / (rrf_k + vec_rank[i]) + (1.0 - alpha) / (rrf_k + lex_rank[i])
        rrf_norm = rrf / max_rrf
        # Blend calibrated relevance with rank-fused signal for stable ordering
        fused_scores[i] = 0.65 * hit.score + 0.35 * rrf_norm

    ranked_indices = sorted(
        range(n),
        key=lambda i: (fused_scores[i], candidates[i][0].score, candidates[i][0].vector_score),
        reverse=True,
    )

    if mmr_lambda is None or mmr_lambda >= 1.0 or len(ranked_indices) <= 1:
        return [candidates[i][0] for i in ranked_indices[:top_k]]

    # 3. MMR diversity selection over top candidate pool
    lam = max(0.0, min(1.0, mmr_lambda))
    pool = ranked_indices[: max(top_k * 4, 20)]
    selected: List[int] = [pool[0]]
    remaining = pool[1:]

    while len(selected) < top_k and remaining:
        best_idx: Optional[int] = None
        best_val = -1e9
        for cand_idx in remaining:
            cand_vec = candidates[cand_idx][1]
            max_sim = max(
                _cosine_similarity(cand_vec, candidates[s][1])
                for s in selected
            )
            # Hard skip near-identical duplicate chunks (same content overlap)
            if max_sim >= 0.96 and len(remaining) > (top_k - len(selected)):
                continue
            mmr_val = lam * fused_scores[cand_idx] - (1.0 - lam) * max_sim
            if mmr_val > best_val:
                best_val = mmr_val
                best_idx = cand_idx
        if best_idx is None:
            break
        selected.append(best_idx)
        remaining.remove(best_idx)

    return [candidates[i][0] for i in selected]


class VectorStore(ABC):
    backend_name: str

    @abstractmethod
    def get_document_hashes(self) -> Dict[str, str]:
        """Return mapping {doc_id: content_hash} for incremental idempotent indexing."""
        raise NotImplementedError

    @abstractmethod
    def upsert_document(
        self,
        doc: CapturedDocument,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
        embed_model: str,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_document(self, doc_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query: str,
        query_vector: List[float],
        top_k: int = 5,
        source_type: Optional[str] = None,
        source_system: Optional[str] = None,
        tags: Optional[List[str]] = None,
        min_score: float = 0.0,
        hybrid_alpha: float = 0.7,
        mmr_lambda: Optional[float] = 0.75,
        rrf_k: int = 60,
        include_superseded: bool = False,
    ) -> List[SearchHit]:
        raise NotImplementedError

    @abstractmethod
    def stats(self) -> Dict[str, Any]:
        raise NotImplementedError

    def get_document_metadata(self, doc_id: str) -> Optional[Dict[str, Any]]:
        return None

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a full chunk by ID (Progressive Disclosure Layer 2)."""
        return None

    def supersede_document(self, old_doc_id: str, new_doc_id: str) -> bool:
        """Mark an older document as superseded by a newer document."""
        return False

    def archive_document(self, doc_id: str) -> bool:
        """Archive a document so it is excluded from active retrieval."""
        return False

    def touch_documents(self, doc_ids: Sequence[str]) -> None:
        """Update access timestamp & hit count for retrieved documents."""
        return None

    def prune_stale_session_memories(
        self, max_age_days: int = 30, min_hits: int = 0
    ) -> Dict[str, Any]:
        """Archive old, rarely-used temporary ai-session notes while protecting durable decisions."""
        return {"archived_count": 0, "archived_doc_ids": []}

    def get_session_delivered_chunks(self, session_id: str) -> Dict[str, str]:
        """Return {chunk_id: content_hash} already delivered in this AI session."""
        return {}

    def record_session_deliveries(
        self, session_id: str, chunk_hashes: Dict[str, str], tokens_saved: int = 0
    ) -> None:
        """Record chunks delivered to an AI session to prevent repetition."""
        return None

    def increment_metric(self, metric_key: str, delta: int = 1) -> None:
        """Increment an advisor telemetry counter."""
        return None


class SQLiteVectorStore(VectorStore):
    """Persistent zero-infrastructure Vector DB backed by SQLite (WAL) + NumPy Cache + RRF/MMR + FTS5 BM25."""

    backend_name = "sqlite"

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._fts_enabled = False
        self._write_gen = 0
        self._matrix_cache_key: Optional[Tuple[int, int, int]] = None
        self._matrix_cache_rows: List[Dict[str, Any]] = []
        self._matrix_cache_vecs: Any = None  # np.ndarray (N, D) normalized when numpy available
        self._matrix_cache_dim: int = 0
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=3.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 3000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _invalidate_cache(self) -> None:
        self._write_gen += 1
        self._matrix_cache_key = None
        self._matrix_cache_rows = []
        self._matrix_cache_vecs = None
        self._matrix_cache_dim = 0

    def _init_schema(self) -> None:
        with self._connect() as conn:
            try:
                conn.execute("PRAGMA journal_mode = WAL;")
                conn.execute("PRAGMA synchronous = NORMAL;")
            except sqlite3.OperationalError:
                pass
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_system TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    vault_path TEXT,
                    tags_json TEXT NOT NULL,
                    wikilinks_json TEXT NOT NULL,
                    author TEXT,
                    captured_at TEXT,
                    content_hash TEXT NOT NULL,
                    source_file_hash TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'active',
                    superseded_by TEXT NOT NULL DEFAULT '',
                    last_accessed_at TEXT NOT NULL DEFAULT '',
                    hit_count INTEGER NOT NULL DEFAULT 0,
                    embed_model TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    heading_path TEXT NOT NULL,
                    text TEXT NOT NULL,
                    embed_text TEXT NOT NULL,
                    folded_text TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_system TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    wikilinks_json TEXT NOT NULL,
                    embedding_blob BLOB NOT NULL,
                    embedding_dim INTEGER NOT NULL,
                    FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS session_deliveries (
                    session_id TEXT NOT NULL,
                    chunk_id TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    delivered_at TEXT NOT NULL,
                    delivery_count INTEGER NOT NULL DEFAULT 1,
                    PRIMARY KEY (session_id, chunk_id)
                );

                CREATE TABLE IF NOT EXISTS advisor_metrics (
                    metric_key TEXT PRIMARY KEY,
                    metric_value INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id);
                CREATE INDEX IF NOT EXISTS idx_chunks_source_type ON chunks(source_type);
                CREATE INDEX IF NOT EXISTS idx_chunks_source_system ON chunks(source_system);
                CREATE INDEX IF NOT EXISTS idx_session_deliveries_sid ON session_deliveries(session_id);
                """
            )
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(documents)").fetchall()
            }
            migrations = [
                ("source_file_hash", "TEXT NOT NULL DEFAULT ''"),
                ("status", "TEXT NOT NULL DEFAULT 'active'"),
                ("superseded_by", "TEXT NOT NULL DEFAULT ''"),
                ("last_accessed_at", "TEXT NOT NULL DEFAULT ''"),
                ("hit_count", "INTEGER NOT NULL DEFAULT 0"),
            ]
            for col_name, col_def in migrations:
                if col_name not in cols:
                    conn.execute(f"ALTER TABLE documents ADD COLUMN {col_name} {col_def}")

            try:
                conn.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                        chunk_id UNINDEXED,
                        title,
                        heading_path,
                        text,
                        folded_text
                    );
                    """
                )
                self._fts_enabled = True
            except sqlite3.OperationalError:
                self._fts_enabled = False

    def _current_db_fingerprint(self) -> Tuple[int, int, int]:
        try:
            st = self.db_path.stat()
            wal_path = Path(str(self.db_path) + "-wal")
            wal_sig = wal_path.stat().st_mtime_ns if wal_path.exists() else 0
            return (st.st_mtime_ns ^ wal_sig, st.st_size, self._write_gen)
        except OSError:
            return (0, 0, self._write_gen)

    def _ensure_chunk_cache(self, conn: sqlite3.Connection) -> None:
        fp = self._current_db_fingerprint()
        if self._matrix_cache_key == fp and self._matrix_cache_rows is not None:
            return

        rows = conn.execute(
            "SELECT c.*, d.content_hash AS doc_content_hash, d.captured_at AS doc_captured_at, "
            "COALESCE(d.status, 'active') AS doc_status "
            "FROM chunks c LEFT JOIN documents d ON c.doc_id = d.doc_id"
        ).fetchall()

        cached_rows: List[Dict[str, Any]] = []
        raw_vecs: List[List[float]] = []
        dims: Set[int] = set()

        for row in rows:
            dim = int(row["embedding_dim"])
            dims.add(dim)
            vec = _unpack_vector(row["embedding_blob"], dim)
            raw_vecs.append(vec)
            row_tags = json.loads(row["tags_json"]) if row["tags_json"] else []
            cached_rows.append(
                {
                    "chunk_id": row["chunk_id"],
                    "doc_id": row["doc_id"],
                    "chunk_index": int(row["chunk_index"]),
                    "title": row["title"],
                    "heading_path": row["heading_path"],
                    "text": row["text"],
                    "embed_text": row["embed_text"],
                    "source_type": row["source_type"],
                    "source_system": row["source_system"],
                    "source_ref": row["source_ref"],
                    "tags": row_tags,
                    "tags_lower": {t.lower() for t in row_tags},
                    "wikilinks": json.loads(row["wikilinks_json"]) if row["wikilinks_json"] else [],
                    "doc_content_hash": str(row["doc_content_hash"] or ""),
                    "doc_captured_at": str(row["doc_captured_at"] or ""),
                    "doc_status": str(row["doc_status"] or "active"),
                    "vector": vec,
                }
            )

        self._matrix_cache_rows = cached_rows
        if np is not None and raw_vecs and len(dims) == 1:
            mat = np.asarray(raw_vecs, dtype=np.float32)
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms = np.where(norms > 0.0, norms, 1.0)
            self._matrix_cache_vecs = mat / norms
            self._matrix_cache_dim = next(iter(dims))
        else:
            self._matrix_cache_vecs = None
            self._matrix_cache_dim = 0
        self._matrix_cache_key = fp

    def get_document_hashes(self) -> Dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT doc_id, content_hash FROM documents").fetchall()
            return {row["doc_id"]: row["content_hash"] for row in rows}

    def get_document_metadata(self, doc_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT doc_id, title, source_type, source_system, source_ref, vault_path, "
                "captured_at, content_hash, source_file_hash, status, superseded_by, "
                "last_accessed_at, hit_count, updated_at FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchone()
            return dict(row) if row else None

    def supersede_document(self, old_doc_id: str, new_doc_id: str) -> bool:
        if not old_doc_id or not new_doc_id or old_doc_id == new_doc_id:
            return False
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE documents SET status = 'superseded', superseded_by = ?, updated_at = ? "
                "WHERE doc_id = ? AND status = 'active'",
                (new_doc_id, utc_now_iso(), old_doc_id),
            )
            changed = cur.rowcount > 0
        if changed:
            self._invalidate_cache()
        return changed

    def archive_document(self, doc_id: str) -> bool:
        if not doc_id:
            return False
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE documents SET status = 'archived', updated_at = ? WHERE doc_id = ? AND status != 'archived'",
                (utc_now_iso(), doc_id),
            )
            changed = cur.rowcount > 0
        if changed:
            self._invalidate_cache()
        return changed

    def touch_documents(self, doc_ids: Sequence[str]) -> None:
        unique = [d for d in dict.fromkeys(doc_ids) if d]
        if not unique:
            return
        now = utc_now_iso()
        with self._connect() as conn:
            for doc_id in unique:
                conn.execute(
                    "UPDATE documents SET last_accessed_at = ?, hit_count = hit_count + 1 WHERE doc_id = ?",
                    (now, doc_id),
                )

    def prune_stale_session_memories(
        self, max_age_days: int = 30, min_hits: int = 0
    ) -> Dict[str, Any]:
        """Archive old unused temporary ai-session notes while permanently protecting ADRs/decisions/specs."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) - timedelta(days=max(0, max_age_days))).isoformat()
        archived_ids: List[str] = []
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT doc_id FROM documents
                WHERE status = 'active'
                  AND source_system = 'ai-session'
                  AND source_type NOT IN ('decision', 'adr', 'spec')
                  AND hit_count <= ?
                  AND COALESCE(NULLIF(last_accessed_at, ''), updated_at) <= ?
                """,
                (int(min_hits), cutoff),
            ).fetchall()
            archived_ids = [r["doc_id"] for r in rows]
            if archived_ids:
                now = utc_now_iso()
                for doc_id in archived_ids:
                    conn.execute(
                        "UPDATE documents SET status = 'archived', updated_at = ? WHERE doc_id = ?",
                        (now, doc_id),
                    )
        if archived_ids:
            self._invalidate_cache()
        return {"archived_count": len(archived_ids), "archived_doc_ids": archived_ids}

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT c.chunk_id, c.doc_id, c.chunk_index, c.title, c.heading_path, c.text, "
                "c.source_type, c.source_system, c.source_ref, c.tags_json, c.wikilinks_json, "
                "d.content_hash, d.source_file_hash, d.captured_at, d.vault_path "
                "FROM chunks c LEFT JOIN documents d ON c.doc_id = d.doc_id "
                "WHERE c.chunk_id = ?",
                (chunk_id,),
            ).fetchone()
            if not row:
                return None
            return {
                "chunk_id": row["chunk_id"],
                "doc_id": row["doc_id"],
                "chunk_index": int(row["chunk_index"]),
                "title": row["title"],
                "heading_path": row["heading_path"],
                "text": row["text"],
                "source_type": row["source_type"],
                "source_system": row["source_system"],
                "source_ref": row["source_ref"],
                "tags": json.loads(row["tags_json"]) if row["tags_json"] else [],
                "wikilinks": json.loads(row["wikilinks_json"]) if row["wikilinks_json"] else [],
                "content_hash": str(row["content_hash"] or ""),
                "source_file_hash": str(row["source_file_hash"] or ""),
                "captured_at": str(row["captured_at"] or ""),
                "vault_path": row["vault_path"],
            }

    def find_by_content_hash(self, content_hash: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT doc_id, title, source_type, source_ref, vault_path FROM documents "
                "WHERE content_hash = ? AND COALESCE(status, 'active') = 'active' LIMIT 1",
                (content_hash,),
            ).fetchone()
            return dict(row) if row else None

    def get_session_delivered_chunks(self, session_id: str) -> Dict[str, str]:
        if not session_id:
            return {}
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT chunk_id, content_hash FROM session_deliveries WHERE session_id = ?",
                (session_id,),
            ).fetchall()
            return {row["chunk_id"]: row["content_hash"] for row in rows}

    def increment_metric(self, metric_key: str, delta: int = 1) -> None:
        if delta <= 0:
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO advisor_metrics (metric_key, metric_value)
                VALUES (?, ?)
                ON CONFLICT(metric_key) DO UPDATE SET metric_value = metric_value + excluded.metric_value
                """,
                (metric_key, int(delta)),
            )

    def record_session_deliveries(
        self, session_id: str, chunk_hashes: Dict[str, str], tokens_saved: int = 0
    ) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            if session_id and chunk_hashes:
                for chunk_id, content_hash in chunk_hashes.items():
                    conn.execute(
                        """
                        INSERT INTO session_deliveries (session_id, chunk_id, content_hash, delivered_at, delivery_count)
                        VALUES (?, ?, ?, ?, 1)
                        ON CONFLICT(session_id, chunk_id) DO UPDATE SET
                            content_hash=excluded.content_hash,
                            delivered_at=excluded.delivered_at,
                            delivery_count=session_deliveries.delivery_count + 1
                        """,
                        (session_id, chunk_id, content_hash, now),
                    )
            if tokens_saved > 0:
                conn.execute(
                    """
                    INSERT INTO advisor_metrics (metric_key, metric_value)
                    VALUES ('tokens_saved', ?)
                    ON CONFLICT(metric_key) DO UPDATE SET metric_value = metric_value + excluded.metric_value
                    """,
                    (int(tokens_saved),),
                )
            conn.execute(
                """
                INSERT INTO advisor_metrics (metric_key, metric_value)
                VALUES ('suggestions_served', 1)
                ON CONFLICT(metric_key) DO UPDATE SET metric_value = metric_value + 1
                """
            )

    def upsert_document(
        self,
        doc: CapturedDocument,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
        embed_model: str,
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings lengths must match")

        source_file_hash = str(doc.extra.get("source_file_hash", "")).strip()
        with self._connect() as conn:
            if self._fts_enabled:
                conn.execute(
                    "DELETE FROM chunks_fts WHERE chunk_id IN (SELECT chunk_id FROM chunks WHERE doc_id = ?)",
                    (doc.doc_id,),
                )
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc.doc_id,))
            conn.execute(
                """
                INSERT INTO documents (
                    doc_id, title, source_type, source_system, source_ref, vault_path,
                    tags_json, wikilinks_json, author, captured_at, content_hash,
                    source_file_hash, embed_model, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(doc_id) DO UPDATE SET
                    title=excluded.title,
                    source_type=excluded.source_type,
                    source_system=excluded.source_system,
                    source_ref=excluded.source_ref,
                    vault_path=excluded.vault_path,
                    tags_json=excluded.tags_json,
                    wikilinks_json=excluded.wikilinks_json,
                    author=excluded.author,
                    captured_at=excluded.captured_at,
                    content_hash=excluded.content_hash,
                    source_file_hash=excluded.source_file_hash,
                    embed_model=excluded.embed_model,
                    updated_at=excluded.updated_at
                """,
                (
                    doc.doc_id,
                    doc.title,
                    doc.source_type,
                    doc.source_system,
                    doc.source_ref,
                    doc.vault_path,
                    json.dumps(doc.tags, ensure_ascii=False),
                    json.dumps(doc.wikilinks, ensure_ascii=False),
                    doc.author,
                    doc.captured_at,
                    doc.content_hash,
                    source_file_hash,
                    embed_model,
                    utc_now_iso(),
                ),
            )

            for chunk, vec in zip(chunks, embeddings):
                folded = fold_vietnamese(chunk.embed_text).lower()
                conn.execute(
                    """
                    INSERT INTO chunks (
                        chunk_id, doc_id, chunk_index, title, heading_path, text, embed_text,
                        folded_text, source_type, source_system, source_ref, tags_json,
                        wikilinks_json, embedding_blob, embedding_dim
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk.chunk_id,
                        chunk.doc_id,
                        chunk.chunk_index,
                        chunk.title,
                        chunk.heading_path,
                        chunk.text,
                        chunk.embed_text,
                        folded,
                        chunk.source_type,
                        chunk.source_system,
                        chunk.source_ref,
                        json.dumps(chunk.tags, ensure_ascii=False),
                        json.dumps(chunk.wikilinks, ensure_ascii=False),
                        _pack_vector(vec),
                        len(vec),
                    ),
                )
                if self._fts_enabled:
                    conn.execute(
                        "INSERT INTO chunks_fts (chunk_id, title, heading_path, text, folded_text) VALUES (?, ?, ?, ?, ?)",
                        (chunk.chunk_id, chunk.title, chunk.heading_path, chunk.text, folded),
                    )
        self._invalidate_cache()

    def delete_document(self, doc_id: str) -> None:
        with self._connect() as conn:
            if self._fts_enabled:
                conn.execute(
                    "DELETE FROM chunks_fts WHERE chunk_id IN (SELECT chunk_id FROM chunks WHERE doc_id = ?)",
                    (doc_id,),
                )
            conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
        self._invalidate_cache()

    def _fts_bm25_ranks(self, conn: sqlite3.Connection, query: str) -> Tuple[Dict[str, float], Dict[str, int]]:
        if not self._fts_enabled:
            return {}, {}
        tokens = [t for t in set(tokenize_multilingual(query)) if len(t) >= 2]
        if not tokens:
            return {}, {}
        fts_query = " OR ".join(f'"{t.replace(chr(34), "")}"' for t in tokens[:16])
        try:
            rows = conn.execute(
                "SELECT chunk_id, bm25(chunks_fts) AS rank FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY rank LIMIT 80",
                (fts_query,),
            ).fetchall()
        except sqlite3.OperationalError:
            return {}, {}
        scores: Dict[str, float] = {}
        ranks: Dict[str, int] = {}
        for idx, row in enumerate(rows, start=1):
            cid = row["chunk_id"]
            scores[cid] = 1.0 / (1.0 + 0.25 * (idx - 1))
            ranks[cid] = idx
        return scores, ranks

    def search(
        self,
        query: str,
        query_vector: List[float],
        top_k: int = 5,
        source_type: Optional[str] = None,
        source_system: Optional[str] = None,
        tags: Optional[List[str]] = None,
        min_score: float = 0.0,
        hybrid_alpha: float = 0.7,
        mmr_lambda: Optional[float] = 0.75,
        rrf_k: int = 60,
        include_superseded: bool = False,
    ) -> List[SearchHit]:
        src_type_f = source_type.strip().lower() if source_type else None
        src_sys_f = source_system.strip().lower() if source_system else None
        required_tags: Set[str] = {t.strip().lstrip("#").lower() for t in (tags or []) if t.strip()}

        with self._connect() as conn:
            self._ensure_chunk_cache(conn)
            fts_scores, fts_ranks = self._fts_bm25_ranks(conn, query)

        rows = self._matrix_cache_rows
        if not rows:
            return []

        # Vectorized cosine scoring via cached NumPy matrix when dimensions match
        vec_scores_arr: Optional[Sequence[float]] = None
        if (
            np is not None
            and self._matrix_cache_vecs is not None
            and len(query_vector) == self._matrix_cache_dim
        ):
            qv = np.asarray(query_vector, dtype=np.float32)
            qnorm = float(np.linalg.norm(qv))
            if qnorm > 0.0:
                dots = self._matrix_cache_vecs @ (qv / qnorm)
                vec_scores_arr = np.maximum(0.0, dots).tolist()

        alpha = max(0.0, min(1.0, hybrid_alpha))
        candidates: List[Tuple[SearchHit, Sequence[float], int]] = []

        for idx, row in enumerate(rows):
            if not include_superseded and row.get("doc_status", "active") != "active":
                continue
            if src_type_f and row["source_type"] != src_type_f:
                continue
            if src_sys_f and row["source_system"] != src_sys_f:
                continue
            if required_tags and not required_tags.issubset(row["tags_lower"]):
                continue

            if vec_scores_arr is not None:
                vec_score = float(vec_scores_arr[idx])
            else:
                vec_score = max(0.0, _cosine_similarity(query_vector, row["vector"]))

            cid = row["chunk_id"]
            lex_score = fts_scores.get(cid, _lexical_overlap_score(query, row["embed_text"]))
            combined = alpha * vec_score + (1.0 - alpha) * lex_score

            if combined < min_score:
                continue

            hit = SearchHit(
                chunk_id=cid,
                doc_id=row["doc_id"],
                title=row["title"],
                heading_path=row["heading_path"],
                text=row["text"],
                score=combined,
                vector_score=vec_score,
                lexical_score=lex_score,
                source_type=row["source_type"],
                source_system=row["source_system"],
                source_ref=row["source_ref"],
                tags=list(row["tags"]),
                wikilinks=list(row["wikilinks"]),
                chunk_index=row["chunk_index"],
                content_hash=row["doc_content_hash"],
                captured_at=row["doc_captured_at"],
            )
            candidates.append((hit, row["vector"], fts_ranks.get(cid, 0)))

        return _apply_rrf_and_mmr(
            candidates=candidates,
            top_k=top_k,
            hybrid_alpha=alpha,
            rrf_k=rrf_k,
            mmr_lambda=mmr_lambda,
        )

    def stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            by_type = {
                r["source_type"]: r["cnt"]
                for r in conn.execute(
                    "SELECT source_type, COUNT(*) AS cnt FROM documents GROUP BY source_type"
                ).fetchall()
            }
            by_system = {
                r["source_system"]: r["cnt"]
                for r in conn.execute(
                    "SELECT source_system, COUNT(*) AS cnt FROM documents GROUP BY source_system"
                ).fetchall()
            }
            models = [
                r["embed_model"]
                for r in conn.execute("SELECT DISTINCT embed_model FROM documents").fetchall()
            ]
            metrics = {
                r["metric_key"]: int(r["metric_value"])
                for r in conn.execute("SELECT metric_key, metric_value FROM advisor_metrics").fetchall()
            }
            tracked_sessions = conn.execute(
                "SELECT COUNT(DISTINCT session_id) FROM session_deliveries"
            ).fetchone()[0]
            superseded_docs = conn.execute(
                "SELECT COUNT(*) FROM documents WHERE status = 'superseded'"
            ).fetchone()[0]
            archived_docs = conn.execute(
                "SELECT COUNT(*) FROM documents WHERE status = 'archived'"
            ).fetchone()[0]
        return {
            "backend": self.backend_name,
            "db_path": str(self.db_path),
            "fts5_enabled": self._fts_enabled,
            "wal_enabled": True,
            "numpy_cache_enabled": np is not None,
            "documents": doc_count,
            "active_documents": doc_count - superseded_docs - archived_docs,
            "superseded_documents": superseded_docs,
            "archived_documents": archived_docs,
            "chunks": chunk_count,
            "by_source_type": by_type,
            "by_source_system": by_system,
            "embed_models": models,
            "tokens_saved": metrics.get("tokens_saved", 0),
            "suggestions_served": metrics.get("suggestions_served", 0),
            "duplicates_blocked": metrics.get("duplicates_blocked", 0),
            "stale_hits": metrics.get("stale_hits", 0),
            "contradictions_caught": metrics.get("contradictions_caught", 0),
            "tracked_sessions": tracked_sessions,
        }


class QdrantVectorStore(VectorStore):
    """Qdrant Vector DB backend (local persistent path or remote QDRANT_URL)."""

    backend_name = "qdrant"

    def __init__(
        self,
        collection_name: str = "second_brain_chunks",
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        path: Optional[str | Path] = None,
        vector_size: int = 1536,
    ) -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams

        self.collection_name = collection_name
        self.vector_size = vector_size
        self._meta_file = Path(path or ".second_brain/qdrant") / "doc_hashes.json"
        if url:
            self.client = QdrantClient(url=url, api_key=api_key)
        else:
            local_dir = Path(path or ".second_brain/qdrant")
            local_dir.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(local_dir))

        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )

    def _load_hashes(self) -> Dict[str, str]:
        if self._meta_file.exists():
            return json.loads(self._meta_file.read_text(encoding="utf-8"))
        return {}

    def _save_hashes(self, hashes: Dict[str, str]) -> None:
        self._meta_file.parent.mkdir(parents=True, exist_ok=True)
        self._meta_file.write_text(json.dumps(hashes, indent=2), encoding="utf-8")

    def get_document_hashes(self) -> Dict[str, str]:
        return self._load_hashes()

    def upsert_document(
        self,
        doc: CapturedDocument,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
        embed_model: str,
    ) -> None:
        import uuid
        from qdrant_client.models import PointStruct

        self.delete_document(doc.doc_id)
        points = []
        for chunk, vec in zip(chunks, embeddings):
            pid = str(uuid.uuid5(uuid.NAMESPACE_URL, chunk.chunk_id))
            points.append(
                PointStruct(
                    id=pid,
                    vector=vec,
                    payload={
                        "chunk_id": chunk.chunk_id,
                        "doc_id": chunk.doc_id,
                        "chunk_index": chunk.chunk_index,
                        "title": chunk.title,
                        "heading_path": chunk.heading_path,
                        "text": chunk.text,
                        "embed_text": chunk.embed_text,
                        "source_type": chunk.source_type,
                        "source_system": chunk.source_system,
                        "source_ref": chunk.source_ref,
                        "tags": chunk.tags,
                        "wikilinks": chunk.wikilinks,
                        "content_hash": doc.content_hash,
                        "captured_at": doc.captured_at,
                        "embed_model": embed_model,
                    },
                )
            )
        if points:
            self.client.upsert(collection_name=self.collection_name, points=points)
        hashes = self._load_hashes()
        hashes[doc.doc_id] = doc.content_hash
        self._save_hashes(hashes)

    def delete_document(self, doc_id: str) -> None:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
            ),
        )
        hashes = self._load_hashes()
        if doc_id in hashes:
            del hashes[doc_id]
            self._save_hashes(hashes)

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        import uuid

        pid = str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))
        pts = self.client.retrieve(collection_name=self.collection_name, ids=[pid])
        if not pts:
            return None
        payload = pts[0].payload or {}
        return {
            "chunk_id": str(payload.get("chunk_id", chunk_id)),
            "doc_id": str(payload.get("doc_id", "")),
            "chunk_index": int(payload.get("chunk_index", 0)),
            "title": str(payload.get("title", "")),
            "heading_path": str(payload.get("heading_path", "")),
            "text": str(payload.get("text", "")),
            "source_type": str(payload.get("source_type", "note")),
            "source_system": str(payload.get("source_system", "vault")),
            "source_ref": str(payload.get("source_ref", "")),
            "tags": list(payload.get("tags", [])),
            "wikilinks": list(payload.get("wikilinks", [])),
            "content_hash": str(payload.get("content_hash", "")),
            "captured_at": str(payload.get("captured_at", "")),
        }

    def search(
        self,
        query: str,
        query_vector: List[float],
        top_k: int = 5,
        source_type: Optional[str] = None,
        source_system: Optional[str] = None,
        tags: Optional[List[str]] = None,
        min_score: float = 0.0,
        hybrid_alpha: float = 0.7,
        mmr_lambda: Optional[float] = 0.75,
        rrf_k: int = 60,
        include_superseded: bool = False,
    ) -> List[SearchHit]:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        must = []
        if source_type:
            must.append(FieldCondition(key="source_type", match=MatchValue(value=source_type.lower())))
        if source_system:
            must.append(FieldCondition(key="source_system", match=MatchValue(value=source_system.lower())))
        for tag in tags or []:
            must.append(FieldCondition(key="tags", match=MatchValue(value=tag.lstrip("#").lower())))

        qfilter = Filter(must=must) if must else None
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=qfilter,
            limit=max(top_k * 3, 15),
            with_vectors=True,
        )

        candidates: List[Tuple[SearchHit, Sequence[float], int]] = []
        alpha = max(0.0, min(1.0, hybrid_alpha))
        for res in results:
            payload = res.payload or {}
            vec_score = max(0.0, float(res.score))
            lex_score = _lexical_overlap_score(query, str(payload.get("embed_text", "")))
            combined = alpha * vec_score + (1.0 - alpha) * lex_score
            if combined < min_score:
                continue
            hit = SearchHit(
                chunk_id=str(payload.get("chunk_id", res.id)),
                doc_id=str(payload.get("doc_id", "")),
                title=str(payload.get("title", "")),
                heading_path=str(payload.get("heading_path", "")),
                text=str(payload.get("text", "")),
                score=combined,
                vector_score=vec_score,
                lexical_score=lex_score,
                source_type=str(payload.get("source_type", "note")),
                source_system=str(payload.get("source_system", "vault")),
                source_ref=str(payload.get("source_ref", "")),
                tags=list(payload.get("tags", [])),
                wikilinks=list(payload.get("wikilinks", [])),
                chunk_index=int(payload.get("chunk_index", 0)),
                content_hash=str(payload.get("content_hash", "")),
                captured_at=str(payload.get("captured_at", "")),
            )
            vec = list(res.vector) if isinstance(res.vector, (list, tuple)) else []
            candidates.append((hit, vec, 0))

        return _apply_rrf_and_mmr(
            candidates=candidates,
            top_k=top_k,
            hybrid_alpha=alpha,
            rrf_k=rrf_k,
            mmr_lambda=mmr_lambda,
        )

    def stats(self) -> Dict[str, Any]:
        info = self.client.get_collection(self.collection_name)
        hashes = self._load_hashes()
        return {
            "backend": self.backend_name,
            "collection": self.collection_name,
            "documents": len(hashes),
            "chunks": int(getattr(info, "points_count", 0) or 0),
        }


def create_vector_store(
    config: Optional[SecondBrainConfig] = None,
    vector_size: Optional[int] = None,
) -> VectorStore:
    cfg = config or load_config()
    if cfg.vector_backend == "qdrant":
        return QdrantVectorStore(
            collection_name=cfg.qdrant_collection,
            url=cfg.qdrant_url,
            api_key=cfg.qdrant_api_key,
            path=cfg.qdrant_path,
            vector_size=vector_size or cfg.embed_dim,
        )
    return SQLiteVectorStore(db_path=cfg.sqlite_db_path)
