from __future__ import annotations

import email
import hashlib
import json
import mailbox
import re
import unicodedata
from email import policy
from email.message import Message
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .config import SecondBrainConfig, load_config
from .models import CapturedDocument, utc_now_iso

AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"}
EMAIL_EXTENSIONS = {".eml", ".mbox"}
NOTE_EXTENSIONS = {".md", ".markdown", ".txt"}
NOTION_UUID_SUFFIX_RE = re.compile(r"\s+[0-9a-fA-F]{32}$")
TAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_\-/\u00C0-\u024F\u1E00-\u1EFF]+)")
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
LOGSEQ_PROP_RE = re.compile(r"^\s*([A-Za-z0-9_\-]+)::\s*(.+?)\s*$")
SRT_TIME_RE = re.compile(r"^\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def slugify(value: str, max_len: int = 72) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    ascii_text = ascii_text.replace("đ", "d").replace("Đ", "D")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text.lower()).strip("-")
    return (slug[:max_len].strip("-") or "untitled")


def extract_tags_and_wikilinks(
    text: str, extra_tags: Optional[Iterable[str]] = None
) -> Tuple[List[str], List[str]]:
    tags = {t.strip().lstrip("#").lower() for t in (extra_tags or []) if t and t.strip()}
    for match in TAG_RE.findall(text):
        if not match.isdigit():
            tags.add(match.lower())
    wikilinks = sorted({m.strip() for m in WIKILINK_RE.findall(text) if m.strip()})
    return sorted(tags), wikilinks


def parse_frontmatter(raw: str) -> Tuple[Dict[str, Any], str]:
    """Parse lightweight YAML frontmatter without requiring PyYAML."""
    if not raw.startswith("---"):
        return {}, raw
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, raw

    meta: Dict[str, Any] = {}
    current_list_key: Optional[str] = None
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key:
            meta.setdefault(current_list_key, []).append(stripped[2:].strip().strip('"').strip("'"))
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            current_list_key = None
            if not val:
                meta[key] = []
                current_list_key = key
            elif val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                items = [i.strip().strip('"').strip("'") for i in inner.split(",") if i.strip()]
                meta[key] = items
            else:
                meta[key] = val.strip('"').strip("'")
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return meta, body


def parse_logseq_properties(raw: str) -> Tuple[Dict[str, Any], str]:
    """Parse Logseq page/block `key:: value` properties and normalize outliner bullets."""
    meta: Dict[str, Any] = {}
    body_lines: List[str] = []
    in_header = True
    for line in raw.splitlines():
        prop_match = LOGSEQ_PROP_RE.match(line)
        if in_header and prop_match:
            key = prop_match.group(1).strip().lower()
            val = prop_match.group(2).strip()
            if key in {"tags", "alias", "aliases"}:
                parts = [p.strip().lstrip("#").strip("[]") for p in re.split(r"[,\s]+", val) if p.strip()]
                meta[key] = parts
            else:
                meta[key] = val
            continue
        if line.strip():
            in_header = False
        if re.match(r"^\s*(id|collapsed|logseq\.order-list-type)::", line):
            continue
        body_lines.append(line)
    return meta, "\n".join(body_lines).strip()


def _yaml_escape(value: str) -> str:
    clean = value.replace("\r", " ").replace("\n", " ").replace('"', '\\"').strip()
    return f'"{clean}"'


def render_vault_markdown(doc: CapturedDocument, vault_format: str = "obsidian") -> str:
    """Serialize CapturedDocument into Obsidian YAML frontmatter or Logseq property format."""
    source_file_hash = str(doc.extra.get("source_file_hash", "")).strip()
    if vault_format == "logseq":
        lines = [
            f"id:: {doc.doc_id}",
            f"title:: {doc.title}",
            f"source_type:: {doc.source_type}",
            f"source_system:: {doc.source_system}",
            f"source_ref:: {doc.source_ref}",
            f"captured_at:: {doc.captured_at}",
            f"content_hash:: {doc.content_hash}",
        ]
        if source_file_hash:
            lines.append(f"source_file_hash:: {source_file_hash}")
        if doc.author:
            lines.append(f"author:: {doc.author}")
        if doc.tags:
            lines.append(f"tags:: {', '.join(doc.tags)}")
        return "\n".join(lines) + "\n\n" + doc.content.strip() + "\n"

    tags_yaml = ", ".join(_yaml_escape(t) for t in doc.tags)
    links_yaml = ", ".join(_yaml_escape(w) for w in doc.wikilinks)
    lines = [
        "---",
        f"id: {_yaml_escape(doc.doc_id)}",
        f"title: {_yaml_escape(doc.title)}",
        f"source_type: {_yaml_escape(doc.source_type)}",
        f"source_system: {_yaml_escape(doc.source_system)}",
        f"source_ref: {_yaml_escape(doc.source_ref)}",
        f"captured_at: {_yaml_escape(doc.captured_at)}",
        f"tags: [{tags_yaml}]",
        f"wikilinks: [{links_yaml}]",
        f"content_hash: {_yaml_escape(doc.content_hash)}",
    ]
    if source_file_hash:
        lines.append(f"source_file_hash: {_yaml_escape(source_file_hash)}")
    if doc.author:
        lines.append(f"author: {_yaml_escape(doc.author)}")
    lines.append("---")
    body = doc.content.strip()
    if not body.startswith("# "):
        body = f"# {doc.title}\n\n{body}"
    return "\n".join(lines) + "\n\n" + body + "\n"


def save_to_vault(
    doc: CapturedDocument,
    config: Optional[SecondBrainConfig] = None,
    subdir: Optional[str] = None,
) -> Path:
    cfg = config or load_config()
    folder_name = subdir or doc.source_type
    target_dir = cfg.vault_dir / folder_name
    target_dir.mkdir(parents=True, exist_ok=True)

    short_hash = (doc.content_hash or sha256_text(doc.content))[:8]
    filename = f"{slugify(doc.title)}-{short_hash}.md"
    target_path = target_dir / filename

    doc.content_hash = doc.content_hash or sha256_text(doc.content)
    doc.vault_path = str(target_path)
    markdown = render_vault_markdown(doc, vault_format=cfg.vault_format)
    target_path.write_text(markdown, encoding="utf-8")
    return target_path


class _HTMLToMarkdownParser(HTMLParser):
    """Lightweight stdlib HTML-to-Markdown extractor skipping nav/script/style noise."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "aside", "iframe"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title: str = ""
        self.description: str = ""
        self._parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        tag = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta" and attr_map.get("name", "").lower() == "description":
            if attr_map.get("content"):
                self.description = attr_map["content"].strip()
            return
        if tag == "title":
            self._in_title = True
            return
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag in {"h1", "h2", "h3", "h4"}:
            level = int(tag[1])
            self._parts.append(f"\n\n{'#' * level} ")
        elif tag in {"p", "div", "section", "article", "blockquote"}:
            self._parts.append("\n\n")
        elif tag == "li":
            self._parts.append("\n- ")
        elif tag == "br":
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
            return
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if tag in {"h1", "h2", "h3", "h4", "p"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
            return
        if self._skip_depth > 0:
            return
        cleaned = re.sub(r"\s+", " ", data)
        if cleaned.strip():
            self._parts.append(cleaned)

    def get_markdown(self) -> str:
        raw = "".join(self._parts)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        lines = [line.rstrip() for line in raw.splitlines()]
        return "\n".join(lines).strip()


def html_to_markdown(html_text: str) -> Tuple[str, str, str]:
    """Return (title, description, markdown_body) from raw HTML."""
    parser = _HTMLToMarkdownParser()
    parser.feed(html_text)
    return parser.title.strip(), parser.description.strip(), parser.get_markdown()


def _make_doc_id(source_type: str, ref: str, title: str) -> str:
    seed = f"{source_type}:{ref or title}".encode("utf-8")
    return hashlib.sha1(seed).hexdigest()[:16]


def capture_note(
    title: str,
    content: str,
    tags: Optional[List[str]] = None,
    source_system: str = "vault",
    source_type: str = "note",
    source_ref: Optional[str] = None,
    author: Optional[str] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
    extra: Optional[Dict[str, Any]] = None,
) -> CapturedDocument:
    clean_tags, wikilinks = extract_tags_and_wikilinks(content, extra_tags=tags)
    content_hash = sha256_text(f"{title}\n{content}")
    ref = source_ref or f"{source_type}://{slugify(title)}"
    doc = CapturedDocument(
        doc_id=_make_doc_id(source_type, ref, title),
        title=title.strip() or "Untitled Note",
        content=content.strip(),
        source_type=source_type,
        source_system=source_system,
        source_ref=ref,
        tags=clean_tags,
        wikilinks=wikilinks,
        author=author,
        content_hash=content_hash,
        extra=dict(extra or {}),
    )
    if save:
        save_to_vault(doc, config=config, subdir="notes")
    return doc


def capture_pdf(
    pdf_path: str | Path,
    tags: Optional[List[str]] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> CapturedDocument:
    from pypdf import PdfReader

    path = Path(pdf_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    reader = PdfReader(str(path))
    pages_md: List[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages_md.append(f"## Page {idx}\n\n{text}")

    body = "\n\n".join(pages_md).strip()
    if not body:
        raise ValueError(f"No extractable text found in PDF: {path}")

    meta_title = None
    if reader.metadata and getattr(reader.metadata, "title", None):
        meta_title = str(reader.metadata.title).strip()
    title = meta_title or path.stem.replace("_", " ").replace("-", " ").strip()
    author = (
        str(reader.metadata.author).strip()
        if reader.metadata and getattr(reader.metadata, "author", None)
        else None
    )
    clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=(tags or []) + ["pdf"])
    doc = CapturedDocument(
        doc_id=_make_doc_id("pdf", str(path), title),
        title=title,
        content=body,
        source_type="pdf",
        source_system="pdf",
        source_ref=str(path),
        tags=clean_tags,
        wikilinks=wikilinks,
        author=author,
        content_hash=sha256_text(body),
        extra={"page_count": len(reader.pages), "source_file_hash": sha256_file(path)},
    )
    if save:
        save_to_vault(doc, config=config, subdir="pdf")
    return doc


def _fetch_url_text(url: str) -> str:
    headers = {
        "User-Agent": "SecondBrainCapture/2.0 (+local-personal-rag)",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
    }
    try:
        import httpx

        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            return resp.text
    except ImportError:
        req = Request(url, headers=headers)
        with urlopen(req, timeout=20.0) as resp:  # noqa: S310
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.read().decode(charset, errors="replace")


def capture_url(
    url: str,
    tags: Optional[List[str]] = None,
    title_override: Optional[str] = None,
    html_override: Optional[str] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> CapturedDocument:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme: {url}")

    html_text = html_override if html_override is not None else _fetch_url_text(url)

    parsed_title, description, md_body = html_to_markdown(html_text)
    title = title_override or parsed_title or parsed.netloc
    sections = [f"Source URL: {url}"]
    if description:
        sections.append(f"> {description}")
    sections.append(md_body)
    full_body = "\n\n".join(s for s in sections if s).strip()

    domain_tag = parsed.netloc.replace("www.", "").split(":")[0]
    clean_tags, wikilinks = extract_tags_and_wikilinks(
        full_body, extra_tags=(tags or []) + ["web", domain_tag]
    )
    doc = CapturedDocument(
        doc_id=_make_doc_id("link", url, title),
        title=title,
        content=full_body,
        source_type="link",
        source_system="web",
        source_ref=url,
        tags=clean_tags,
        wikilinks=wikilinks,
        content_hash=sha256_text(full_body),
    )
    if save:
        save_to_vault(doc, config=config, subdir="links")
    return doc


def _extract_email_body(msg: Message) -> Tuple[str, List[str]]:
    plain_parts: List[str] = []
    html_parts: List[str] = []
    attachments: List[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            disposition = (part.get_content_disposition() or "").lower()
            filename = part.get_filename()
            if disposition == "attachment" or filename:
                attachments.append(filename or "unnamed_attachment")
                continue
            ctype = part.get_content_type()
            payload = part.get_payload(decode=True)
            if not payload:
                continue
            charset = part.get_content_charset() or "utf-8"
            decoded = payload.decode(charset, errors="replace")
            if ctype == "text/plain":
                plain_parts.append(decoded)
            elif ctype == "text/html":
                html_parts.append(decoded)
    else:
        payload = msg.get_payload(decode=True)
        charset = msg.get_content_charset() or "utf-8"
        decoded = payload.decode(charset, errors="replace") if payload else str(msg.get_payload())
        if msg.get_content_type() == "text/html":
            html_parts.append(decoded)
        else:
            plain_parts.append(decoded)

    if plain_parts:
        body = "\n\n".join(p.strip() for p in plain_parts if p.strip())
    elif html_parts:
        _, _, body = html_to_markdown("\n".join(html_parts))
    else:
        body = ""
    return body.strip(), attachments


def _email_message_to_doc(
    msg: Message,
    source_ref: str,
    extra_tags: Optional[List[str]] = None,
    source_file_hash: str = "",
) -> CapturedDocument:
    subject = str(msg.get("Subject", "(No Subject)")).strip()
    sender = str(msg.get("From", "")).strip() or None
    recipient = str(msg.get("To", "")).strip()
    date_hdr = str(msg.get("Date", "")).strip()
    message_id = str(msg.get("Message-ID", "")).strip()

    body, attachments = _extract_email_body(msg)
    header_lines = [
        f"- **From:** {sender or 'Unknown'}",
        f"- **To:** {recipient or 'Unknown'}",
    ]
    if date_hdr:
        header_lines.append(f"- **Date:** {date_hdr}")
    if attachments:
        header_lines.append(f"- **Attachments:** {', '.join(attachments)}")

    md = "\n".join(header_lines) + "\n\n## Content\n\n" + body
    clean_tags, wikilinks = extract_tags_and_wikilinks(md, extra_tags=(extra_tags or []) + ["email"])
    extra: Dict[str, Any] = {"date": date_hdr, "to": recipient, "attachments": attachments}
    if source_file_hash:
        extra["source_file_hash"] = source_file_hash
    return CapturedDocument(
        doc_id=_make_doc_id("email", message_id or f"{source_ref}:{subject}", subject),
        title=subject,
        content=md.strip(),
        source_type="email",
        source_system="email",
        source_ref=source_ref,
        tags=clean_tags,
        wikilinks=wikilinks,
        author=sender,
        content_hash=sha256_text(md),
        extra=extra,
    )


def capture_email(
    email_path: str | Path,
    tags: Optional[List[str]] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    path = Path(email_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Email file not found: {path}")

    fhash = sha256_file(path)
    docs: List[CapturedDocument] = []
    if path.suffix.lower() == ".mbox":
        mbox = mailbox.mbox(str(path))
        try:
            for idx, msg in enumerate(mbox, start=1):
                doc = _email_message_to_doc(
                    msg, source_ref=f"{path}#{idx}", extra_tags=tags, source_file_hash=fhash
                )
                if save:
                    save_to_vault(doc, config=config, subdir="emails")
                docs.append(doc)
        finally:
            mbox.close()
    else:
        raw_bytes = path.read_bytes()
        msg = email.message_from_bytes(raw_bytes, policy=policy.default)
        doc = _email_message_to_doc(
            msg, source_ref=str(path), extra_tags=tags, source_file_hash=fhash
        )
        if save:
            save_to_vault(doc, config=config, subdir="emails")
        docs.append(doc)
    return docs


def _parse_subtitle_or_text(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() not in {".srt", ".vtt"}:
        return raw.strip()
    lines: List[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped == "WEBVTT" or stripped.isdigit() or SRT_TIME_RE.match(stripped):
            continue
        lines.append(stripped)
    return "\n".join(lines).strip()


def _transcribe_audio_file(path: Path, cfg: SecondBrainConfig) -> Tuple[str, str]:
    """Return (transcript_text, method_used)."""
    for ext in (".txt", ".srt", ".vtt"):
        sidecar = path.with_suffix(ext)
        if sidecar.exists():
            return _parse_subtitle_or_text(sidecar), f"sidecar:{ext}"

    provider = cfg.audio_transcribe_provider
    if provider == "local":
        try:
            from faster_whisper import WhisperModel  # type: ignore

            model = WhisperModel(cfg.audio_transcribe_model or "base", device="cpu")
            segments, _info = model.transcribe(str(path))
            transcript = "\n".join(seg.text.strip() for seg in segments if seg.text.strip())
            return transcript, "faster-whisper"
        except ImportError as exc:
            raise RuntimeError(
                "Local audio transcription requires `faster-whisper` or a sidecar .txt/.srt/.vtt transcript."
            ) from exc

    if cfg.openai_api_key:
        import httpx

        url = f"{cfg.openai_base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {cfg.openai_api_key}"}
        with path.open("rb") as audio_file, httpx.Client(timeout=180.0) as client:
            resp = client.post(
                url,
                headers=headers,
                data={"model": cfg.audio_transcribe_model},
                files={"file": (path.name, audio_file, "application/octet-stream")},
            )
            resp.raise_for_status()
            payload = resp.json()
            return str(payload.get("text", "")).strip(), f"openai:{cfg.audio_transcribe_model}"

    raise RuntimeError(
        "Cannot transcribe audio: set OPENAI_API_KEY (Whisper API), install faster-whisper with "
        "AUDIO_TRANSCRIBE_PROVIDER=local, or provide a sidecar .txt/.srt/.vtt transcript."
    )


def capture_audio(
    audio_path: str | Path,
    tags: Optional[List[str]] = None,
    transcript_override: Optional[str] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> CapturedDocument:
    cfg = config or load_config()
    path = Path(audio_path).resolve()
    if not path.exists() and transcript_override is None:
        raise FileNotFoundError(f"Audio file not found: {path}")

    if transcript_override is not None:
        transcript, method = transcript_override.strip(), "override"
    else:
        transcript, method = _transcribe_audio_file(path, cfg)

    if not transcript:
        raise ValueError(f"Empty transcript produced for audio: {path}")

    title = path.stem.replace("_", " ").replace("-", " ").strip()
    body = f"Audio Source: `{path.name}` (transcribed via `{method}`)\n\n## Transcript\n\n{transcript}"
    clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=(tags or []) + ["audio"])
    extra: Dict[str, Any] = {"transcribe_method": method}
    if path.exists():
        extra["source_file_hash"] = sha256_file(path)
    doc = CapturedDocument(
        doc_id=_make_doc_id("audio", str(path), title),
        title=title,
        content=body,
        source_type="audio",
        source_system="audio",
        source_ref=str(path),
        tags=clean_tags,
        wikilinks=wikilinks,
        content_hash=sha256_text(body),
        extra=extra,
    )
    if save:
        save_to_vault(doc, config=config, subdir="audio")
    return doc


def capture_obsidian(
    vault_path: str | Path,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    root = Path(vault_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Obsidian vault not found: {root}")

    docs: List[CapturedDocument] = []
    for md_file in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in md_file.relative_to(root).parts):
            continue
        raw = md_file.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_frontmatter(raw)
        rel_path = md_file.relative_to(root).as_posix()
        title = str(meta.get("title") or md_file.stem).strip()
        fm_tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
        clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=fm_tags + ["obsidian"])
        doc = CapturedDocument(
            doc_id=_make_doc_id("obsidian", rel_path, title),
            title=title,
            content=body.strip(),
            source_type="obsidian",
            source_system="obsidian",
            source_ref=str(md_file),
            tags=clean_tags,
            wikilinks=wikilinks,
            author=str(meta.get("author")).strip() if meta.get("author") else None,
            content_hash=sha256_text(raw),
            extra={"source_file_hash": sha256_file(md_file)},
        )
        if save:
            save_to_vault(doc, config=config, subdir="obsidian")
        docs.append(doc)
    return docs


def capture_logseq(
    graph_path: str | Path,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    root = Path(graph_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Logseq graph not found: {root}")

    candidates: List[Path] = []
    for folder_name in ("pages", "journals"):
        sub = root / folder_name
        if sub.exists():
            candidates.extend(sorted(sub.rglob("*.md")))
    if not candidates:
        candidates = [
            p for p in sorted(root.rglob("*.md"))
            if not any(part.startswith(".") or part == "logseq" for part in p.relative_to(root).parts)
        ]

    docs: List[CapturedDocument] = []
    for md_file in candidates:
        raw = md_file.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_logseq_properties(raw)
        rel_path = md_file.relative_to(root).as_posix()
        title = str(meta.get("title") or md_file.stem.replace("___", "/")).strip()
        prop_tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
        clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=prop_tags + ["logseq"])
        doc = CapturedDocument(
            doc_id=_make_doc_id("logseq", rel_path, title),
            title=title,
            content=body.strip(),
            source_type="logseq",
            source_system="logseq",
            source_ref=str(md_file),
            tags=clean_tags,
            wikilinks=wikilinks,
            author=str(meta.get("author")).strip() if meta.get("author") else None,
            content_hash=sha256_text(raw),
            extra={"source_file_hash": sha256_file(md_file)},
        )
        if save:
            save_to_vault(doc, config=config, subdir="logseq")
        docs.append(doc)
    return docs


def _notion_rich_text_to_str(rich_text: List[Dict[str, Any]]) -> str:
    return "".join(item.get("plain_text", "") for item in rich_text)


def _notion_blocks_to_markdown(blocks: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    for blk in blocks:
        btype = blk.get("type", "")
        data = blk.get(btype, {}) if isinstance(blk.get(btype), dict) else {}
        text = _notion_rich_text_to_str(data.get("rich_text", []))
        if btype == "heading_1":
            lines.append(f"# {text}")
        elif btype == "heading_2":
            lines.append(f"## {text}")
        elif btype == "heading_3":
            lines.append(f"### {text}")
        elif btype in {"bulleted_list_item", "to_do"}:
            prefix = "- [x] " if btype == "to_do" and data.get("checked") else "- "
            lines.append(f"{prefix}{text}")
        elif btype == "numbered_list_item":
            lines.append(f"1. {text}")
        elif btype == "quote":
            lines.append(f"> {text}")
        elif btype == "code":
            lang = data.get("language", "")
            lines.append(f"```{lang}\n{text}\n```")
        elif text:
            lines.append(text)
    return "\n\n".join(line for line in lines if line.strip())


def capture_notion_export(
    export_path: str | Path,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    """Import Notion Markdown/JSON export directory or single exported file."""
    root = Path(export_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Notion export path not found: {root}")

    files = [root] if root.is_file() else sorted(
        [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".json"}]
    )
    docs: List[CapturedDocument] = []
    for item in files:
        fhash = sha256_file(item)
        if item.suffix.lower() == ".json":
            payload = json.loads(item.read_text(encoding="utf-8", errors="replace"))
            pages = payload if isinstance(payload, list) else payload.get("results", [payload])
            for idx, page in enumerate(pages):
                title = str(page.get("title") or f"{item.stem}-{idx}").strip()
                blocks = page.get("blocks") or []
                body = (
                    _notion_blocks_to_markdown(blocks)
                    if blocks
                    else str(page.get("content") or json.dumps(page, ensure_ascii=False, indent=2))
                )
                extra_tags = page.get("tags") if isinstance(page.get("tags"), list) else []
                clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=extra_tags + ["notion"])
                doc = CapturedDocument(
                    doc_id=_make_doc_id("notion", str(page.get("id") or f"{item}#{idx}"), title),
                    title=title,
                    content=body.strip(),
                    source_type="notion",
                    source_system="notion",
                    source_ref=str(page.get("url") or item),
                    tags=clean_tags,
                    wikilinks=wikilinks,
                    content_hash=sha256_text(body),
                    extra={"source_file_hash": fhash},
                )
                if save:
                    save_to_vault(doc, config=config, subdir="notion")
                docs.append(doc)
        else:
            raw = item.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            clean_stem = NOTION_UUID_SUFFIX_RE.sub("", item.stem).strip() or item.stem
            title = str(meta.get("title") or clean_stem).strip()
            fm_tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
            clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=fm_tags + ["notion"])
            doc = CapturedDocument(
                doc_id=_make_doc_id("notion", str(item), title),
                title=title,
                content=body.strip(),
                source_type="notion",
                source_system="notion",
                source_ref=str(item),
                tags=clean_tags,
                wikilinks=wikilinks,
                content_hash=sha256_text(raw),
                extra={"source_file_hash": fhash},
            )
            if save:
                save_to_vault(doc, config=config, subdir="notion")
            docs.append(doc)
    return docs


def capture_notion_api(
    page_id: Optional[str] = None,
    database_id: Optional[str] = None,
    api_key: Optional[str] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    """Fetch live Notion page or database via Notion REST API (2022-06-28)."""
    import httpx

    cfg = config or load_config()
    token = api_key or cfg.notion_api_key
    if not token:
        raise ValueError("NOTION_API_KEY is required for live Notion API capture.")
    if not page_id and not database_id:
        raise ValueError("Provide either page_id or database_id.")

    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    docs: List[CapturedDocument] = []

    with httpx.Client(timeout=30.0) as client:
        page_ids: List[Tuple[str, str, str]] = []
        if database_id:
            resp = client.post(
                f"https://api.notion.com/v1/databases/{database_id}/query",
                headers=headers,
                json={"page_size": 50},
            )
            resp.raise_for_status()
            for row in resp.json().get("results", []):
                pid = row["id"]
                url = row.get("url", f"notion://{pid}")
                title = pid
                for prop in row.get("properties", {}).values():
                    if prop.get("type") == "title":
                        title = _notion_rich_text_to_str(prop.get("title", [])) or pid
                        break
                page_ids.append((pid, title, url))
        elif page_id:
            page_resp = client.get(f"https://api.notion.com/v1/pages/{page_id}", headers=headers)
            page_resp.raise_for_status()
            pdata = page_resp.json()
            title = page_id
            for prop in pdata.get("properties", {}).values():
                if prop.get("type") == "title":
                    title = _notion_rich_text_to_str(prop.get("title", [])) or page_id
                    break
            page_ids.append((page_id, title, pdata.get("url", f"notion://{page_id}")))

        for pid, title, url in page_ids:
            blk_resp = client.get(
                f"https://api.notion.com/v1/blocks/{pid}/children?page_size=100",
                headers=headers,
            )
            blk_resp.raise_for_status()
            blocks = blk_resp.json().get("results", [])
            body = _notion_blocks_to_markdown(blocks)
            clean_tags, wikilinks = extract_tags_and_wikilinks(body, extra_tags=["notion"])
            doc = CapturedDocument(
                doc_id=_make_doc_id("notion", pid, title),
                title=title,
                content=body.strip() or title,
                source_type="notion",
                source_system="notion",
                source_ref=url,
                tags=clean_tags,
                wikilinks=wikilinks,
                content_hash=sha256_text(body or title),
            )
            if save:
                save_to_vault(doc, config=cfg, subdir="notion")
            docs.append(doc)
    return docs


def capture_file(
    file_path: str | Path,
    tags: Optional[List[str]] = None,
    config: Optional[SecondBrainConfig] = None,
    save: bool = True,
) -> List[CapturedDocument]:
    """Auto-detect file type (PDF, Email, Audio, HTML, Markdown/Text, Notion JSON) and capture."""
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    ext = path.suffix.lower()
    if ext == ".pdf":
        return [capture_pdf(path, tags=tags, config=config, save=save)]
    if ext in EMAIL_EXTENSIONS:
        return capture_email(path, tags=tags, config=config, save=save)
    if ext in AUDIO_EXTENSIONS:
        return [capture_audio(path, tags=tags, config=config, save=save)]
    if ext in {".html", ".htm"}:
        html_text = path.read_text(encoding="utf-8", errors="replace")
        title, desc, body = html_to_markdown(html_text)
        full = f"> {desc}\n\n{body}".strip() if desc else body
        return [
            capture_note(
                title=title or path.stem,
                content=full,
                tags=(tags or []) + ["html"],
                source_system="vault",
                source_ref=str(path),
                config=config,
                save=save,
                extra={"source_file_hash": sha256_file(path)},
            )
        ]
    if ext == ".json":
        return capture_notion_export(path, config=config, save=save)
    if ext in NOTE_EXTENSIONS:
        raw = path.read_text(encoding="utf-8", errors="replace")
        meta, body = parse_frontmatter(raw)
        title = str(meta.get("title") or path.stem).strip()
        fm_tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
        return [
            capture_note(
                title=title,
                content=body,
                tags=(tags or []) + fm_tags,
                source_system=str(meta.get("source_system") or "vault"),
                source_ref=str(path),
                author=str(meta.get("author")).strip() if meta.get("author") else None,
                config=config,
                save=save,
                extra={"source_file_hash": sha256_file(path)},
            )
        ]
    raise ValueError(f"Unsupported file extension for capture: {ext}")
