from __future__ import annotations

import re
from typing import List, Optional

from .config import SecondBrainConfig, load_config
from .embeddings import tokenize_multilingual
from .models import RAGResponse, RetrieveResult

GROUNDED_SYSTEM_PROMPT = """Bạn là AI Trợ lý Bộ Não Thứ 2 (Second Brain Personal RAG Assistant).
NHIỆM VỤ: Tổng hợp câu trả lời chính xác DỰA HOÀN TOÀN vào các đoạn ngữ cảnh cá nhân được cung cấp trong <context>.

QUY TẮC BẮT BUỘC (CHỐNG BỊA ĐẶT / ANTI-HALLUCINATION):
1. CHỈ sử dụng thông tin có thật trong <context>. Tuyệt đối KHÔNG tự suy diễn, bịa đặt hoặc dùng kiến thức ngoài để lấp chỗ trống.
2. Mọi khẳng định quan trọng phải gắn trích dẫn nguồn theo định dạng [1], [2],... khớp với số thứ tự trong <context>.
3. Nếu <context> không đủ dữ liệu để trả lời toàn bộ hoặc một phần câu hỏi, hãy nói rõ phần nào không có trong dữ liệu cá nhân.
4. Trả lời bằng ngôn ngữ của câu hỏi, ngắn gọn, có cấu trúc rõ ràng."""

NO_CONTEXT_MESSAGE = (
    "Không tìm thấy dữ liệu phù hợp trong Bộ Não Thứ 2 để trả lời câu hỏi này. "
    "Hãy kiểm tra lại từ khóa hoặc bổ sung ghi chú/tài liệu liên quan vào kho tri thức."
)

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?。！？\n])\s+")


def _call_openai_chat(
    question: str,
    context_text: str,
    cfg: SecondBrainConfig,
) -> str:
    import httpx

    if not cfg.openai_api_key:
        raise ValueError("OPENAI_API_KEY is missing")

    url = f"{cfg.openai_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": cfg.llm_model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": GROUNDED_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"<context>\n{context_text}\n</context>\n\nCâu hỏi: {question}",
            },
        ],
    }
    with httpx.Client(timeout=90.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return str(data["choices"][0]["message"]["content"]).strip()


def _call_ollama_chat(
    question: str,
    context_text: str,
    cfg: SecondBrainConfig,
) -> str:
    import httpx

    payload = {
        "model": cfg.llm_model,
        "stream": False,
        "options": {"temperature": 0.0},
        "messages": [
            {"role": "system", "content": GROUNDED_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"<context>\n{context_text}\n</context>\n\nCâu hỏi: {question}",
            },
        ],
    }
    with httpx.Client(timeout=120.0) as client:
        resp = client.post(f"{cfg.ollama_base_url}/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()
        return str(data.get("message", {}).get("content", "")).strip()


def _extractive_grounded_answer(question: str, retrieved: RetrieveResult) -> str:
    """Offline zero-hallucination synthesizer that extracts and cites the highest-matching facts."""
    q_tokens = set(tokenize_multilingual(question))
    bullets: List[str] = []

    for idx, hit in enumerate(retrieved.hits, start=1):
        raw_sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(hit.text) if s.strip()]
        if not raw_sentences:
            continue
        ranked = sorted(
            raw_sentences,
            key=lambda s: len(q_tokens & set(tokenize_multilingual(s))),
            reverse=True,
        )
        selected = " ".join(ranked[:2])
        bullets.append(f"- {selected} [{idx}]")

    if retrieved.graph_context:
        for item in retrieved.graph_context[:3]:
            bullets.append(f"- (Graph) {item}")

    if not bullets:
        return NO_CONTEXT_MESSAGE

    return "Tổng hợp trực tiếp từ Bộ Não Thứ 2:\n" + "\n".join(bullets)


def synthesize_answer(
    question: str,
    retrieved: RetrieveResult,
    config: Optional[SecondBrainConfig] = None,
) -> RAGResponse:
    """Stage 4 — Synthesize (RAG): generate strictly grounded answer with citations."""
    cfg = config or load_config()
    citations = [hit.citation_label(i) for i, hit in enumerate(retrieved.hits, start=1)]
    source_dicts = [hit.to_dict() for hit in retrieved.hits]

    if not retrieved.hits and not retrieved.graph_context:
        return RAGResponse(
            question=question,
            answer=NO_CONTEXT_MESSAGE,
            citations=[],
            sources=[],
            graph_context=[],
            grounded=False,
            llm_provider=cfg.llm_provider,
            llm_model=cfg.llm_model,
            vector_backend=retrieved.backend,
        )

    context_text = retrieved.format_context()
    provider_used = cfg.llm_provider
    model_used = cfg.llm_model

    if cfg.llm_provider == "openai" and cfg.openai_api_key:
        answer = _call_openai_chat(question, context_text, cfg)
    elif cfg.llm_provider == "ollama":
        answer = _call_ollama_chat(question, context_text, cfg)
    else:
        provider_used = "extractive"
        model_used = "extractive-local"
        answer = _extractive_grounded_answer(question, retrieved)

    return RAGResponse(
        question=question,
        answer=answer,
        citations=citations,
        sources=source_dicts,
        graph_context=list(retrieved.graph_context),
        grounded=True,
        llm_provider=provider_used,
        llm_model=model_used,
        vector_backend=retrieved.backend,
    )
