from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import List, Tuple

from .capture import (
    extract_tags_and_wikilinks,
    parse_frontmatter,
    parse_logseq_properties,
    sha256_file,
    sha256_text,
)
from .models import CapturedDocument, DocumentChunk

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+")


def load_markdown_document(path: Path) -> CapturedDocument:
    """Load any Markdown/Text file (vault, Obsidian, Logseq, or raw data/) into CapturedDocument."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(raw)
    if not meta:
        logseq_meta, logseq_body = parse_logseq_properties(raw)
        if logseq_meta:
            meta, body = logseq_meta, logseq_body

    title = str(meta.get("title") or "").strip()
    if not title:
        for line in body.splitlines():
            m = HEADING_RE.match(line.strip())
            if m and len(m.group(1)) == 1:
                title = m.group(2).strip()
                break
    if not title:
        title = path.stem.replace("_", " ").strip()

    raw_tags = meta.get("tags", [])
    if isinstance(raw_tags, str):
        raw_tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=raw_tags)

    fm_links = meta.get("wikilinks", [])
    if isinstance(fm_links, list):
        wikilinks = sorted(set(wikilinks) | {str(x).strip() for x in fm_links if str(x).strip()})

    source_type = str(meta.get("source_type") or "note").strip().lower()
    source_system = str(meta.get("source_system") or "vault").strip().lower()
    source_ref = str(meta.get("source_ref") or path.resolve())
    doc_id = str(meta.get("id") or hashlib.sha1(str(path.resolve()).encode("utf-8")).hexdigest()[:16])

    extra = {}
    if meta.get("source_file_hash"):
        extra["source_file_hash"] = str(meta["source_file_hash"]).strip()
    elif source_ref == str(path.resolve()):
        extra["source_file_hash"] = sha256_file(path)

    return CapturedDocument(
        doc_id=doc_id,
        title=title,
        content=body.strip(),
        source_type=source_type,
        source_system=source_system,
        source_ref=source_ref,
        vault_path=str(path.resolve()),
        tags=tags,
        wikilinks=wikilinks,
        author=str(meta.get("author")).strip() if meta.get("author") else None,
        captured_at=str(meta.get("captured_at") or ""),
        content_hash=sha256_text(raw),
        extra=extra,
    )


def _split_markdown_sections(text: str) -> List[Tuple[str, str]]:
    """Split markdown into (heading_path, section_text) pairs preserving heading hierarchy."""
    sections: List[Tuple[str, str]] = []
    heading_stack: List[Tuple[int, str]] = []
    buffer: List[str] = []

    def flush() -> None:
        content = "\n".join(buffer).strip()
        if content:
            path = " > ".join(h[1] for h in heading_stack)
            sections.append((path, content))
        buffer.clear()

    for line in text.splitlines():
        match = HEADING_RE.match(line.strip())
        if match:
            flush()
            level = len(match.group(1))
            heading = match.group(2).strip()
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, heading))
        else:
            buffer.append(line)
    flush()

    if not sections and text.strip():
        sections.append(("", text.strip()))
    return sections


def _split_long_block(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    text = text.strip()
    if len(text) <= chunk_size:
        return [text] if text else []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    units: List[str] = []
    for para in paragraphs:
        if len(para) <= chunk_size:
            units.append(para)
        else:
            sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(para) if s.strip()]
            for sent in sentences:
                if len(sent) <= chunk_size:
                    units.append(sent)
                else:
                    step = max(1, chunk_size - chunk_overlap)
                    for start in range(0, len(sent), step):
                        piece = sent[start : start + chunk_size].strip()
                        if piece:
                            units.append(piece)

    chunks: List[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n\n{unit}".strip() if current else unit
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
                overlap_tail = current[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                current = (
                    f"{overlap_tail}\n{unit}".strip()
                    if overlap_tail and len(overlap_tail) + len(unit) + 1 <= chunk_size
                    else unit
                )
            else:
                chunks.append(unit)
                current = ""
    if current:
        chunks.append(current)
    return chunks


def chunk_document(
    doc: CapturedDocument,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> List[DocumentChunk]:
    """Organize a CapturedDocument into contextualized overlapping chunks ready for embedding."""
    sections = _split_markdown_sections(doc.content)
    chunks: List[DocumentChunk] = []
    chunk_index = 0

    for heading_path, section_text in sections:
        pieces = _split_long_block(section_text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        for piece in pieces:
            header_parts = [doc.title]
            if heading_path and heading_path.lower() != doc.title.lower():
                header_parts.append(heading_path)
            if doc.tags:
                header_parts.append("tags: " + ", ".join(doc.tags))
            context_prefix = " | ".join(header_parts)
            embed_text = f"[{context_prefix}]\n{piece}"

            chunk_id = hashlib.sha1(
                f"{doc.doc_id}:{chunk_index}:{piece[:80]}".encode("utf-8")
            ).hexdigest()[:20]

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    doc_id=doc.doc_id,
                    chunk_index=chunk_index,
                    title=doc.title,
                    heading_path=heading_path,
                    text=piece,
                    embed_text=embed_text,
                    source_type=doc.source_type,
                    source_system=doc.source_system,
                    source_ref=doc.source_ref,
                    tags=list(doc.tags),
                    wikilinks=list(doc.wikilinks),
                    author=doc.author,
                    captured_at=doc.captured_at,
                    extra=dict(doc.extra),
                )
            )
            chunk_index += 1

    return chunks
