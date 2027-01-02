#!/usr/bin/env python3
"""
Normalize skill directory names across the 4 framework skill roots into
functional group prefixes (ui_, code_, sec_, doc_, db_, infra_, perf_, ai_,
test_, util_, web_, social_, special_, cmd_) and sync SKILL.md frontmatter.

Usage:
    python tools/normalize_skill_names.py --dry-run
    python tools/normalize_skill_names.py --apply
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import shutil
import sys

SKILL_ROOTS = [
    pathlib.Path(".cursor/skills"),
    pathlib.Path(".agents/skills"),
    pathlib.Path(".claude/skills"),
    pathlib.Path("vibe-code-framework/03-skills"),
]

VALID_PREFIXES = (
    "ui_",
    "code_",
    "sec_",
    "doc_",
    "db_",
    "infra_",
    "perf_",
    "ai_",
    "test_",
    "util_",
    "web_",
    "social_",
    "special_",
    "cmd_",
)

# Explicit alias mappings where an unprefixed folder maps to a differently-named prefixed canonical folder
EXPLICIT_CANONICAL = {
    "karpathy-coding": "code_karpathy",
    "ponytail": "code_ponytail",
    "full-output": "code_full-output",
    "vibe-coding": "code_vibe-coding",
    "deploy-to-vercel": "infra_deploy-vercel",
    "vercel-react-best-practices": "perf_react-best-practices",
    "vercel-composition-patterns": "perf_composition-patterns",
    "frontend-taste": "ui_frontend-taste",
    "frontend-redesign": "ui_frontend-redesign",
    "frontend-review": "ui_frontend-review",
    "landing-page-pro": "ui_landing-page-pro",
    "dashboard-ui": "ui_dashboard-ui",
    "hallmark": "ui_hallmark",
    "visual-explainer": "ui_visual-explainer",
    "canvas-design": "ui_canvas-design",
    "theme-factory": "ui_theme-factory",
    "open-design": "ui_open-design",
    "web-design-guidelines": "ui_web-design-guidelines",
    "ui-ux-pro-max": "ui_ui-ux-pro-max",
    "banner-design": "ui_banner-design",
    "brand": "ui_brand",
    "design": "ui_design",
    "uupm-design-system": "ui_uupm-design-system",
    "slides": "ui_slides",
    "ui-styling": "ui_ui-styling",
    "web-cloner": "web_cloner",
    "security-review": "sec_security-review",
    "vietnam-payment-review": "sec_vietnam-payment-review",
    "reverse-engineer-anything": "sec_reverse-engineer-anything",
    "reverse-api-engineer": "sec_reverse-api-engineer",
    "sepay": "sec_sepay",
    "payos": "sec_payos",
    "pay2s": "sec_pay2s",
    "bct-compliance": "sec_bct-compliance",
    "ho-so-tmdt": "sec_ho-so-tmdt",
    "mysql": "db_mysql",
    "mysql-patterns": "db_mysql-patterns",
    "redis-observability": "db_redis-observability",
    "adbc": "db_adbc",
    "prefect": "infra_prefect",
    "weknora-kb": "ai_weknora-kb",
    "weknora-agent": "ai_weknora-agent",
    "pixelrag": "ai_pixelrag",
    "video-generation": "ai_video-generation",
    "raea": "ai_raea",
    "bazi": "special_bazi",
    "vietnam-address": "special_vietnam-address",
    "skill-installer": "util_skill-installer",
    "document-ocr": "util_document-ocr",
    "webapp-testing": "util_webapp-testing",
    "create-pull-request": "util_create-pull-request",
    "csv-wrangling": "util_csv-wrangling",
    "stability": "util_stability",
    "data-quality": "db_data-quality",
    "perf-optimization": "perf_perf-optimization",
    "test-analysis": "test_test-analysis",
    "book-to-skill": "doc_book-to-skill",
    "simple-english": "doc_simple-english",
    "ai-copywriter": "doc_ai-copywriter",
    "microsoft-docs": "doc_microsoft-docs",
}

# Ordered regex rules for deterministic functional group classification
CLASSIFICATION_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "sec_",
        re.compile(
            r"(^hunt-|^sec-|^security|^pentest|^bug-bounty|^bugcrowd|^bb-|^redteam|"
            r"attack|exploit|vuln|owasp|audit|compliance|hipaa|phi|cognito|iam|"
            r"auth|oauth|jwt|csrf|cors|ssrf|xss|sqli|rce|idor|lfi|xxe|nosqli|"
            r"hackingtool|osint|recon|rea-|reverse|apk-redteam|ios-redteam|"
            r"bct-compliance|payment|defi|web3-audit|meme-coin|botid|firewall|"
            r"safety-guard|credentials|secret|evasion|supply-chain|vmware|"
            r"m365-entra|okta|enterprise-vpn|triage-validation|evidence-hygiene|"
            r"gateguard|access-protected|client-side-security|gcs-security|"
            r"firebase-security|firestore-rules|laravel-security|django-security|"
            r"perl-security|quarkus-security|springboot-security|llm-trading-agent-security|"
            r"agent-security|mid-engagement-ir|accidental-data-loss|vbsec|vbs-scan)"
        ),
    ),
    (
        "ui_",
        re.compile(
            r"(^ui-|^frontend|^design|^figma|^canvas|^theme|^liquid-glass|"
            r"landing-page|dashboard-ui|dashboard-builder|tailwind|css|motion|"
            r"gsap|slides|make-interfaces|visual-explainer|open-design|"
            r"a11y|accessibility|flutter|compose-|swiftui|winui|ios-icon|"
            r"artifacts-builder|evondev|hallmark|taste|img2threejs|threejs|"
            r"microfrontends|web-design|click-path|ui-demo|ui-to-vue|"
            r"brand-discovery|brand-voice|inherit-legacy-style|fable)"
        ),
    ),
    (
        "test_",
        re.compile(
            r"(^test|^tdd|testing$|tdd$|playwright|e2e|qa$|browser-qa|"
            r"debugging|debug$|aoti-debug|cookie-debugging|verification|"
            r"eval-harness|agent-eval|doubt-driven|check-work|review-bugbot|"
            r"receiving-code-review|requesting-code-review|code-review|"
            r"troubleshooting|diagnosing)"
        ),
    ),
    (
        "db_",
        re.compile(
            r"(^db-|^sql|^mysql|^postgres|^supabase|^clickhouse|^redis|"
            r"^bigquery|^bigtable|^databricks|^dbt-|^dataform|^data-|"
            r"database|firestore|spanner|alloydb|cloudsql|lakehouse|"
            r"prisma|jpa|mybatis|schema-mapping|adbc|csv-wrangling|"
            r"dataset|etl|pipeline|spark|airflow|dataflow|composer|"
            r"gcp-data|gcp-managed|gcp-pipeline|gcp-spark|google-cloud-storage|"
            r"storage|inventory-demand)"
        ),
    ),
    (
        "infra_",
        re.compile(
            r"(^infra|^deploy|^docker|^k8s|^kubernetes|^cloudflare|^vercel|"
            r"^railway|^uncloud|^homelab|^network|^cisco|^netmiko|^gcp-|"
            r"^firebase|^flox|^instabox|^sandbox|^wrangler|^git-|^github-|"
            r"^gh-|^using-git|finishing-a-development-branch|ci-cd|cicd|"
            r"canary|daemons|env-vars|domains|cdn-caching|durable-objects|"
            r"gateway-workers|workers-|queues|prefect|xcode-project|"
            r"android-cli|android-device|cf-cli|uv$|bun-runtime|vite-patterns|"
            r"nextjs-on-cloudflare|nextjs-turbopack|resolving-mcp-region|"
            r"managed-airflow|enforcing-resource)"
        ),
    ),
    (
        "perf_",
        re.compile(
            r"(^perf|^benchmark|optimization|optimizer|latency|memory-leak|"
            r"web-perf|debug-optimize|cache|caching|context-budget|"
            r"token-budget|token-card|strategic-compact|cost-tracking|"
            r"cost-aware|ecc-tools-cost|code-graph|codehealth|custom-metrics|"
            r"connections-optimizer|data-throughput|parallel-execution|"
            r"react-performance|workers-profiling|rea-analysis-optimization|"
            r"project-audit-optimizer)"
        ),
    ),
    (
        "ai_",
        re.compile(
            r"(^ai-|^agent|^mcp|^llm|^rag|^weknora|^pixelrag|^pytorch|^omega|"
            r"^tensorflow|^mle-|^ml-|^gemini|^openai|^claude|^codex|^deepseek|"
            r"^openclaw|^nanoclaw|^hyperframes|^remotion|^manim|^sora|^raea|"
            r"^video-|^image|^imagine|^speech|^fal-ai|^gpt-image|^genie-|"
            r"prompt|context-engineering|curate-context|cursor-context|"
            r"continuous-learning|unified-memory|autonomous|gan-style|"
            r"chatbot|recsys|foundation-models|bengali-nlp|predictingthepast|"
            r"book-to-skill|brainstorming|council|santa-method|loop|"
            r"iterative-retrieval|search-first|deep-research|research-ops|"
            r"subagent|dispatching-parallel|team-|dmux|dev-team|orch-|"
            r"orchestration|plan-|planning-|writing-plans|executing-plans|"
            r"spec-driven|speckit|intent-driven|source-driven|blueprint|"
            r"ralphinho|recursive-decision|operator-approval|self-evaluation|"
            r"introspection|harness|is-agentic|build-agents|agents-sdk|"
            r"chat-sdk|chatgpt-apps|flags-sdk|sdk$|videodb|tasteforge)"
        ),
    ),
    (
        "doc_",
        re.compile(
            r"(^doc|^docs|^pdf|^docx|^pptx|^xlsx|^article|^report|"
            r"^writing|^citation|^literature|^paper-|^scientific-|"
            r"changelog|copywriter|simple-english|microsoft-docs|"
            r"documentation-lookup|notebook|master-agreement|investor-|"
            r"architecture-decision|brownfield-retrospective|code-tour|"
            r"codebase-onboarding|living-docs|nutrient-document|"
            r"visa-doc|esign|guizang-ppt|frontend-slides|product-lens|"
            r"product-capability|competitive-|market-research|story-lifecycle)"
        ),
    ),
    (
        "social_",
        re.compile(
            r"(^social|^x-api|^jira|^canva|^pinterest|^zalo|^facebook|"
            r"^telegram|^shopee|^google-maps|^google-workspace|^gmail|"
            r"^gcalendar|^gdocs|^gdrive|^gsheets|^gslides|^mailtrap|"
            r"email-ops|messages-ops|unified-notifications|crosspost|"
            r"social-graph|social-publisher|marketing|seo$|lead-intelligence|"
            r"growth-log|content-engine|investor-outreach)"
        ),
    ),
    (
        "web_",
        re.compile(
            r"(^web-|^site-crawler|^route-discovery|^full-site-clone|"
            r"^browser-use|^chrome-|^data-scraper|^website-to-|"
            r"modern-web|develop-web-game|web-ai-reasoning|exa-search|"
            r"inspect-in-devtools)"
        ),
    ),
    (
        "special_",
        re.compile(
            r"(^alphafold|^alphagenome|^biomolecular|^chembl|^cheminformatics|"
            r"^clinical-trials|^clinvar|^dbsnp|^embl-|^encode-|^ensembl-|"
            r"^foldseek|^gnomad|^gtex|^human-protein|^interpro|^jaspar|"
            r"^map-ncbi|^map-uberon|^ncbi-|^openfda|^opentargets|^pdb-|"
            r"^protein-|^pubchem|^pubmed|^pymol|^quickgo|^rdkit|^reactome|"
            r"^string-database|^ucsc-|^unibind|^uniprot|^science-|"
            r"^healthcare|^blender|^bazi|^tuvi|^numerology|^vietnam-address|"
            r"^using-unity|^hatch-pet|^carrier-relationship|^customs-trade|"
            r"^customer-billing|^energy-procurement|^finance-billing|"
            r"^logistics-|^prediction-market|^production-scheduling|"
            r"^quality-nonconformance|^returns-reverse|^counterparty-|"
            r"^ito-|^basin$)"
        ),
    ),
    (
        "code_",
        re.compile(
            r"(^code|^coding|^cpp|^csharp|^fsharp|^dotnet|^golang|^rust|"
            r"^python|^java-|^kotlin|^swift|^perl|^django|^laravel|^rails|"
            r"^quarkus|^springboot|^fastapi|^nestjs|^nuxt|^react|^vue|"
            r"^angular|^typescript|^graphql|^aspnet|^backend|^fullstack|"
            r"^api-|^hexagonal|^cms-landing|^nodejs|^android-clean|"
            r"^error-handling|^routing-middleware|^contract-first|"
            r"^incremental-implementation|^change-impact|^module-|"
            r"^delivery-gate|^production-audit|^split-to-prs|"
            r"^conventional-commit|^plankton|^ecc-conventions|^using-superpowers|"
            r"^tinystruct|^create-a-backend|^create-feature|^create-api|"
            r"^create-ui|^database-migration|^debug-error|^fullstack-web|"
            r"^security-scan|^testing$|^origin$|^flagship$|^k2$|^eve$|"
            r"^extension-to-functions|^regex-vs-llm|^signature-porting|"
            r"^evm-token-decimals|^workspace-surface|^new-repo|^repo-scan|"
            r"^fast-anything|^runtime-cache|^content-hash)"
        ),
    ),
]


def classify_skill(name: str) -> str:
    """Return canonical prefixed skill name for any skill folder name."""
    if name.startswith(VALID_PREFIXES):
        return name
    if name in EXPLICIT_CANONICAL:
        return EXPLICIT_CANONICAL[name]
    if name.startswith("source-command-"):
        slug = name[len("source-command-") :]
        return f"cmd_{slug}"

    lower = name.lower()
    for prefix, pattern in CLASSIFICATION_RULES:
        if pattern.search(lower):
            return f"{prefix}{name}"
    return f"util_{name}"


def update_skill_frontmatter(skill_md: pathlib.Path, new_name: str) -> bool:
    """Ensure SKILL.md YAML frontmatter `name:` matches `new_name` (UTF-8 without BOM)."""
    if not skill_md.exists():
        return False
    raw = skill_md.read_text(encoding="utf-8-sig")
    if not raw.startswith("---"):
        return False
    end_idx = raw.find("\n---", 3)
    if end_idx == -1:
        return False

    frontmatter = raw[:end_idx]
    rest = raw[end_idx:]

    if re.search(r"(?m)^name:\s*.*$", frontmatter):
        updated_fm = re.sub(
            r"(?m)^name:\s*.*$",
            f"name: {new_name}",
            frontmatter,
            count=1,
        )
    else:
        updated_fm = frontmatter.rstrip("\r\n") + f"\nname: {new_name}"

    new_content = updated_fm + rest
    if new_content != raw:
        skill_md.write_text(new_content, encoding="utf-8", newline="\n")
        return True
    return False


def merge_into_target(src: pathlib.Path, dst: pathlib.Path) -> None:
    """Copy any files present in src that do not exist in dst, then remove src."""
    for item in src.rglob("*"):
        if item.is_file():
            rel = item.relative_to(src)
            target_file = dst / rel
            if not target_file.exists():
                target_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, target_file)
    shutil.rmtree(src)


def process_roots(apply: bool) -> dict:
    summary = {
        "apply": apply,
        "roots": {},
        "mapping": {},
        "prefix_counts": collections.Counter(),
    }

    for root in SKILL_ROOTS:
        if not root.exists():
            continue
        renamed = 0
        deduped = 0
        kept = 0
        fm_updated = 0
        root_actions = []

        # Sort so unprefixed folders are processed deterministically
        dirs = sorted([d for d in root.iterdir() if d.is_dir()], key=lambda p: p.name)
        for d in dirs:
            old_name = d.name
            new_name = classify_skill(old_name)
            summary["mapping"][old_name] = new_name

            if old_name == new_name:
                kept += 1
                summary["prefix_counts"][new_name.split("_", 1)[0] + "_"] += 1
                if apply and update_skill_frontmatter(d / "SKILL.md", new_name):
                    fm_updated += 1
                continue

            target = root / new_name
            if target.exists():
                deduped += 1
                root_actions.append({"action": "dedupe", "from": old_name, "to": new_name})
                if apply:
                    merge_into_target(d, target)
                    if update_skill_frontmatter(target / "SKILL.md", new_name):
                        fm_updated += 1
            else:
                renamed += 1
                summary["prefix_counts"][new_name.split("_", 1)[0] + "_"] += 1
                root_actions.append({"action": "rename", "from": old_name, "to": new_name})
                if apply:
                    d.rename(target)
                    if update_skill_frontmatter(target / "SKILL.md", new_name):
                        fm_updated += 1

        summary["roots"][str(root)] = {
            "renamed": renamed,
            "deduped": deduped,
            "kept": kept,
            "frontmatter_updated": fm_updated,
        }

    summary["prefix_counts"] = dict(summary["prefix_counts"].most_common())
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize skill names by functional group prefix.")
    parser.add_argument("--apply", action="store_true", help="Apply renames and deduplication on disk.")
    parser.add_argument("--dump-map", type=str, default="", help="Optional path to dump old->new JSON mapping.")
    args = parser.parse_args()

    result = process_roots(apply=args.apply)
    if args.dump_map:
        pathlib.Path(args.dump_map).write_text(
            json.dumps(result["mapping"], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    print(json.dumps({k: v for k, v in result.items() if k != "mapping"}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
