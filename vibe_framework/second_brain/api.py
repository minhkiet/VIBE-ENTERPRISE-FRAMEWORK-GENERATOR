from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from .advisor import remember_if_novel, suggest_for_ai, verify_claim
from .capture import (
    capture_file,
    capture_logseq,
    capture_note,
    capture_notion_api,
    capture_notion_export,
    capture_obsidian,
    capture_url,
)
from .config import SecondBrainConfig, load_config
from .embeddings import create_embedding_provider
from .ingest import index_document, ingest_directory
from .retrieve import retrieve_context
from .synthesize import synthesize_answer
from .vector_store import create_vector_store


def create_app(config: Optional[SecondBrainConfig] = None):
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field

    class CaptureNoteRequest(BaseModel):
        title: str = Field(..., min_length=1)
        content: str = Field(..., min_length=1)
        tags: List[str] = Field(default_factory=list)
        source_system: str = Field(default="vault")
        author: Optional[str] = None
        auto_index: bool = True

    class CaptureUrlRequest(BaseModel):
        url: str = Field(..., min_length=8)
        title: Optional[str] = None
        tags: List[str] = Field(default_factory=list)
        auto_index: bool = True

    class CaptureFileRequest(BaseModel):
        path: str = Field(..., min_length=1)
        tags: List[str] = Field(default_factory=list)
        auto_index: bool = True

    class CaptureHubRequest(BaseModel):
        hub: Literal["obsidian", "logseq", "notion_export", "notion_api"]
        path: Optional[str] = None
        page_id: Optional[str] = None
        database_id: Optional[str] = None
        auto_index: bool = True

    class IngestRequest(BaseModel):
        data_dir: Optional[str] = None
        force: bool = False
        prune_deleted: bool = True
        with_graph: Optional[bool] = None

    class SearchRequest(BaseModel):
        query: str = Field(..., min_length=1)
        top_k: Optional[int] = Field(default=None, ge=1, le=50)
        source_type: Optional[str] = None
        source_system: Optional[str] = None
        tags: Optional[List[str]] = None
        min_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
        use_graph: Optional[bool] = None

    class SuggestRequest(BaseModel):
        query: str = Field(..., min_length=1)
        max_tokens: Optional[int] = Field(default=None, ge=100, le=4000)
        top_k: Optional[int] = Field(default=None, ge=1, le=20)
        session_id: Optional[str] = None
        skip_seen: bool = True
        source_type: Optional[str] = None
        source_system: Optional[str] = None
        tags: Optional[List[str]] = None

    class RememberRequest(BaseModel):
        title: str = Field(..., min_length=1)
        content: str = Field(..., min_length=1)
        tags: List[str] = Field(default_factory=list)
        source_type: str = Field(default="decision")
        source_system: str = Field(default="ai-session")
        dedup_threshold: Optional[float] = Field(default=None, ge=0.5, le=1.0)
        force: bool = False

    class VerifyRequest(BaseModel):
        claim: str = Field(..., min_length=1)
        top_k: int = Field(default=5, ge=1, le=20)
        min_confidence: float = Field(default=0.22, ge=0.0, le=1.0)
        source_type: Optional[str] = None
        tags: Optional[List[str]] = None

    app = FastAPI(
        title="Second Brain AI Assistant API",
        description="4-Stage Personal Knowledge RAG + AI Advisor (Token Saving, Grounded Verification, Anti-Repetition)",
        version="2.1.0",
    )

    def _cfg() -> SecondBrainConfig:
        return config or load_config()

    @app.get("/health")
    def health() -> Dict[str, Any]:
        cfg = _cfg()
        return {
            "status": "ok",
            "vector_backend": cfg.vector_backend,
            "embed_provider": cfg.embed_provider,
            "llm_provider": cfg.llm_provider,
            "graph_enabled": cfg.graph_enabled,
        }

    @app.get("/stats")
    def stats() -> Dict[str, Any]:
        cfg = _cfg()
        emb = create_embedding_provider(cfg)
        store = create_vector_store(cfg, vector_size=emb.dimension)
        data = store.stats()
        data["vault_dir"] = str(cfg.vault_dir)
        data["embed_provider"] = cfg.embed_provider
        data["llm_provider"] = cfg.llm_provider
        return data

    @app.post("/suggest")
    def api_suggest(req: SuggestRequest) -> Dict[str, Any]:
        cfg = _cfg()
        res = suggest_for_ai(
            query=req.query,
            max_tokens=req.max_tokens,
            top_k=req.top_k,
            session_id=req.session_id,
            skip_seen=req.skip_seen,
            source_type=req.source_type,
            source_system=req.source_system,
            tags=req.tags,
            config=cfg,
        )
        return res.to_dict()

    @app.post("/remember")
    def api_remember(req: RememberRequest) -> Dict[str, Any]:
        cfg = _cfg()
        res = remember_if_novel(
            title=req.title,
            content=req.content,
            tags=req.tags,
            source_type=req.source_type,
            source_system=req.source_system,
            dedup_threshold=req.dedup_threshold,
            force=req.force,
            config=cfg,
        )
        return res.to_dict()

    @app.post("/verify")
    def api_verify(req: VerifyRequest) -> Dict[str, Any]:
        cfg = _cfg()
        return verify_claim(
            claim=req.claim,
            top_k=req.top_k,
            min_confidence=req.min_confidence,
            source_type=req.source_type,
            tags=req.tags,
            config=cfg,
        )

    @app.post("/capture/note")
    def api_capture_note(req: CaptureNoteRequest) -> Dict[str, Any]:
        cfg = _cfg()
        doc = capture_note(
            title=req.title,
            content=req.content,
            tags=req.tags,
            source_system=req.source_system,
            author=req.author,
            config=cfg,
            save=True,
        )
        chunks = index_document(doc, config=cfg) if req.auto_index else 0
        return {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "vault_path": doc.vault_path,
            "tags": doc.tags,
            "indexed_chunks": chunks,
        }

    @app.post("/capture/url")
    def api_capture_url(req: CaptureUrlRequest) -> Dict[str, Any]:
        cfg = _cfg()
        try:
            doc = capture_url(
                url=req.url,
                tags=req.tags,
                title_override=req.title,
                config=cfg,
                save=True,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        chunks = index_document(doc, config=cfg) if req.auto_index else 0
        return {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "vault_path": doc.vault_path,
            "tags": doc.tags,
            "indexed_chunks": chunks,
        }

    @app.post("/capture/file")
    def api_capture_file(req: CaptureFileRequest) -> Dict[str, Any]:
        cfg = _cfg()
        try:
            docs = capture_file(req.path, tags=req.tags, config=cfg, save=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        total_chunks = sum(index_document(d, config=cfg) for d in docs) if req.auto_index else 0
        return {
            "captured_docs": len(docs),
            "doc_ids": [d.doc_id for d in docs],
            "vault_paths": [d.vault_path for d in docs],
            "indexed_chunks": total_chunks,
        }

    @app.post("/capture/hub")
    def api_capture_hub(req: CaptureHubRequest) -> Dict[str, Any]:
        cfg = _cfg()
        try:
            if req.hub == "obsidian":
                if not req.path:
                    raise ValueError("path is required for obsidian")
                docs = capture_obsidian(req.path, config=cfg, save=True)
            elif req.hub == "logseq":
                if not req.path:
                    raise ValueError("path is required for logseq")
                docs = capture_logseq(req.path, config=cfg, save=True)
            elif req.hub == "notion_export":
                if not req.path:
                    raise ValueError("path is required for notion_export")
                docs = capture_notion_export(req.path, config=cfg, save=True)
            else:
                docs = capture_notion_api(
                    page_id=req.page_id,
                    database_id=req.database_id,
                    config=cfg,
                    save=True,
                )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        total_chunks = sum(index_document(d, config=cfg) for d in docs) if req.auto_index else 0
        return {
            "hub": req.hub,
            "captured_docs": len(docs),
            "indexed_chunks": total_chunks,
        }

    @app.post("/ingest")
    def api_ingest(req: IngestRequest) -> Dict[str, Any]:
        cfg = _cfg()
        try:
            report = ingest_directory(
                data_dir=req.data_dir,
                config=cfg,
                force=req.force,
                prune_deleted=req.prune_deleted,
                with_graph=req.with_graph,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return report.to_dict()

    @app.post("/search")
    def api_search(req: SearchRequest) -> Dict[str, Any]:
        cfg = _cfg()
        retrieved = retrieve_context(
            question=req.query,
            top_k=req.top_k,
            source_type=req.source_type,
            source_system=req.source_system,
            tags=req.tags,
            min_score=req.min_score,
            use_graph=req.use_graph,
            config=cfg,
        )
        return {
            "query": retrieved.query,
            "backend": retrieved.backend,
            "embed_model": retrieved.embed_model,
            "hits": [h.to_dict() for h in retrieved.hits],
            "graph_context": retrieved.graph_context,
            "formatted_context": retrieved.format_context(),
        }

    @app.post("/ask")
    def api_ask(req: SearchRequest) -> Dict[str, Any]:
        cfg = _cfg()
        retrieved = retrieve_context(
            question=req.query,
            top_k=req.top_k,
            source_type=req.source_type,
            source_system=req.source_system,
            tags=req.tags,
            min_score=req.min_score,
            use_graph=req.use_graph,
            config=cfg,
        )
        rag = synthesize_answer(question=req.query, retrieved=retrieved, config=cfg)
        return rag.to_dict()

    return app
