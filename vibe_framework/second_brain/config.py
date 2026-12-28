from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    from dotenv import find_dotenv, load_dotenv
except ImportError:  # pragma: no cover - optional when running without python-dotenv
    find_dotenv = None

    def load_dotenv(*_args, **_kwargs) -> bool:
        return False


def _safe_load_dotenv() -> None:
    try:
        if find_dotenv is not None:
            dotenv_path = find_dotenv(usecwd=True)
            if dotenv_path:
                load_dotenv(dotenv_path=dotenv_path)
            return
        load_dotenv()
    except (AssertionError, OSError, RuntimeError):
        return


_safe_load_dotenv()


@dataclass(frozen=True)
class SecondBrainConfig:
    # Paths & Central Vault (Obsidian / Logseq / Notion compatible)
    data_dir: Path
    vault_dir: Path
    state_dir: Path
    vault_format: str  # "obsidian" | "logseq"

    # Chunking (Organize)
    chunk_size: int
    chunk_overlap: int

    # Embeddings & Vector DB
    embed_provider: str  # "openai" | "ollama" | "fastembed" | "auto-local" | "local"
    embed_model: str
    embed_dim: int
    vector_backend: str  # "sqlite" | "qdrant" | "neo4j"
    sqlite_db_path: Path
    qdrant_url: Optional[str]
    qdrant_api_key: Optional[str]
    qdrant_path: Path
    qdrant_collection: str

    # LLM Synthesis (RAG)
    llm_provider: str  # "openai" | "ollama" | "extractive"
    llm_model: str
    openai_api_key: Optional[str]
    openai_base_url: str
    ollama_base_url: str

    # Retrieval defaults
    default_top_k: int
    min_score: float
    hybrid_alpha: float  # weight of vector similarity vs lexical BM25 RRF

    # Token-saving, Ranking & Anti-repetition defaults
    suggest_max_tokens: int = 600
    suggest_detail_top_k: int = 2
    dedup_threshold: float = 0.88
    mmr_lambda: float = 0.75
    rrf_k: int = 60

    # Optional GraphRAG (Neo4j + LlamaIndex)
    graph_enabled: bool = False
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password123"

    # Optional External Capture Connectors
    notion_api_key: Optional[str] = None
    audio_transcribe_provider: str = "openai"  # "openai" | "local" | "sidecar"
    audio_transcribe_model: str = "whisper-1"


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def load_config(base_dir: Optional[str | Path] = None) -> SecondBrainConfig:
    env_root = (
        os.getenv("SECOND_BRAIN_ROOT")
        or os.getenv("WORKSPACE_ROOT")
        or os.getenv("CURSOR_WORKSPACE_ROOT")
    )
    root = Path(base_dir) if base_dir else (Path(env_root) if env_root else Path.cwd())
    state_dir = Path(os.getenv("SECOND_BRAIN_STATE_DIR") or os.getenv("STATE_DIR") or str(root / ".second_brain"))
    data_dir = Path(os.getenv("SECOND_BRAIN_DATA_DIR") or os.getenv("DATA_DIR") or str(state_dir / "data"))
    vault_dir = Path(os.getenv("SECOND_BRAIN_VAULT_DIR") or os.getenv("VAULT_DIR") or str(data_dir / "vault"))

    openai_key = os.getenv("OPENAI_API_KEY", "").strip() or None
    if openai_key in {"sk-your-key-here", "your-api-key"}:
        openai_key = None

    raw_llm_provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not raw_llm_provider:
        raw_llm_provider = "openai" if openai_key else "extractive"

    raw_embed_provider = os.getenv("EMBED_PROVIDER", "").strip().lower()
    if not raw_embed_provider:
        if raw_llm_provider == "ollama":
            raw_embed_provider = "ollama"
        elif openai_key and raw_llm_provider == "openai":
            raw_embed_provider = "openai"
        else:
            raw_embed_provider = "local"

    if raw_llm_provider == "ollama":
        llm_model = os.getenv("OLLAMA_LLM_MODEL", "qwen2.5:7b")
    elif raw_llm_provider == "openai":
        llm_model = os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini")
    else:
        llm_model = "extractive-local"

    if raw_embed_provider == "ollama":
        embed_model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        default_dim = 768
    elif raw_embed_provider == "openai":
        embed_model = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
        default_dim = 1536
    elif raw_embed_provider in {"fastembed", "auto-local"}:
        embed_model = os.getenv("FASTEMBED_MODEL", "intfloat/multilingual-e5-small")
        default_dim = 384
    else:
        embed_model = os.getenv("LOCAL_EMBED_MODEL", "local-hybrid-hash-v1")
        default_dim = 512

    vector_backend = os.getenv("VECTOR_BACKEND", "sqlite").strip().lower()
    graph_enabled = _env_bool("GRAPH_ENABLED", vector_backend == "neo4j")

    return SecondBrainConfig(
        data_dir=data_dir,
        vault_dir=vault_dir,
        state_dir=state_dir,
        vault_format=os.getenv("VAULT_FORMAT", "obsidian").strip().lower(),
        chunk_size=int(os.getenv("CHUNK_SIZE", "600")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "100")),
        embed_provider=raw_embed_provider,
        embed_model=embed_model,
        embed_dim=int(os.getenv("EMBED_DIM", str(default_dim))),
        vector_backend=vector_backend,
        sqlite_db_path=Path(
            os.getenv("SQLITE_DB_PATH", str(state_dir / "vectors.db"))
        ),
        qdrant_url=os.getenv("QDRANT_URL", "").strip() or None,
        qdrant_api_key=os.getenv("QDRANT_API_KEY", "").strip() or None,
        qdrant_path=Path(os.getenv("QDRANT_PATH", str(state_dir / "qdrant"))),
        qdrant_collection=os.getenv("QDRANT_COLLECTION", "second_brain_chunks"),
        llm_provider=raw_llm_provider,
        llm_model=llm_model,
        openai_api_key=openai_key,
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        default_top_k=int(os.getenv("RETRIEVE_TOP_K", "5")),
        min_score=float(os.getenv("RETRIEVE_MIN_SCORE", "0.08")),
        hybrid_alpha=float(os.getenv("HYBRID_ALPHA", "0.7")),
        suggest_max_tokens=int(os.getenv("SECOND_BRAIN_SUGGEST_MAX_TOKENS", "600")),
        suggest_detail_top_k=int(os.getenv("SECOND_BRAIN_DETAIL_TOP_K", "2")),
        dedup_threshold=float(os.getenv("SECOND_BRAIN_DEDUP_THRESHOLD", "0.88")),
        mmr_lambda=float(os.getenv("SECOND_BRAIN_MMR_LAMBDA", "0.75")),
        rrf_k=int(os.getenv("SECOND_BRAIN_RRF_K", "60")),
        graph_enabled=graph_enabled,
        neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        neo4j_user=os.getenv("NEO4J_USER", "neo4j"),
        neo4j_password=os.getenv("NEO4J_PASSWORD", "password123"),
        notion_api_key=os.getenv("NOTION_API_KEY", "").strip() or None,
        audio_transcribe_provider=os.getenv("AUDIO_TRANSCRIBE_PROVIDER", "openai").strip().lower(),
        audio_transcribe_model=os.getenv("AUDIO_TRANSCRIBE_MODEL", "whisper-1"),
    )


