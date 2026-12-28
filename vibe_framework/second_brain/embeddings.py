from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from abc import ABC, abstractmethod
from typing import List, Optional

from .config import SecondBrainConfig, load_config

TOKEN_RE = re.compile(r"[a-zA-Z0-9\u00C0-\u024F\u1E00-\u1EFF]+")


def fold_vietnamese(text: str) -> str:
    """Fold Vietnamese diacritics so queries match with or without accents."""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def tokenize_multilingual(text: str) -> List[str]:
    lower = text.lower()
    raw_tokens = TOKEN_RE.findall(lower)
    folded_tokens = TOKEN_RE.findall(fold_vietnamese(lower))
    raw_set = set(raw_tokens)
    return raw_tokens + [t for t in folded_tokens if t not in raw_set]


class EmbeddingProvider(ABC):
    model_id: str
    dimension: int

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]


class LocalHybridEmbedder(EmbeddingProvider):
    """Zero-dependency dense L2-normalized embedder supporting Vietnamese & English offline.

    Combines exact tokens, accent-folded tokens, word bigrams, and character 3-4 grams via
    signed feature hashing so semantic/morphological overlap maps cleanly to cosine similarity.
    """

    def __init__(self, dimension: int = 512, model_id: str = "local-hybrid-hash-v1") -> None:
        self.dimension = dimension
        self.model_id = model_id

    def _hash_feature(self, feature: str) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        idx = val % self.dimension
        sign = 1.0 if ((val >> 63) & 1) == 0 else -1.0
        return idx, sign

    def _embed_one(self, text: str) -> List[float]:
        vec = [0.0] * self.dimension
        lower = text.lower()
        raw_words = TOKEN_RE.findall(lower)
        folded_words = TOKEN_RE.findall(fold_vietnamese(lower))

        for w in raw_words:
            idx, sign = self._hash_feature(f"w:{w}")
            vec[idx] += sign * 2.2
        for w in folded_words:
            idx, sign = self._hash_feature(f"wf:{w}")
            vec[idx] += sign * 1.8

        for seq, prefix, weight in ((raw_words, "bg", 2.0), (folded_words, "bgf", 1.5)):
            for i in range(len(seq) - 1):
                idx, sign = self._hash_feature(f"{prefix}:{seq[i]}_{seq[i+1]}")
                vec[idx] += sign * weight

        for w in folded_words:
            if len(w) >= 3:
                padded = f"<{w}>"
                for n in (3, 4):
                    for i in range(len(padded) - n + 1):
                        idx, sign = self._hash_feature(f"c{n}:{padded[i:i+n]}")
                        vec[idx] += sign * 0.45

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            inv = 1.0 / norm
            vec = [v * inv for v in vec]
        return vec

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        return [self._embed_one(t) for t in texts]


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """Calls OpenAI (or any OpenAI-compatible /embeddings endpoint) over HTTP."""

    def __init__(
        self,
        api_key: str,
        model_id: str = "text-embedding-3-small",
        base_url: str = "https://api.openai.com/v1",
        dimension: int = 1536,
        batch_size: int = 64,
    ) -> None:
        self.api_key = api_key
        self.model_id = model_id
        self.base_url = base_url.rstrip("/")
        self.dimension = dimension
        self.batch_size = batch_size

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        import httpx

        if not texts:
            return []

        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        vectors: List[List[float]] = []
        with httpx.Client(timeout=60.0) as client:
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i : i + self.batch_size]
                resp = client.post(
                    url,
                    headers=headers,
                    json={"model": self.model_id, "input": batch},
                )
                resp.raise_for_status()
                data = resp.json().get("data", [])
                data.sort(key=lambda item: item.get("index", 0))
                for item in data:
                    emb = [float(x) for x in item["embedding"]]
                    self.dimension = len(emb)
                    vectors.append(emb)
        return vectors


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Calls local Ollama embedding API (/api/embed with fallback to /api/embeddings)."""

    def __init__(
        self,
        model_id: str = "nomic-embed-text",
        base_url: str = "http://localhost:11434",
        dimension: int = 768,
    ) -> None:
        self.model_id = model_id
        self.base_url = base_url.rstrip("/")
        self.dimension = dimension

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        import httpx

        if not texts:
            return []

        with httpx.Client(timeout=120.0) as client:
            resp = client.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model_id, "input": texts},
            )
            if resp.status_code == 404:
                vectors: List[List[float]] = []
                for text in texts:
                    legacy = client.post(
                        f"{self.base_url}/api/embeddings",
                        json={"model": self.model_id, "prompt": text},
                    )
                    legacy.raise_for_status()
                    emb = [float(x) for x in legacy.json()["embedding"]]
                    self.dimension = len(emb)
                    vectors.append(emb)
                return vectors

            resp.raise_for_status()
            embeddings = resp.json().get("embeddings", [])
            vectors = [[float(x) for x in emb] for emb in embeddings]
            if vectors:
                self.dimension = len(vectors[0])
            return vectors


class FastEmbedProvider(EmbeddingProvider):
    """
    Offline multilingual dense embedding provider powered by ONNX (`fastembed`).

    Default model `intfloat/multilingual-e5-small` (384-dim) handles Vietnamese & English
    semantic synonyms offline without PyTorch or external API calls.
    """

    def __init__(
        self,
        model_id: str = "intfloat/multilingual-e5-small",
        dimension: int = 384,
        cache_dir: Optional[str] = None,
        _model_instance: Optional[object] = None,
    ) -> None:
        self.model_id = model_id
        self.dimension = dimension
        self.cache_dir = cache_dir
        self._model = _model_instance

    def _get_model(self):
        if self._model is not None:
            return self._model
        try:
            from fastembed import TextEmbedding  # type: ignore
        except ImportError as exc:
            raise ImportError(
                "FastEmbedProvider requires the optional `fastembed` package. "
                "Install it via `pip install fastembed` or set EMBED_PROVIDER=local."
            ) from exc
        kwargs = {"model_name": self.model_id}
        if self.cache_dir:
            kwargs["cache_dir"] = self.cache_dir
        self._model = TextEmbedding(**kwargs)
        return self._model

    @staticmethod
    def is_available() -> bool:
        try:
            import fastembed  # type: ignore  # noqa: F401
            return True
        except ImportError:
            return False

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        model = self._get_model()
        # E5 multilingual models perform best with passage:/query: prefixes
        prefixed = (
            [f"passage: {t}" if not t.startswith(("passage:", "query:")) else t for t in texts]
            if "e5" in self.model_id.lower()
            else texts
        )
        vectors = [[float(x) for x in emb] for emb in model.embed(prefixed)]
        if vectors:
            self.dimension = len(vectors[0])
        return vectors

    def embed_query(self, text: str) -> List[float]:
        model = self._get_model()
        query_text = (
            f"query: {text}"
            if "e5" in self.model_id.lower() and not text.startswith(("query:", "passage:"))
            else text
        )
        vectors = [[float(x) for x in emb] for emb in model.embed([query_text])]
        if vectors:
            self.dimension = len(vectors[0])
            return vectors[0]
        return [0.0] * self.dimension


def create_embedding_provider(config: Optional[SecondBrainConfig] = None) -> EmbeddingProvider:
    cfg = config or load_config()
    if cfg.embed_provider == "openai":
        if not cfg.openai_api_key:
            return LocalHybridEmbedder(dimension=cfg.embed_dim)
        return OpenAIEmbeddingProvider(
            api_key=cfg.openai_api_key,
            model_id=cfg.embed_model,
            base_url=cfg.openai_base_url,
            dimension=cfg.embed_dim,
        )
    if cfg.embed_provider == "ollama":
        return OllamaEmbeddingProvider(
            model_id=cfg.embed_model,
            base_url=cfg.ollama_base_url,
            dimension=cfg.embed_dim,
        )
    if cfg.embed_provider == "fastembed":
        return FastEmbedProvider(
            model_id=cfg.embed_model,
            dimension=cfg.embed_dim,
            cache_dir=str(cfg.state_dir / "fastembed_cache"),
        )
    if cfg.embed_provider == "auto-local":
        if FastEmbedProvider.is_available():
            return FastEmbedProvider(
                model_id=cfg.embed_model,
                dimension=cfg.embed_dim,
                cache_dir=str(cfg.state_dir / "fastembed_cache"),
            )
        return LocalHybridEmbedder(dimension=512, model_id="local-hybrid-hash-v1")
    return LocalHybridEmbedder(dimension=cfg.embed_dim, model_id=cfg.embed_model)
