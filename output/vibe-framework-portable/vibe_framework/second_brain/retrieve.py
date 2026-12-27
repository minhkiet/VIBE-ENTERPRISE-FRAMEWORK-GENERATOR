from __future__ import annotations

from typing import Any, Dict, List, Optional

from .config import SecondBrainConfig, get_graph_store, init_llm_and_embeddings, load_config
from .embeddings import EmbeddingProvider, create_embedding_provider
from .models import RetrieveResult
from .vector_store import VectorStore, create_vector_store


def _retrieve_neo4j_context(question: str, similarity_top_k: int = 3, path_depth: int = 2) -> List[str]:
    """Optional multi-hop GraphRAG retrieval via Neo4j PropertyGraphIndex."""
    from llama_index.core import PropertyGraphIndex, Settings
    from llama_index.core.indices.property_graph import (
        LLMSynonymRetriever,
        VectorContextRetriever,
    )

    init_llm_and_embeddings()
    graph_store = get_graph_store()
    index = PropertyGraphIndex.from_existing(
        property_graph_store=graph_store,
        llm=Settings.llm,
        embed_model=Settings.embed_model,
    )

    vector_retriever = VectorContextRetriever(
        index.property_graph_store,
        embed_model=Settings.embed_model,
        similarity_top_k=similarity_top_k,
        path_depth=path_depth,
    )
    graph_retriever = LLMSynonymRetriever(
        index.property_graph_store,
        llm=Settings.llm,
        include_text=True,
        path_depth=path_depth,
    )

    nodes = vector_retriever.retrieve(question) + graph_retriever.retrieve(question)
    seen = set()
    contexts: List[str] = []
    for node in nodes:
        text = node.get_content().strip()
        if text and text not in seen:
            seen.add(text)
            contexts.append(text)
    return contexts[: similarity_top_k * 2]


def retrieve_context(
    question: str,
    top_k: Optional[int] = None,
    source_type: Optional[str] = None,
    source_system: Optional[str] = None,
    tags: Optional[List[str]] = None,
    min_score: Optional[float] = None,
    hybrid_alpha: Optional[float] = None,
    mmr_lambda: Optional[float] = None,
    rrf_k: Optional[int] = None,
    path_depth: int = 2,
    use_graph: Optional[bool] = None,
    config: Optional[SecondBrainConfig] = None,
    embedder: Optional[EmbeddingProvider] = None,
    store: Optional[VectorStore] = None,
) -> RetrieveResult:
    """Stage 3 — Retrieve: embed query -> semantic + hybrid BM25 (RRF + MMR) -> optional GraphRAG."""
    cfg = config or load_config()
    emb = embedder or create_embedding_provider(cfg)
    vs = store or create_vector_store(cfg, vector_size=emb.dimension)

    k = top_k if top_k is not None else cfg.default_top_k
    threshold = min_score if min_score is not None else cfg.min_score
    alpha = hybrid_alpha if hybrid_alpha is not None else cfg.hybrid_alpha
    lam = cfg.mmr_lambda if mmr_lambda is None else mmr_lambda
    rk = cfg.rrf_k if rrf_k is None else rrf_k

    query_vector = emb.embed_query(question)
    hits = vs.search(
        query=question,
        query_vector=query_vector,
        top_k=k,
        source_type=source_type,
        source_system=source_system,
        tags=tags,
        min_score=threshold,
        hybrid_alpha=alpha,
        mmr_lambda=lam,
        rrf_k=rk,
    )

    graph_context: List[str] = []
    enable_graph = cfg.graph_enabled if use_graph is None else use_graph
    if enable_graph:
        try:
            graph_context = _retrieve_neo4j_context(
                question=question,
                similarity_top_k=k,
                path_depth=path_depth,
            )
        except Exception:
            graph_context = []

    return RetrieveResult(
        query=question,
        hits=hits,
        graph_context=graph_context,
        backend=vs.backend_name,
        embed_model=emb.model_id,
    )


def query_second_brain(
    question: str,
    similarity_top_k: int = 5,
    path_depth: int = 2,
    source_type: Optional[str] = None,
    source_system: Optional[str] = None,
    tags: Optional[List[str]] = None,
    config: Optional[SecondBrainConfig] = None,
) -> Dict[str, Any]:
    """Full Retrieve + Synthesize (RAG) query returning grounded answer, citations, and sources."""
    from .synthesize import synthesize_answer

    cfg = config or load_config()
    retrieved = retrieve_context(
        question=question,
        top_k=similarity_top_k,
        source_type=source_type,
        source_system=source_system,
        tags=tags,
        path_depth=path_depth,
        config=cfg,
    )
    rag = synthesize_answer(question=question, retrieved=retrieved, config=cfg)
    return {
        "answer": rag.answer,
        "citations": rag.citations,
        "sources": [
            f"{h.citation_label(i)} (score={h.score:.3f})\n{h.text}"
            for i, h in enumerate(retrieved.hits, start=1)
        ],
        "source_items": rag.sources,
        "graph_context": rag.graph_context,
        "grounded": rag.grounded,
        "llm_provider": rag.llm_provider,
        "llm_model": rag.llm_model,
        "vector_backend": rag.vector_backend,
    }
