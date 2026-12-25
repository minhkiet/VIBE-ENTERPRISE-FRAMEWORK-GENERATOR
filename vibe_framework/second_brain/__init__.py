"""
Second Brain — 4-Stage Personal RAG, Token-Saving Advisor & Anti-Repetition Engine.

Integrated into Vibe Enterprise Framework to:
1. Save tokens via compact, budgeted semantic + FTS5 BM25 retrieval.
2. Increase factual accuracy via strict [1][2] citations and source freshness verification.
3. Proactively suggest grounded context to AI assistants while preventing duplicate storage
   and repeated chunk delivery within a session.
"""

from __future__ import annotations

from .advisor import (
    get_chunk_details,
    remember_if_novel,
    run_memory_hygiene,
    suggest_for_ai,
    supersede_knowledge,
    verify_claim,
)
from .hooks import extract_distillable_decisions, handle_pre_compact, handle_user_prompt_submit
from .capture import (
    capture_audio,
    capture_email,
    capture_file,
    capture_logseq,
    capture_note,
    capture_notion_api,
    capture_notion_export,
    capture_obsidian,
    capture_pdf,
    capture_url,
)
from .chunker import chunk_document, load_markdown_document
from .config import SecondBrainConfig, load_config
from .embeddings import (
    EmbeddingProvider,
    FastEmbedProvider,
    LocalHybridEmbedder,
    OllamaEmbeddingProvider,
    OpenAIEmbeddingProvider,
    create_embedding_provider,
)
from .ingest import index_document, ingest_directory
from .models import (
    AISuggestionItem,
    AISuggestionResult,
    CapturedDocument,
    DocumentChunk,
    IngestReport,
    NoveltyCheckResult,
    RAGResponse,
    RetrieveResult,
    SearchHit,
)
from .retrieve import query_second_brain, retrieve_context
from .synthesize import NO_CONTEXT_MESSAGE, synthesize_answer
from .vector_store import QdrantVectorStore, SQLiteVectorStore, VectorStore, create_vector_store

__all__ = [
    "SecondBrainConfig",
    "load_config",
    "CapturedDocument",
    "DocumentChunk",
    "SearchHit",
    "RetrieveResult",
    "RAGResponse",
    "IngestReport",
    "AISuggestionItem",
    "AISuggestionResult",
    "NoveltyCheckResult",
    "EmbeddingProvider",
    "FastEmbedProvider",
    "LocalHybridEmbedder",
    "OpenAIEmbeddingProvider",
    "OllamaEmbeddingProvider",
    "create_embedding_provider",
    "VectorStore",
    "SQLiteVectorStore",
    "QdrantVectorStore",
    "create_vector_store",
    "capture_note",
    "capture_pdf",
    "capture_url",
    "capture_email",
    "capture_audio",
    "capture_obsidian",
    "capture_logseq",
    "capture_notion_export",
    "capture_notion_api",
    "capture_file",
    "chunk_document",
    "load_markdown_document",
    "index_document",
    "ingest_directory",
    "retrieve_context",
    "query_second_brain",
    "synthesize_answer",
    "NO_CONTEXT_MESSAGE",
    "suggest_for_ai",
    "get_chunk_details",
    "remember_if_novel",
    "supersede_knowledge",
    "run_memory_hygiene",
    "verify_claim",
    "extract_distillable_decisions",
    "handle_user_prompt_submit",
    "handle_pre_compact",
]
