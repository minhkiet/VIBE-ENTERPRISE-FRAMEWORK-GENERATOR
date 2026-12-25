---
name: ai_second-brain
description: >-
  Second Brain v2.1 — 4-Stage Personal & Project RAG, Token-Saving Advisor,
  Source Freshness Verification & Anti-Repetition Engine. Use before reading
  large files or repeating past investigations to inject compact grounded
  briefs with [1][2] citations, verify factual claims against local vault
  sources, and persist novel decisions/fixes without duplicates.
---

# Second Brain v2.1 — Token Optimization, Grounded Truth & Anti-Repetition

## 1. Purpose
Equip AI assistants with a local, zero-infrastructure **Second Brain** (`SQLite + FTS5 BM25 + LocalHybridEmbedder` VI/EN, optional `Qdrant` / `Neo4j`) that solves three recurring problems:
1. **Token Savings**: Retrieve compact, token-budgeted briefs (`second_brain_suggest`, default `max_tokens=600`) instead of re-reading entire docs or re-sending the same chunks across turns.
2. **Higher Information Veracity**: Enforce strict `[1]`, `[2]` citations, confidence thresholds (`min_score` / `min_confidence`), and **live source-file SHA-256 freshness checks** (`fresh` / `stale` / `missing`).
3. **Anti-Repetition**: Track delivered chunks per `session_id` (replacing repeats with compact `[already_in_context]` pointers) and deduplicate knowledge writes via `second_brain_remember` (exact hash + semantic cosine check).

## 2. Mandatory AI Operating Loop (Recall -> Verify -> Remember)

### Pre-Gate (`second-brain-pre-recall`) — Before Reading Large Files or Re-Investigating
1. Call `second_brain_suggest(query="<current task>", session_id="<session>", max_tokens=600)`.
2. If `grounded: true` and `freshness == "fresh"`:
   - Reuse the cited facts directly instead of re-scanning large docs or re-asking the user.
   - Respect `[already_in_context]` pointers — do not re-fetch chunks already delivered in this session.
3. If `stale_warnings` is non-empty:
   - Re-read the modified local source file and run `second_brain_ingest` before trusting old excerpts.

### Verification Gate — Before Asserting Domain / Project Facts
- Call `second_brain_verify(claim="<statement>")`.
- Only state a claim as verified when `verified: true` and cite `[1]`, `[2]`.
- If `verified: false`, state explicitly that no grounded evidence was found in Second Brain rather than guessing.

### Post-Gate (`second-brain-post-remember`) — After Solving Bugs or Making Decisions
- Call `second_brain_remember(title="...", content="...", tags=[...], source_type="decision")`.
- The engine automatically checks exact hash + semantic overlap (`dedup_threshold=0.88`) and skips duplicates (`is_duplicate: true`), keeping the vault lean.

## 3. MCP Tools (`second-brain`)
| Tool | Role |
| :--- | :--- |
| `second_brain_suggest` | Compact 2-tier Progressive Disclosure AI brief (RRF+MMR, freshness check, SessionMemory & session anti-repetition) |
| `second_brain_get_chunk` | Progressive Disclosure Layer 2: expand an `[index_only]` `chunk_id` to full text + live freshness status |
| `second_brain_verify` | Fact-check claim against grounded evidence + numeric/negation contradiction guard + staleness warnings |
| `second_brain_remember` | Novelty-checked capture (dedup, conflict detection, optional `auto_supersede`) |
| `second_brain_supersede` | Explicitly retire an outdated `old_doc_id` in favor of `new_doc_id` |
| `second_brain_search` | Hybrid semantic + FTS5 BM25 search with metadata filters |
| `second_brain_ask` | Full grounded RAG synthesis with `[1][2]` citations |
| `second_brain_capture_note` | Save & index markdown note into central vault |
| `second_brain_capture_url` | Fetch web URL -> clean Markdown -> index |
| `second_brain_capture_file` | Capture PDF, email (`.eml`/`.mbox`), audio, HTML, MD, Notion JSON |
| `second_brain_ingest` | Idempotent incremental scan/chunk/embed + stale pruning |
| `second_brain_stats` | Indexed docs, chunks, sessions, and cumulative `tokens_saved` |

## 4. CLI Quick Reference
```bash
# Proactive token-budgeted brief for AI (with session anti-repetition)
python -m vibe_framework brain suggest "Kiến trúc xác thực webhook" --session-id s1 --max-tokens 600

# Verify a factual claim before answering
python -m vibe_framework brain verify "Hệ thống ERP do Hương quản lý"

# Save novel architectural decision or bug root cause (auto-deduplicated)
python -m vibe_framework brain remember --title "Webhook Idempotency" --content "Lock order_id in DB before crediting wallet." --tags payment,decision

# Capture external sources & ingest
python -m vibe_framework brain capture obsidian "C:\Path\To\Vault"
python -m vibe_framework brain ingest
python -m vibe_framework brain stats

# Run standalone MCP stdio server
python mcp/second_brain_server.py
```

## 5. Python API Integration
```python
from vibe_framework import ContextBuilder, Workflow, suggest_for_ai, remember_if_novel, verify_claim

wf = Workflow(root=".cursor")
wf.remember_fact("Auth Decision", "Use RS256 JWT with 15m TTL", tags=["auth", "adr"])
brief = wf.suggest_from_brain("JWT auth TTL", session_id="sess-1", max_tokens=500)
check = wf.verify_fact("JWT TTL is 15m")
```
