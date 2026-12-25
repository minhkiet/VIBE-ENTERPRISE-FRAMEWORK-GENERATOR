from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Set

from .capture import (
    AUDIO_EXTENSIONS,
    EMAIL_EXTENSIONS,
    NOTE_EXTENSIONS,
    capture_audio,
    capture_email,
    capture_pdf,
)
from .chunker import chunk_document, load_markdown_document
from .config import SecondBrainConfig, get_graph_store, init_llm_and_embeddings, load_config
from .embeddings import EmbeddingProvider, create_embedding_provider
from .models import CapturedDocument, IngestReport
from .schema import build_kg_extractor
from .vector_store import VectorStore, create_vector_store

SUPPORTED_INGEST_EXTS = NOTE_EXTENSIONS | {".pdf"} | EMAIL_EXTENSIONS | AUDIO_EXTENSIONS


def _discover_documents(
    data_path: Path, config: SecondBrainConfig
) -> tuple[List[CapturedDocument], List[str]]:
    docs: List[CapturedDocument] = []
    errors: List[str] = []

    files = sorted(
        p for p in data_path.rglob("*")
        if p.is_file()
        and not any(part.startswith(".") for part in p.relative_to(data_path).parts)
        and p.suffix.lower() in SUPPORTED_INGEST_EXTS
    )

    for file_path in files:
        ext = file_path.suffix.lower()
        try:
            if ext in NOTE_EXTENSIONS:
                docs.append(load_markdown_document(file_path))
            elif ext == ".pdf":
                docs.append(capture_pdf(file_path, config=config, save=False))
            elif ext in EMAIL_EXTENSIONS:
                docs.extend(capture_email(file_path, config=config, save=False))
            elif ext in AUDIO_EXTENSIONS:
                docs.append(capture_audio(file_path, config=config, save=False))
        except Exception as exc:
            errors.append(f"{file_path.name}: {exc}")

    return docs, errors


def index_document(
    doc: CapturedDocument,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> int:
    """Chunk, embed, and upsert a single CapturedDocument immediately into the Vector DB."""
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)

    chunks = chunk_document(doc, chunk_size=cfg.chunk_size, chunk_overlap=cfg.chunk_overlap)
    if not chunks:
        return 0
    vectors = emb.embed_texts([c.embed_text for c in chunks])
    vs.upsert_document(doc=doc, chunks=chunks, embeddings=vectors, embed_model=emb.model_id)
    return len(chunks)


def ingest_neo4j_graph(data_dir: str | Path) -> None:
    """Optional Stage 2b: populate Neo4j PropertyGraphIndex for multi-hop Knowledge Graph queries."""
    from llama_index.core import PropertyGraphIndex, SimpleDirectoryReader

    init_llm_and_embeddings()
    data_path = Path(data_dir)
    docs = SimpleDirectoryReader(
        input_dir=str(data_path),
        recursive=True,
        required_exts=[".md", ".txt", ".pdf"],
    ).load_data()
    if not docs:
        return
    graph_store = get_graph_store()
    kg_extractor = build_kg_extractor(strict=True)
    PropertyGraphIndex.from_documents(
        docs,
        property_graph_store=graph_store,
        kg_extractors=[kg_extractor],
        show_progress=True,
    )


def ingest_directory(
    data_dir: Optional[str | Path] = None,
    config: Optional[SecondBrainConfig] = None,
    force: bool = False,
    prune_deleted: bool = True,
    with_graph: Optional[bool] = None,
) -> IngestReport:
    """Organize & Embed pipeline: scan directory -> chunk -> embed -> upsert Vector DB (idempotent)."""
    cfg = config or load_config()
    target_dir = Path(data_dir) if data_dir is not None else cfg.data_dir
    if not target_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {target_dir.resolve()}")

    embedder = create_embedding_provider(cfg)
    store = create_vector_store(cfg, vector_size=embedder.dimension)
    existing_hashes = {} if force else store.get_document_hashes()

    docs, errors = _discover_documents(target_dir, cfg)
    report = IngestReport(
        scanned_files=len(docs),
        backend=store.backend_name,
        embed_model=embedder.model_id,
        errors=errors,
    )

    seen_doc_ids: Set[str] = set()
    for doc in docs:
        seen_doc_ids.add(doc.doc_id)
        if not force and existing_hashes.get(doc.doc_id) == doc.content_hash:
            report.skipped_unchanged += 1
            continue

        chunks = chunk_document(doc, chunk_size=cfg.chunk_size, chunk_overlap=cfg.chunk_overlap)
        if not chunks:
            continue
        vectors = embedder.embed_texts([c.embed_text for c in chunks])
        store.upsert_document(doc=doc, chunks=chunks, embeddings=vectors, embed_model=embedder.model_id)
        report.indexed_docs += 1
        report.total_chunks += len(chunks)

    if prune_deleted and existing_hashes:
        stale_ids = set(existing_hashes.keys()) - seen_doc_ids
        for stale_id in stale_ids:
            store.delete_document(stale_id)
            report.deleted_stale += 1

    use_graph = cfg.graph_enabled if with_graph is None else with_graph
    if use_graph:
        try:
            ingest_neo4j_graph(target_dir)
            report.graph_indexed = True
        except Exception as exc:
            report.errors.append(f"Neo4j graph ingest skipped/failed: {exc}")

    return report