# ---------------------------------------------------------------------------
# Optional LlamaIndex + Neo4j helpers (used when GRAPH_ENABLED=true)
# ---------------------------------------------------------------------------
def init_llm_and_embeddings() -> None:
    from llama_index.core import Settings

    cfg = load_config()
    if cfg.llm_provider == "ollama":
        from llama_index.embeddings.ollama import OllamaEmbedding
        from llama_index.llms.ollama import Ollama

        Settings.llm = Ollama(
            model=cfg.llm_model,
            base_url=cfg.ollama_base_url,
            temperature=0.0,
            request_timeout=120.0,
        )
        Settings.embed_model = OllamaEmbedding(
            model_name=cfg.embed_model,
            base_url=cfg.ollama_base_url,
        )
    else:
        from llama_index.embeddings.openai import OpenAIEmbedding
        from llama_index.llms.openai import OpenAI

        if not cfg.openai_api_key:
            raise ValueError("OPENAI_API_KEY is missing in .env")

        Settings.llm = OpenAI(
            model=cfg.llm_model,
            temperature=0.0,
        )
        Settings.embed_model = OpenAIEmbedding(
            model=cfg.embed_model,
        )


def verify_neo4j_connection() -> None:
    from neo4j import GraphDatabase

    cfg = load_config()
    driver = GraphDatabase.driver(cfg.neo4j_uri, auth=(cfg.neo4j_user, cfg.neo4j_password))
    try:
        driver.verify_connectivity()
    finally:
        driver.close()


def get_graph_store():
    from llama_index.graph_stores.neo4j import Neo4jPropertyGraphStore

    cfg = load_config()
    verify_neo4j_connection()
    return Neo4jPropertyGraphStore(
        username=cfg.neo4j_user,
        password=cfg.neo4j_password,
        url=cfg.neo4j_uri,
    )
