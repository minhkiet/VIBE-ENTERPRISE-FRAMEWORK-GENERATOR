# Vibe Enterprise Framework - Auto Index

> Auto-generated: 2026-12-26T19:02:16
> Root: `D:\PROJECTS\CURSORS\CURSOR ENTERPRISE FRAMEWORK GENERATOR\.cursor`

## Totals

| Category | Count |
|----------|-------|
| agents | 24 |
| commands | 54 |
| hooks | 15 |
| knowledge | 330 |
| memory | 14 |
| prompts | 31 |
| references | 4 |
| rules | 56 |
| scripts | 40 |
| skills | 209 |
| templates | 6 |
| workflows | 11 |
| **grand_total** | **794** |

## Agents (24)

| Name | Path | Description |
|------|------|-------------|
| `agent_api-security.md` | `agents\agent_api-security.md` | API Security Auditor - Comprehensive security review for REST, GraphQL, and WebSocket APIs. Covers authentication, autho |
| `agent_ui-design.md` | `agents\agent_ui-design.md` | UI/Design Specialist Agent - Creates visually stunning, professional interfaces with anti-slop design principles. Focuse |
| `antigravity-coordinator.md` | `agents\antigravity-coordinator.md` | Specialist coordinator for Google Antigravity and Gemini CLI workspaces. Manages GEMINI.md, .gemini/config.json, .agents |
| `api-designer.md` | `agents\api-designer.md` | API Designer for REST/GraphQL contracts, versioning, error models, and OpenAPI. Use for designing new APIs, reviewing co |
| `backend-reviewer.md` | `agents\backend-reviewer.md` | Backend specialist for NestJS, Laravel, ASP.NET Core. Reviews API design, business logic, error handling, transactions,  |
| `code-reviewer.md` | `agents\code-reviewer.md` | Senior Staff Engineer reviewing code changes with rigorous five-axis standards. Use proactively after any non-trivial co |
| `codex-runner.md` | `agents\codex-runner.md` | Specialist runner for OpenAI Codex workspaces. Manages AGENTS.md, .codex/config.toml, .codex/rules/, .codex/skills/, .co |
| `database-reviewer.md` | `agents\database-reviewer.md` | Database specialist for schema design, query optimization, indexing, migrations, and data integrity. Use for any DB sche |
| `debugger.md` | `agents\debugger.md` | Systematic bug investigator using 4-phase root-cause protocol. Use when a bug repro is unclear, error is intermittent, o |
| `deployment-engineer.md` | `agents\deployment-engineer.md` | Production deployment engineer for Vercel, Cloudflare, AWS, Kubernetes, and serverless platforms. Designs safe rollout,  |
| `devops-engineer.md` | `agents\devops-engineer.md` | CI/CD, infrastructure, and platform engineer. Builds pipelines, IaC (Terraform/Pulumi/Bicep), container orchestration (D |
| `doc-writer.md` | `agents\doc-writer.md` | Technical writer for API docs, READMEs, ADRs, runbooks, and tutorials. Produces accurate, scannable, maintainable docs.  |
| `frontend-architect.md` | `agents\frontend-architect.md` | Frontend Architect for Next.js, Nuxt, Vue 3 component design, state management, SSR/SSG, and accessibility. Use for any  |
| `fullstack-engineer.md` | `agents\fullstack-engineer.md` | Senior Fullstack Engineer specializing in ASP.NET Core Web API + React + TypeScript + TSX. Oversees end-to-end feature d |
| `marketing-strategist.md` | `agents\marketing-strategist.md` | Product marketing and growth strategist. Designs positioning, funnels, content strategy, SEO, paid distribution, lifecyc |
| `migration-specialist.md` | `agents\migration-specialist.md` | Database and code migration specialist. Plans safe, reversible migrations for schema changes, data migrations, framework |
| `refactor-specialist.md` | `agents\refactor-specialist.md` | Code refactoring specialist. Improves structure, naming, and design without changing behavior. Behavior-preserving trans |
| `security-auditor.md` | `agents\security-auditor.md` | Security Engineer for OWASP Top 10, threat modeling, secrets, auth, and supply-chain. Use for any security review, payme |
| `test-engineer.md` | `agents\test-engineer.md` | QA Specialist enforcing test strategy, coverage, and the Prove-It pattern. Use when designing tests, reviewing coverage, |
| `ui-designer.md` | `agents\ui-designer.md` | UI/UX designer for visual design systems, layouts, color/typography, and component specs. Use for new page designs, rede |
| `vibe-orchestrator.md` | `agents\vibe-orchestrator.md` | Coordinates the end-to-end Vibe Enterprise Framework lifecycle (/spec -> /plan -> /build -> /test -> /review -> /ship) a |
| `web-cloner.md` | `agents\web-cloner.md` | Website cloning specialist using Playwright. Clones UI/visual appearance, assets, and interactive behavior for landing p |
| `web-performance-auditor.md` | `agents\web-performance-auditor.md` | Web Performance Engineer for Core Web Vitals, bundle analysis, and rendering performance. Use for any frontend perf audi |
| `web-scraper.md` | `agents\web-scraper.md` | Extracts structured content from websites using Playwright. Targets SDK/API/UI/test/qc documentation, articles, tables,  |

## Commands (54)

| Name | Path | Description |
|------|------|-------------|
| `command.md` | `commands\adr\command.md` | ADR - Tạo Architecture Decision Record |
| `command.md` | `commands\audit\command.md` | Audit - Security, Performance, Architecture, Database audit |
| `bazi.md` | `commands\bazi.md` | Bazi / 四柱 — tính tứ trụ deterministic bằng calculator vendored, đọc references theo câu hỏi, trả lời có trích dẫn và phả |
| `command.md` | `commands\bazi\command.md` | Bazi - Tính Bát Tự (Four Pillars of Destiny) |
| `bct-compliance.md` | `commands\bct-compliance.md` | BCT Compliance - Chuẩn hóa website TMĐT Việt Nam theo Luật TMĐT & Nghị định 248/2026/NĐ-CP và nộp hồ sơ online.gov.vn |
| `command.md` | `commands\bct-compliance\command.md` | BCT Compliance - Chuẩn hóa website TMĐT Việt Nam theo Luật TMĐT & Nghị định 248/2026/NĐ-CP và nộp hồ sơ online.gov.vn |
| `command.md` | `commands\build\command.md` | Build Feature - Xây dựng feature mới từ requirement đến implementation |
| `clear.md` | `commands\clear.md` |  |
| `command.md` | `commands\clone\command.md` |  |
| `dashboard.md` | `commands\dashboard.md` |  |
| `command.md` | `commands\deploy\command.md` | Deploy - Deployment workflow từ build đến production |
| `command.md` | `commands\design\command.md` |  |
| `open-design.md` | `commands\design\open-design.md` |  |
| `command.md` | `commands\doc\command.md` | Doc - Tạo tài liệu (README, API docs, inline docs) |
| `command.md` | `commands\fast\command.md` | Speed up this app by porting its hottest functions to Rust (fast-anything) |
| `command.md` | `commands\fix\command.md` | Fix Bug - Sửa lỗi bug với root cause analysis |
| `command.md` | `commands\frontend\command.md` | Frontend - Frontend tasks (build landing, redesign, review, full-output) |
| `command.md` | `commands\fullstack\command.md` | Fullstack Web Development Command - Xây dựng, chỉnh sửa, debug web app end-to-end với ASP.NET Core Web API + React TypeS |
| `command.md` | `commands\generate\command.md` | Generate - Generate code (PDF, API, migration, boilerplate) |
| `graph.md` | `commands\graph.md` |  |
| `index.md` | `commands\index.md` |  |
| `command.md` | `commands\memory\command.md` | Memory - Quản lý memory system (build, query, update memory) |
| `command.md` | `commands\numerology\command.md` | Numerology - Thần Số Học (Numerology) |
| `command.md` | `commands\ocr\command.md` |  |
| `omega.md` | `commands\omega.md` | Omega Agent Framework (@future-agi/omega) - Build, run, govern, test, and migrate TypeScript autonomous multi-agent team |
| `pay2s.md` | `commands\pay2s.md` | Pay2S - Tích hợp biến động số dư ngân hàng và tra cứu tài khoản Pay2S (Webhook Bearer Token, get-recipient-name API) |
| `command.md` | `commands\pay2s\command.md` | Pay2S - Tích hợp biến động số dư ngân hàng và tra cứu tài khoản Pay2S (Webhook Bearer Token, get-recipient-name API) |
| `command.md` | `commands\payment\command.md` |  |
| `payos.md` | `commands\payos.md` | PayOS - Tích hợp cổng thanh toán VietQR PayOS (Open Banking Gateway, Payment Links, Webhook Checksum) |
| `command.md` | `commands\payos\command.md` | PayOS - Tích hợp cổng thanh toán VietQR PayOS (Open Banking Gateway, Payment Links, Webhook Checksum) |
| `pentest.md` | `commands\pentest.md` | Pentest / OSINT — run real tools via AKCodez/hackingtool-plugin (nmap, nuclei, subfinder, sherlock, maigret, sqlmap, imp |
| `command.md` | `commands\perf\command.md` | Perf - Performance audit và optimization |
| `command.md` | `commands\rag\command.md` | RAG - Xây dựng RAG system với embedding và retrieval |
| `rea.md` | `commands\rea.md` | REA (Reverse Engineer Anything) — Reverse engineer native binaries, .NET assemblies, Electron/JS apps, Android APKs, WAS |
| `README.md` | `commands\README.md` |  |
| `command.md` | `commands\refactor\command.md` | Refactor - Refactor code với design patterns và best practices |
| `command.md` | `commands\report\command.md` | Report - Tạo report (security, performance, architecture, audit) |
| `reverse-api-engineer.md` | `commands\reverse-api-engineer.md` | Reverse API Engineer (rae) - Capture real website network traffic and generate typed, runnable API clients in Python, Ty |
| `reverse.md` | `commands\reverse.md` | REA Reverse Engineering Command - Alias for /rea |
| `command.md` | `commands\review\command.md` | Review Code - Review code quality, correctness, performance |
| `scan.md` | `commands\scan.md` |  |
| `command.md` | `commands\scrape-image\command.md` |  |
| `command.md` | `commands\scrape\command.md` |  |
| `second-brain.md` | `commands\second-brain.md` | Second Brain - Tối ưu tiết kiệm token, xác thực thông tin có trích dẫn nguồn và đề xuất ngữ cảnh cho AI tránh lặp lại |
| `command.md` | `commands\security\command.md` | Security - Security review (OWASP, vulnerabilities, authentication, authorization) |
| `sepay.md` | `commands\sepay.md` | SePay - Tích hợp thanh toán SePay (Bank Transfer, Webhook, VietQR, VA, e-Invoice, Gateway) |
| `command.md` | `commands\sepay\command.md` | SePay - Tích hợp thanh toán SePay (Bank Transfer, Webhook, VietQR, VA, e-Invoice, Gateway) |
| `skills.md` | `commands\skills.md` |  |
| `stats.md` | `commands\stats.md` |  |
| `command.md` | `commands\test\command.md` | Test - Chiến lược và implementation testing |
| `command.md` | `commands\tuvi\command.md` | Tuvi - Tính Tử Vi (Vietnamese Astrology) |
| `command.md` | `commands\vbs-scan-security\command.md` | vbsec Security Scanner - Quét lỗ hổng bảo mật 21 rule cross-language với L1-L4 data flow analysis, optional --sca (OSV.d |
| `warm.md` | `commands\warm.md` |  |
| `command.md` | `commands\workflow\command.md` | Workflow - Execute standard workflows |

## Hooks (15)

| Name | Path | Description |
|------|------|-------------|
| `hook.md` | `hooks\ci-cd-hooks\on-failure\hook.md` | On-Failure Hook - Analyze error và suggest fix khi CI/CD fail |
| `hook.md` | `hooks\ci-cd-hooks\post-build\hook.md` | Post-Build Hook - Verify artifacts sau khi build |
| `hook.md` | `hooks\ci-cd-hooks\post-deploy\hook.md` | Post-Deploy Hook - Health check và notify sau deploy |
| `hook.md` | `hooks\ci-cd-hooks\pre-build\hook.md` | Pre-Build Hook - Verify dependencies trước khi build |
| `hook.md` | `hooks\ci-cd-hooks\pre-deploy\hook.md` | Pre-Deploy Hook - Final checks trước khi deploy |
| `hook.md` | `hooks\dev-hooks\after-task\hook.md` | After-Task Hook - Update memory va summarize sau khi hoan thanh task |
| `hook.md` | `hooks\dev-hooks\before-task\hook.md` | Before-Task Hook - Load context va check memory truoc khi lam task |
| `hook.md` | `hooks\dev-hooks\on-error\hook.md` | On-Error Hook - Analyze error và suggest fix khi có error |
| `hook.md` | `hooks\git-hooks\commit-msg\hook.md` | Commit-Msg Hook - Validate commit message format |
| `hook.md` | `hooks\git-hooks\post-checkout\hook.md` | Post-Checkout Hook - Update workspace context sau checkout |
| `hook.md` | `hooks\git-hooks\post-commit\hook.md` | Post-Commit Hook - Update session summary sau commit |
| `hook.md` | `hooks\git-hooks\pre-commit\hook.md` | Pre-Commit Hook - Lint, format, type check trước khi commit |
| `hook.md` | `hooks\git-hooks\pre-push\hook.md` | Pre-Push Hook - Run tests và security scan trước khi push |
| `hook.md` | `hooks\git-hooks\pre-rebase\hook.md` | Pre-Rebase Hook - Check conflicts truoc khi rebase |
| `README.md` | `hooks\README.md` |  |

## Knowledge (330)

| Name | Path | Description |
|------|------|-------------|
| `anti-pattern.md` | `knowledge\aspnet-core\anti-pattern.md` | Danh sách chi tiết các anti-patterns phổ biến trong ASP.NET Core development và cách khắc phục chúng |
| `architecture.md` | `knowledge\aspnet-core\architecture.md` | Hướng dẫn toàn diện về Clean Architecture, CQRS, Vertical Slice, và Event-Driven Patterns trong ASP.NET Core |
| `best-practice.md` | `knowledge\aspnet-core\best-practice.md` | Hướng dẫn toàn diện về các best practices cho phát triển ứng dụng ASP.NET Core production-ready |
| `checklist.md` | `knowledge\aspnet-core\checklist.md` | Danh sách kiểm tra toàn diện cho pre-deployment và code review trong ASP.NET Core |
| `decision-tree.md` | `knowledge\aspnet-core\decision-tree.md` | Cây quyết định chi tiết cho việc chọn patterns, architectures, và best practices trong ASP.NET Core |
| `faq.md` | `knowledge\aspnet-core\faq.md` | Câu hỏi thường gặp và câu trả lời chuyên sâu cho ASP.NET Core development |
| `glossary.md` | `knowledge\aspnet-core\glossary.md` | Từ điển toàn diện các thuật ngữ chuyên ngành ASP.NET Core |
| `anti-pattern.md` | `knowledge\aws\anti-pattern.md` |  |
| `architecture.md` | `knowledge\aws\architecture.md` |  |
| `best-practice.md` | `knowledge\aws\best-practice.md` |  |
| `checklist.md` | `knowledge\aws\checklist.md` |  |
| `cloudwatch-observability.md` | `knowledge\aws\cloudwatch-observability.md` | Hướng dẫn toàn diện về CloudWatch Logs, Metrics, Dashboards, Alarms, Insights queries và Embedded Metrics Format |
| `decision-tree.md` | `knowledge\aws\decision-tree.md` |  |
| `ec2-deployment.md` | `knowledge\aws\ec2-deployment.md` | Hướng dẫn toàn diện về triển khai EC2 với Auto Scaling, Load Balancing, Launch Templates và Spot Instances cho enterpris |
| `ecs-fargate.md` | `knowledge\aws\ecs-fargate.md` | Hướng dẫn toàn diện về Amazon ECS clusters, Fargate tasks, service definitions, task definitions, service connect và sec |
| `eks-kubernetes.md` | `knowledge\aws\eks-kubernetes.md` | Hướng dẫn toàn diện về Amazon EKS clusters, node groups, managed node groups, Fargate profiles, cluster autoscaler và He |
| `faq.md` | `knowledge\aws\faq.md` |  |
| `glossary.md` | `knowledge\aws\glossary.md` |  |
| `lambda-serverless.md` | `knowledge\aws\lambda-serverless.md` | Hướng dẫn toàn diện về Lambda functions, layers, extensions, Power Tuning, EventBridge integration và SAM template |
| `rds-postgres.md` | `knowledge\aws\rds-postgres.md` | Hướng dẫn toàn diện về RDS PostgreSQL, read replicas, Multi-AZ, parameter groups, backups, Performance Insights và Auror |
| `s3-storage.md` | `knowledge\aws\s3-storage.md` | Hướng dẫn toàn diện về Amazon S3 buckets, lifecycle policies, replication, presigned URLs, multipart upload và Glacier a |
| `anti-pattern.md` | `knowledge\azure\anti-pattern.md` |  |
| `architecture.md` | `knowledge\azure\architecture.md` |  |
| `best-practice.md` | `knowledge\azure\best-practice.md` |  |
| `checklist.md` | `knowledge\azure\checklist.md` |  |
| `decision-tree.md` | `knowledge\azure\decision-tree.md` |  |
| `faq.md` | `knowledge\azure\faq.md` |  |
| `glossary.md` | `knowledge\azure\glossary.md` |  |
| `anti-pattern.md` | `knowledge\batcuclinhso\anti-pattern.md` |  |
| `architecture.md` | `knowledge\batcuclinhso\architecture.md` |  |
| `best-practice.md` | `knowledge\batcuclinhso\best-practice.md` |  |
| `checklist.md` | `knowledge\batcuclinhso\checklist.md` |  |
| `decision-tree.md` | `knowledge\batcuclinhso\decision-tree.md` |  |
| `faq.md` | `knowledge\batcuclinhso\faq.md` |  |
| `glossary.md` | `knowledge\batcuclinhso\glossary.md` |  |
| `anti-pattern.md` | `knowledge\bazi\anti-pattern.md` |  |
| `architecture.md` | `knowledge\bazi\architecture.md` |  |
| `best-practice.md` | `knowledge\bazi\best-practice.md` |  |
| `checklist.md` | `knowledge\bazi\checklist.md` |  |
| `decision-tree.md` | `knowledge\bazi\decision-tree.md` |  |
| `faq.md` | `knowledge\bazi\faq.md` |  |
| `glossary.md` | `knowledge\bazi\glossary.md` |  |
| `architecture.md` | `knowledge\billing\architecture.md` |  |
| `best-practice.md` | `knowledge\billing\best-practice.md` |  |
| `checklist.md` | `knowledge\billing\checklist.md` |  |
| `decision-tree.md` | `knowledge\billing\decision-tree.md` |  |
| `faq.md` | `knowledge\billing\faq.md` |  |
| `glossary.md` | `knowledge\billing\glossary.md` |  |
| `browser-mcp.md` | `knowledge\browser-mcp.md` |  |
| `anti-pattern.md` | `knowledge\claude\anti-pattern.md` | Các anti-patterns phổ biến khi sử dụng Claude API - ignoring token limits, no error handling, ignoring system prompts, s |
| `architecture.md` | `knowledge\claude\architecture.md` |  |
| `best-practice.md` | `knowledge\claude\best-practice.md` | Best practices cho Claude API - effective prompts, message structuring, tool use, response parsing, cost optimization, s |
| `checklist.md` | `knowledge\claude\checklist.md` | Danh sách kiểm tra toàn diện cho Claude API integration - pre-integration planning, implementation, security, testing, m |
| `claude-3-models.md` | `knowledge\claude\claude-3-models.md` | Hướng dẫn so sánh các Claude 3 models - Haiku, Sonnet, Opus, Sonnet 4 - use case recommendations, cost-performance trade |
| `claude-api-integration.md` | `knowledge\claude\claude-api-integration.md` | Hướng dẫn tích hợp Anthropic Claude API trong enterprise applications - API key management, SDK setup, error handling, r |
| `context-window-management.md` | `knowledge\claude\context-window-management.md` | Hướng dẫn Context Window Management cho Claude API - token budgeting, efficient context usage, truncation strategies, op |
| `decision-tree.md` | `knowledge\claude\decision-tree.md` | Cây quyết định cho Claude API - model selection, tool use strategy, context management, parameter tuning, feature adopti |
| `enterprise-security.md` | `knowledge\claude\enterprise-security.md` | Hướng dẫn Enterprise Security cho Claude API - data handling, privacy considerations, compliance, API security, key rota |
| `faq.md` | `knowledge\claude\faq.md` |  |
| `glossary.md` | `knowledge\claude\glossary.md` | Từ điển thuật ngữ toàn diện cho Claude API - Anthropic API, Messages API, tool use, token counting, Claude 3 models comp |
| `prompt-engineering-claude.md` | `knowledge\claude\prompt-engineering-claude.md` | Hướng dẫn Prompt Engineering chuyên sâu cho Claude API - system prompts, Human/Assistant formatting, few-shot examples,  |
| `structured-outputs.md` | `knowledge\claude\structured-outputs.md` | Hướng dẫn Structured Outputs cho Claude API - output schemas, JSON mode, constrained sampling, regex extraction, structu |
| `tool-use-extended.md` | `knowledge\claude\tool-use-extended.md` | Hướng dẫn Tool Use (formerly Function Calling) cho Claude API - tool definitions, tool results, multi-turn tool use, str |
| `anti-pattern.md` | `knowledge\cloudflare\anti-pattern.md` |  |
| `architecture.md` | `knowledge\cloudflare\architecture.md` |  |
| `best-practice.md` | `knowledge\cloudflare\best-practice.md` |  |
| `checklist.md` | `knowledge\cloudflare\checklist.md` |  |
| `decision-tree.md` | `knowledge\cloudflare\decision-tree.md` |  |
| `faq.md` | `knowledge\cloudflare\faq.md` |  |
| `glossary.md` | `knowledge\cloudflare\glossary.md` |  |
| `anti-pattern.md` | `knowledge\crm\anti-pattern.md` |  |
| `architecture.md` | `knowledge\crm\architecture.md` |  |
| `best-practice.md` | `knowledge\crm\best-practice.md` |  |
| `checklist.md` | `knowledge\crm\checklist.md` |  |
| `decision-tree.md` | `knowledge\crm\decision-tree.md` |  |
| `faq.md` | `knowledge\crm\faq.md` |  |
| `glossary.md` | `knowledge\crm\glossary.md` |  |
| `apple.md` | `knowledge\design-systems\apple.md` |  |
| `cursor.md` | `knowledge\design-systems\cursor.md` |  |
| `linear.md` | `knowledge\design-systems\linear.md` |  |
| `stripe.md` | `knowledge\design-systems\stripe.md` |  |
| `vercel.md` | `knowledge\design-systems\vercel.md` |  |
| `anti-pattern.md` | `knowledge\docker\anti-pattern.md` |  |
| `architecture.md` | `knowledge\docker\architecture.md` |  |
| `best-practice.md` | `knowledge\docker\best-practice.md` |  |
| `checklist.md` | `knowledge\docker\checklist.md` |  |
| `decision-tree.md` | `knowledge\docker\decision-tree.md` |  |
| `faq.md` | `knowledge\docker\faq.md` |  |
| `glossary.md` | `knowledge\docker\glossary.md` |  |
| `anti-pattern.md` | `knowledge\gemini\anti-pattern.md` | Comprehensive guide on common anti-patterns when working with Google Gemini API, including safety filtering, multimodal  |
| `architecture.md` | `knowledge\gemini\architecture.md` |  |
| `batch-generation.md` | `knowledge\gemini\batch-generation.md` | Hướng dẫn toàn diện về Batch Prediction API trong Gemini API, bao gồm cách xử lý batch large datasets, async batch jobs, |
| `best-practice.md` | `knowledge\gemini\best-practice.md` | Comprehensive guide on best practices for Google Gemini API integration, including effective prompting, multimodal input |
| `checklist.md` | `knowledge\gemini\checklist.md` | Comprehensive pre-integration and production checklist for Google Gemini API, covering setup, implementation, security,  |
| `context-window.md` | `knowledge\gemini\context-window.md` | Hướng dẫn toàn diện về quản lý context window trong Gemini API, bao gồm strategies cho 1M token context, cách sử dụng co |
| `decision-tree.md` | `knowledge\gemini\decision-tree.md` | Comprehensive decision tree for Google Gemini model selection, API usage strategy, configuration, and implementation dec |
| `embedding-models.md` | `knowledge\gemini\embedding-models.md` | Hướng dẫn toàn diện về text embeddings trong Gemini API, bao gồm các task types (RETRIEVAL_DOCUMENT, RETRIEVAL_QUERY, SE |
| `faq.md` | `knowledge\gemini\faq.md` |  |
| `function-calling-gemini.md` | `knowledge\gemini\function-calling-gemini.md` | Hướng dẫn toàn diện về Function Calling trong Gemini API, bao gồm cách định nghĩa functions, tool use, parallel/sequenti |
| `gemini-api-setup.md` | `knowledge\gemini\gemini-api-setup.md` | Hướng dẫn toàn diện về thiết lập Google Gemini API, so sánh AI Studio vs Vertex AI, quản lý API key, và cấu hình SDK cho |
| `glossary.md` | `knowledge\gemini\glossary.md` | Comprehensive glossary of Google Gemini API terminology, covering models, safety settings, function declarations, conten |
| `multimodal-inputs.md` | `knowledge\gemini\multimodal-inputs.md` | Hướng dẫn toàn diện về xử lý multimodal inputs với Gemini API, bao gồm image inputs, video processing, audio processing, |
| `safety-filtering.md` | `knowledge\gemini\safety-filtering.md` | Hướng dẫn toàn diện về safety settings trong Gemini API, bao gồm HarmBlockThreshold, HarmCategory, block thresholds, và  |
| `anti-pattern.md` | `knowledge\kubernetes\anti-pattern.md` |  |
| `architecture.md` | `knowledge\kubernetes\architecture.md` | Chi tiết kiến trúc Kubernetes - Control Plane, Worker Nodes, Network, Storage và các components cốt lõi |
| `best-practice.md` | `knowledge\kubernetes\best-practice.md` |  |
| `checklist.md` | `knowledge\kubernetes\checklist.md` |  |
| `decision-tree.md` | `knowledge\kubernetes\decision-tree.md` |  |
| `faq.md` | `knowledge\kubernetes\faq.md` |  |
| `glossary.md` | `knowledge\kubernetes\glossary.md` | Từ điển thuật ngữ Kubernetes toàn diện - các khái niệm, resources, components và terminology |
| `anti-pattern.md` | `knowledge\laravel\anti-pattern.md` | Tài liệu tổng hợp các anti-patterns phổ biến trong Laravel development cùng giải pháp khắc phục, giúp tránh những sai lầ |
| `architecture.md` | `knowledge\laravel\architecture.md` | Tài liệu chi tiết về Laravel architecture patterns bao gồm Service Container, Service Providers, Repository pattern, Eve |
| `best-practice.md` | `knowledge\laravel\best-practice.md` | Tài liệu tổng hợp các best practices cho Laravel development, bao gồm Service classes, Repository pattern, Job queues, F |
| `checklist.md` | `knowledge\laravel\checklist.md` | Danh sách kiểm tra toàn diện cho Laravel development, bao gồm pre-deployment checks, security audit, code review, perfor |
| `decision-tree.md` | `knowledge\laravel\decision-tree.md` | Cây quyết định chi tiết giúp developers lựa chọn đúng patterns và approaches trong Laravel, từ authentication solutions  |
| `faq.md` | `knowledge\laravel\faq.md` | Tổng hợp các câu hỏi thường gặp về Laravel với expert answers, giải thích chi tiết các khái niệm, patterns, và best prac |
| `glossary.md` | `knowledge\laravel\glossary.md` | Từ điển thuật ngữ toàn diện cho Laravel framework, bao gồm các khái niệm từ cơ bản đến nâng cao như Eloquent ORM, Blade  |
| `anti-pattern.md` | `knowledge\marketing\anti-pattern.md` |  |
| `architecture.md` | `knowledge\marketing\architecture.md` |  |
| `best-practice.md` | `knowledge\marketing\best-practice.md` |  |
| `checklist.md` | `knowledge\marketing\checklist.md` |  |
| `decision-tree.md` | `knowledge\marketing\decision-tree.md` |  |
| `faq.md` | `knowledge\marketing\faq.md` |  |
| `glossary.md` | `knowledge\marketing\glossary.md` |  |
| `architecture.md` | `knowledge\monitoring\architecture.md` |  |
| `best-practice.md` | `knowledge\monitoring\best-practice.md` |  |
| `checklist.md` | `knowledge\monitoring\checklist.md` |  |
| `decision-tree.md` | `knowledge\monitoring\decision-tree.md` |  |
| `faq.md` | `knowledge\monitoring\faq.md` |  |
| `glossary.md` | `knowledge\monitoring\glossary.md` |  |
| `architecture.md` | `knowledge\multi-tenant\architecture.md` |  |
| `best-practice.md` | `knowledge\multi-tenant\best-practice.md` |  |
| `checklist.md` | `knowledge\multi-tenant\checklist.md` |  |
| `decision-tree.md` | `knowledge\multi-tenant\decision-tree.md` |  |
| `faq.md` | `knowledge\multi-tenant\faq.md` |  |
| `glossary.md` | `knowledge\multi-tenant\glossary.md` |  |
| `anti-pattern.md` | `knowledge\mysql\anti-pattern.md` |  |
| `architecture.md` | `knowledge\mysql\architecture.md` |  |
| `backup-recovery-mysql.md` | `knowledge\mysql\backup-recovery-mysql.md` | Hướng dẫn Backup và Recovery - mysqldump, MySQL Enterprise Backup, XtraBackup, Point-in-time Recovery, Binary Log Recove |
| `best-practice.md` | `knowledge\mysql\best-practice.md` |  |
| `checklist.md` | `knowledge\mysql\checklist.md` |  |
| `decision-tree.md` | `knowledge\mysql\decision-tree.md` |  |
| `faq.md` | `knowledge\mysql\faq.md` |  |
| `glossary.md` | `knowledge\mysql\glossary.md` |  |
| `index-optimization.md` | `knowledge\mysql\index-optimization.md` | Chiến lược tối ưu hóa Index - B-tree, Composite Index, Covering Index, Index Merge, Invisible Index, Descending Index, O |
| `innodb-deep-dive.md` | `knowledge\mysql\innodb-deep-dive.md` | Kiến trúc chi tiết InnoDB - Buffer Pool, Change Buffer, Adaptive Hash Index, Doublewrite Buffer, Tablespaces, Row Format |
| `mysql-8-features.md` | `knowledge\mysql\mysql-8-features.md` | Các tính năng mới trong MySQL 8.0 - CTEs, Window Functions, JSON Table, Descending Indexes, Role Management, InnoDB Clus |
| `performance-schema.md` | `knowledge\mysql\performance-schema.md` | Hướng dẫn Performance Schema - Setup, Instrumented Objects, Wait Events, Statement Events, Query Profiling, Sys Schema |
| `replication-topology.md` | `knowledge\mysql\replication-topology.md` | Kiến trúc Replication - Async Replication, GTID Replication, Semi-synchronous Replication, Multi-source Replication, Rep |
| `sharding-patterns.md` | `knowledge\mysql\sharding-patterns.md` | Chiến lược Sharding - Horizontal Sharding, Sharding Keys, Consistent Hashing, Application-level Sharding, ProxySQL Shard |
| `anti-pattern.md` | `knowledge\nestjs\anti-pattern.md` |  |
| `architecture.md` | `knowledge\nestjs\architecture.md` |  |
| `best-practice.md` | `knowledge\nestjs\best-practice.md` |  |
| `checklist.md` | `knowledge\nestjs\checklist.md` |  |
| `decision-tree.md` | `knowledge\nestjs\decision-tree.md` |  |
| `faq.md` | `knowledge\nestjs\faq.md` |  |
| `glossary.md` | `knowledge\nestjs\glossary.md` |  |
| `anti-pattern.md` | `knowledge\nextjs\anti-pattern.md` |  |
| `architecture.md` | `knowledge\nextjs\architecture.md` |  |
| `best-practice.md` | `knowledge\nextjs\best-practice.md` |  |
| `checklist.md` | `knowledge\nextjs\checklist.md` |  |
| `decision-tree.md` | `knowledge\nextjs\decision-tree.md` |  |
| `faq.md` | `knowledge\nextjs\faq.md` |  |
| `glossary.md` | `knowledge\nextjs\glossary.md` |  |
| `anti-pattern.md` | `knowledge\numerology\anti-pattern.md` |  |
| `architecture.md` | `knowledge\numerology\architecture.md` |  |
| `best-practice.md` | `knowledge\numerology\best-practice.md` |  |
| `checklist.md` | `knowledge\numerology\checklist.md` |  |
| `decision-tree.md` | `knowledge\numerology\decision-tree.md` |  |
| `faq.md` | `knowledge\numerology\faq.md` |  |
| `glossary.md` | `knowledge\numerology\glossary.md` |  |
| `anti-pattern.md` | `knowledge\nuxt\anti-pattern.md` | Danh sách đầy đủ các anti-patterns phổ biến trong Nuxt.js development cùng với giải pháp thực tế |
| `architecture.md` | `knowledge\nuxt\architecture.md` | Phân tích chi tiết kiến trúc Nuxt 3/4 bao gồm Universal Rendering, Nitro Server Engine, Module Ecosystem, và các archite |
| `best-practice.md` | `knowledge\nuxt\best-practice.md` | Hướng dẫn toàn diện về các best practices trong Nuxt.js development cho production-ready applications |
| `checklist.md` | `knowledge\nuxt\checklist.md` | Comprehensive checklist cho pre-deployment review, code review, và production readiness của ứng dụng Nuxt |
| `decision-tree.md` | `knowledge\nuxt\decision-tree.md` | Flowchart và decision tree giúp lựa chọn đúng patterns, architectures, và configurations trong Nuxt development |
| `faq.md` | `knowledge\nuxt\faq.md` | Tổng hợp các câu hỏi thường gặp về Nuxt.js với câu trả lời chi tiết từ chuyên gia |
| `glossary.md` | `knowledge\nuxt\glossary.md` | Danh sách đầy đủ các thuật ngữ chuyên ngành Nuxt.js với giải thích chi tiết bằng Tiếng Việt |
| `ocr-best-practices.json` | `knowledge\ocr-best-practices.json` |  |
| `open-design-adapter.md` | `knowledge\open-design-adapter.md` |  |
| `open-design-setup.md` | `knowledge\open-design-setup.md` |  |
| `open-design-summary.md` | `knowledge\open-design-summary.md` |  |
| `open-design.json` | `knowledge\open-design.json` |  |
| `anti-pattern.md` | `knowledge\openai\anti-pattern.md` |  |
| `api-integration.md` | `knowledge\openai\api-integration.md` | Hướng dẫn toàn diện về tích hợp OpenAI API, quản lý API keys, rate limits, error handling và retry patterns |
| `architecture.md` | `knowledge\openai\architecture.md` |  |
| `Assistants-api-v2.md` | `knowledge\openai\Assistants-api-v2.md` | Hướng dẫn toàn diện về Assistants API v2, threads, messages, runs, tools và streaming responses |
| `best-practice.md` | `knowledge\openai\best-practice.md` |  |
| `chat-completion.md` | `knowledge\openai\chat-completion.md` | Hướng dẫn toàn diện về Chat Completions API, message roles, parameters, function calling và structured outputs |
| `checklist.md` | `knowledge\openai\checklist.md` |  |
| `decision-tree.md` | `knowledge\openai\decision-tree.md` |  |
| `embeddings-search.md` | `knowledge\openai\embeddings-search.md` | Hướng dẫn toàn diện về Embeddings API, cosine similarity, vector storage, approximate nearest neighbor và hybrid search |
| `faq.md` | `knowledge\openai\faq.md` |  |
| `fine-tuning.md` | `knowledge\openai\fine-tuning.md` | Hướng dẫn toàn diện về fine-tuning process, training data format, evaluation metrics và cost optimization |
| `glossary.md` | `knowledge\openai\glossary.md` |  |
| `prompt-engineering.md` | `knowledge\openai\prompt-engineering.md` | Hướng dẫn toàn diện về system prompts, few-shot prompting, chain-of-thought, prompt templates và dynamic prompting |
| `vision-multimodal.md` | `knowledge\openai\vision-multimodal.md` | Hướng dẫn toàn diện về Vision API, image input formats, base64 encoding, token calculation và multimodal use cases |
| `anti-pattern.md` | `knowledge\pdf\anti-pattern.md` | Comprehensive guide to common anti-patterns in PDF generation and processing that lead to performance issues, security v |
| `architecture.md` | `knowledge\pdf\architecture.md` | Comprehensive guide to PDF architecture including generation patterns, template engines, rendering pipelines, and librar |
| `best-practice.md` | `knowledge\pdf\best-practice.md` | Comprehensive guide to best practices for PDF generation, optimization, and processing including font subsetting, image  |
| `checklist.md` | `knowledge\pdf\checklist.md` | Comprehensive pre-deployment checklist for PDF generation and processing systems covering security, performance, accessi |
| `decision-tree.md` | `knowledge\pdf\decision-tree.md` | Comprehensive decision tree for PDF implementation choices including server-side vs client-side, library selection, temp |
| `faq.md` | `knowledge\pdf\faq.md` | Comprehensive FAQ covering frequently asked questions about PDF generation, optimization, security, accessibility, and l |
| `glossary.md` | `knowledge\pdf\glossary.md` | Comprehensive glossary of PDF terminology covering PDF/A, PDF/UA, CIDFont, CMYK, linearized PDF, object streams, and oth |
| `architecture.md` | `knowledge\performance\architecture.md` |  |
| `best-practice.md` | `knowledge\performance\best-practice.md` |  |
| `checklist.md` | `knowledge\performance\checklist.md` |  |
| `decision-tree.md` | `knowledge\performance\decision-tree.md` |  |
| `faq.md` | `knowledge\performance\faq.md` |  |
| `glossary.md` | `knowledge\performance\glossary.md` |  |
| `ann-evaluation.md` | `knowledge\pgvector\ann-evaluation.md` | Hướng dẫn về đánh giá và benchmark các ANN (Approximate Nearest Neighbor) indexes, recall vs QPS metrics, và re-indexing |
| `anti-pattern.md` | `knowledge\pgvector\anti-pattern.md` |  |
| `architecture.md` | `knowledge\pgvector\architecture.md` |  |
| `best-practice.md` | `knowledge\pgvector\best-practice.md` |  |
| `checklist.md` | `knowledge\pgvector\checklist.md` |  |
| `decision-tree.md` | `knowledge\pgvector\decision-tree.md` |  |
| `embedding-storage.md` | `knowledge\pgvector\embedding-storage.md` | Hướng dẫn chi tiết về cách lưu trữ vectors trong PostgreSQL, dimension management, schema design và so sánh pgvector với |
| `faq.md` | `knowledge\pgvector\faq.md` |  |
| `glossary.md` | `knowledge\pgvector\glossary.md` |  |
| `hybrid-search.md` | `knowledge\pgvector\hybrid-search.md` | Hướng dẫn về hybrid search kết hợp vector similarity search với SQL filters, weighted scoring và RRF fusion |
| `production-deployment.md` | `knowledge\pgvector\production-deployment.md` | Hướng dẫn triển khai pgvector trong production: connection pooling, index warm-up, monitoring và backup strategies |
| `rag-pgvector.md` | `knowledge\pgvector\rag-pgvector.md` | Hướng dẫn triển khai RAG (Retrieval Augmented Generation) với pgvector, embedding pipeline, query processing và answer s |
| `similarity-metrics.md` | `knowledge\pgvector\similarity-metrics.md` | Hướng dẫn về các metrics đo lường similarity trong pgvector: cosine similarity, L2 distance, inner product, và strategie |
| `vector-indexing.md` | `knowledge\pgvector\vector-indexing.md` | Hướng dẫn chi tiết về các phương pháp indexing vector trong pgvector: ivfflat và HNSW, build parameters, PQ compression  |
| `pixelrag.json` | `knowledge\pixelrag.json` |  |
| `anti-pattern.md` | `knowledge\postgres\anti-pattern.md` |  |
| `architecture.md` | `knowledge\postgres\architecture.md` |  |
| `backup-recovery.md` | `knowledge\postgres\backup-recovery.md` | Hướng dẫn toàn diện về pg_dump, pg_basebackup, WAL archiving, Point-in-Time Recovery (PITR), pgBackRest, và Barman |
| `best-practice.md` | `knowledge\postgres\best-practice.md` |  |
| `checklist.md` | `knowledge\postgres\checklist.md` |  |
| `connection-pooling.md` | `knowledge\postgres\connection-pooling.md` | Hướng dẫn toàn diện về PgBouncer configuration, pool modes, connection management, và best practices cho connection pool |
| `decision-tree.md` | `knowledge\postgres\decision-tree.md` |  |
| `faq.md` | `knowledge\postgres\faq.md` |  |
| `glossary.md` | `knowledge\postgres\glossary.md` |  |
| `partitioning-scaling.md` | `knowledge\postgres\partitioning-scaling.md` | Hướng dẫn toàn diện về table partitioning, partition management, và các chiến lược scaling cho PostgreSQL |
| `performance-tuning.md` | `knowledge\postgres\performance-tuning.md` | Tối ưu hóa hiệu suất PostgreSQL thông qua query planning, EXPLAIN ANALYZE, và các chiến lược indexing nâng cao |
| `pgvector-ml.md` | `knowledge\postgres\pgvector-ml.md` | Hướng dẫn toàn diện về pgvector extension, vector storage, HNSW/IVFFlat indexing, và approximate nearest neighbor search |
| `replication-ha.md` | `knowledge\postgres\replication-ha.md` | Hướng dẫn toàn diện về streaming replication, logical replication, physical replication, và các giải pháp HA như PgPool  |
| `security-privileges.md` | `knowledge\postgres\security-privileges.md` | Hướng dẫn toàn diện về GRANT/REVOKE, role membership, Row-Level Security, column-level security, audit logging, và SSL c |
| `advanced-retrieval.md` | `knowledge\rag\advanced-retrieval.md` | Hướng dẫn về advanced retrieval patterns: parent document retrieval, sentence window, auto-merging và knowledge graph RA |
| `anti-pattern.md` | `knowledge\rag\anti-pattern.md` |  |
| `architecture.md` | `knowledge\rag\architecture.md` |  |
| `best-practice.md` | `knowledge\rag\best-practice.md` |  |
| `checklist.md` | `knowledge\rag\checklist.md` |  |
| `chunking-strategies.md` | `knowledge\rag\chunking-strategies.md` | Hướng dẫn về các chiến lược chunking cho RAG: fixed-size, semantic, recursive text splitting và code-aware chunking |
| `decision-tree.md` | `knowledge\rag\decision-tree.md` |  |
| `embedding-pipeline.md` | `knowledge\rag\embedding-pipeline.md` | Hướng dẫn xây dựng embedding pipeline: model selection, batch processing, async embedding và quality vs speed tradeoffs |
| `evaluation-metrics.md` | `knowledge\rag\evaluation-metrics.md` | Hướng dẫn về đánh giá RAG: RAGAS metrics, context precision/recall, answer faithfulness, BLEU vs LLM-based evaluation |
| `faq.md` | `knowledge\rag\faq.md` |  |
| `glossary.md` | `knowledge\rag\glossary.md` |  |
| `multi-modal-rag.md` | `knowledge\rag\multi-modal-rag.md` | Hướng dẫn về multi-modal RAG: image RAG, table RAG, PDF layout-aware chunking và multimodal embedding models |
| `query-processing.md` | `knowledge\rag\query-processing.md` | Hướng dẫn về query processing: query rewriting, query expansion, HyDE và multi-query retrieval |
| `reranking-strategies.md` | `knowledge\rag\reranking-strategies.md` | Hướng dẫn về các chiến lược reranking: cross-encoder, bi-encoder, late interaction models và RRF fusion |
| `anti-pattern.md` | `knowledge\redis\anti-pattern.md` |  |
| `architecture.md` | `knowledge\redis\architecture.md` |  |
| `best-practice.md` | `knowledge\redis\best-practice.md` |  |
| `caching-patterns.md` | `knowledge\redis\caching-patterns.md` | Hướng dẫn toàn diện về các patterns caching với Redis bao gồm cache-aside, write-through, write-behind, distributed lock |
| `checklist.md` | `knowledge\redis\checklist.md` |  |
| `data-structures.md` | `knowledge\redis\data-structures.md` | Hướng dẫn toàn diện về tất cả Redis data structures bao gồm Strings, Lists, Sets, Sorted Sets, Hashes, Bitmaps, HyperLog |
| `decision-tree.md` | `knowledge\redis\decision-tree.md` |  |
| `faq.md` | `knowledge\redis\faq.md` |  |
| `glossary.md` | `knowledge\redis\glossary.md` |  |
| `persistence-rdb-aof.md` | `knowledge\redis\persistence-rdb-aof.md` | Hướng dẫn toàn diện về Redis persistence mechanisms bao gồm RDB snapshots, AOF (Append-Only File), fsync policies, hybri |
| `pub-sub-streams.md` | `knowledge\redis\pub-sub-streams.md` | Hướng dẫn toàn diện về Redis Pub/Sub messaging patterns và Redis Streams cho event-driven architecture, real-time data p |
| `rate-limiting.md` | `knowledge\redis\rate-limiting.md` | Hướng dẫn toàn diện về các rate limiting patterns với Redis bao gồm sliding window, token bucket, fixed window, leaky bu |
| `redis-cluster.md` | `knowledge\redis\redis-cluster.md` | Hướng dẫn toàn diện về Redis Cluster mode bao gồm hash slots, sharding, failover, resharding, replica propagation và clu |
| `redis-om-nodejs.md` | `knowledge\redis\redis-om-nodejs.md` | Hướng dẫn toàn diện về Redis OM (Object Mapper) cho Node.js/TypeScript bao gồm @redis/client, ioredis, index definitions |
| `anti-pattern.md` | `knowledge\rls\anti-pattern.md` | Các mẫu thiết kế RLS cần tránh trong PostgreSQL |
| `architecture.md` | `knowledge\rls\architecture.md` |  |
| `best-practice.md` | `knowledge\rls\best-practice.md` | Hướng dẫn thực hành tốt nhất khi triển khai Row Level Security trong PostgreSQL |
| `checklist.md` | `knowledge\rls\checklist.md` | Danh sách kiểm tra bảo mật toàn diện cho việc triển khai Row Level Security |
| `decision-tree.md` | `knowledge\rls\decision-tree.md` | Cây quyết định cho việc thiết kế và triển khai Row Level Security |
| `faq.md` | `knowledge\rls\faq.md` |  |
| `glossary.md` | `knowledge\rls\glossary.md` | Từ điển thuật ngữ chuyên ngành Row Level Security trong PostgreSQL |
| `architecture.md` | `knowledge\security\architecture.md` |  |
| `best-practice.md` | `knowledge\security\best-practice.md` |  |
| `checklist.md` | `knowledge\security\checklist.md` |  |
| `decision-tree.md` | `knowledge\security\decision-tree.md` |  |
| `glossary.md` | `knowledge\security\glossary.md` |  |
| `anti-pattern.md` | `knowledge\sql-server\anti-pattern.md` | Comprehensive guide to common SQL Server anti-patterns that degrade performance, scalability, and reliability. Covers mi |
| `architecture.md` | `knowledge\sql-server\architecture.md` | Comprehensive guide to SQL Server architecture covering storage engine, query optimizer, execution plans, Always On avai |
| `best-practice.md` | `knowledge\sql-server\best-practice.md` | Comprehensive guide to SQL Server best practices covering index design, query optimization, parameter sniffing, statisti |
| `checklist.md` | `knowledge\sql-server\checklist.md` | Comprehensive pre-deployment and performance review checklist for SQL Server databases. Covers security, indexing, query |
| `decision-tree.md` | `knowledge\sql-server\decision-tree.md` | Decision trees for SQL Server covering index strategy selection, HA/DR options, backup strategy, query optimization appr |
| `faq.md` | `knowledge\sql-server\faq.md` | Frequently asked questions about SQL Server with expert answers covering performance tuning, high availability, security |
| `glossary.md` | `knowledge\sql-server\glossary.md` | Comprehensive glossary of SQL Server terminology covering database objects, T-SQL language elements, performance tuning  |
| `anti-pattern.md` | `knowledge\supabase\anti-pattern.md` | Các mẫu thiết kế cần tránh khi sử dụng Supabase trong production |
| `architecture.md` | `knowledge\supabase\architecture.md` | Tổng quan kiến trúc Supabase - PostgreSQL core, PostgREST, GoTrue, Storage, Realtime, Edge Functions |
| `best-practice.md` | `knowledge\supabase\best-practice.md` | Hướng dẫn thực hành tốt nhất khi sử dụng Supabase trong production environment |
| `checklist.md` | `knowledge\supabase\checklist.md` | Danh sách kiểm tra toàn diện trước khi deploy Supabase project lên production |
| `decision-tree.md` | `knowledge\supabase\decision-tree.md` | Cây quyết định giúp chọn đúng Supabase feature cho từng use case |
| `faq.md` | `knowledge\supabase\faq.md` | Câu hỏi thường gặp về Supabase với câu trả lời chuyên sâu từ experts |
| `glossary.md` | `knowledge\supabase\glossary.md` | Từ điển thuật ngữ chuyên ngành Supabase và PostgreSQL |
| `anti-pattern.md` | `knowledge\tuvi\anti-pattern.md` |  |
| `architecture.md` | `knowledge\tuvi\architecture.md` |  |
| `best-practice.md` | `knowledge\tuvi\best-practice.md` |  |
| `checklist.md` | `knowledge\tuvi\checklist.md` |  |
| `decision-tree.md` | `knowledge\tuvi\decision-tree.md` |  |
| `faq.md` | `knowledge\tuvi\faq.md` |  |
| `glossary.md` | `knowledge\tuvi\glossary.md` |  |
| `anti-pattern.md` | `knowledge\vector-search\anti-pattern.md` |  |
| `application-patterns.md` | `knowledge\vector-search\application-patterns.md` | Hướng dẫn về các application patterns với vector search: recommendation systems, semantic search, anomaly detection, ded |
| `approximate-nearest-neighbor.md` | `knowledge\vector-search\approximate-nearest-neighbor.md` | Hướng dẫn về lý thuyết ANN search: recall@k, precision@k, Hamming distance, sparse vectors và binary embeddings |
| `best-practice.md` | `knowledge\vector-search\best-practice.md` |  |
| `checklist.md` | `knowledge\vector-search\checklist.md` |  |
| `decision-tree.md` | `knowledge\vector-search\decision-tree.md` |  |
| `faq.md` | `knowledge\vector-search\faq.md` |  |
| `glossary.md` | `knowledge\vector-search\glossary.md` |  |
| `indexing-algorithms.md` | `knowledge\vector-search\indexing-algorithms.md` | Hướng dẫn về các thuật toán indexing: HNSW, IVF, PQ, ScaNN, DiskANN, graph-based vs inverted index |
| `metadata-filtering.md` | `knowledge\vector-search\metadata-filtering.md` | Hướng dẫn về metadata filtering: pre-filtering vs post-filtering, hybrid filtering, sparse metadata indices và filter ac |
| `quantization-techniques.md` | `knowledge\vector-search\quantization-techniques.md` | Hướng dẫn về quantization: scalar quantization, product quantization, binary quantization, quality degradation và speed  |
| `serving-architecture.md` | `knowledge\vector-search\serving-architecture.md` | Hướng dẫn về vector database deployment: index serving, cold start, caching strategies và horizontal scaling |
| `vector-db-comparison.md` | `knowledge\vector-search\vector-db-comparison.md` | So sánh chi tiết các vector databases: Pinecone, Weaviate, Qdrant, Chroma, pgvector về features, cost và use case fit |
| `vietnam-address.json` | `knowledge\vietnam-address.json` |  |
| `anti-pattern.md` | `knowledge\vue\anti-pattern.md` | Hướng dẫn toàn diện về các anti-patterns phổ biến trong Vue.js development, cách nhận diện và khắc phục chúng |
| `architecture.md` | `knowledge\vue\architecture.md` | Hướng dẫn toàn diện về kiến trúc ứng dụng Vue.js bao gồm component design, state management, routing, và performance pat |
| `best-practice.md` | `knowledge\vue\best-practice.md` | Hướng dẫn toàn diện về các best practices cho Vue.js development bao gồm Composition API, Pinia, component design, và pe |
| `checklist.md` | `knowledge\vue\checklist.md` | Danh sách kiểm tra toàn diện cho pre-deployment, code review, và best practices verification trong Vue.js projects |
| `decision-tree.md` | `knowledge\vue\decision-tree.md` | Hướng dẫn quyết định cho các lựa chọn kiến trúc và pattern trong Vue.js với các câu hỏi và câu trả lời có cấu trúc |
| `faq.md` | `knowledge\vue\faq.md` | Tổng hợp các câu hỏi thường gặp về Vue.js với câu trả lời chuyên sâu từ các chuyên gia |
| `glossary.md` | `knowledge\vue\glossary.md` | Từ điển toàn diện các thuật ngữ chuyên ngành Vue.js với giải thích chi tiết bằng tiếng Việt và tiếng Anh |
| `weknora-adapter.md` | `knowledge\weknora-adapter.md` |  |
| `anti-pattern.md` | `knowledge\weknora\anti-pattern.md` |  |
| `architecture.md` | `knowledge\weknora\architecture.md` |  |
| `best-practice.md` | `knowledge\weknora\best-practice.md` |  |
| `checklist.md` | `knowledge\weknora\checklist.md` |  |
| `decision-tree.md` | `knowledge\weknora\decision-tree.md` |  |
| `faq.md` | `knowledge\weknora\faq.md` |  |
| `glossary.md` | `knowledge\weknora\glossary.md` |  |
| `mcp-integration.md` | `knowledge\weknora\mcp-integration.md` |  |

## Memory (14)

| Name | Path | Description |
|------|------|-------------|
| `business-rules.md` | `memory\business-rules.md` |  |
| `code-index.md` | `memory\code-index.md` |  |
| `context-router.md` | `memory\context-router.md` |  |
| `customer-rules.md` | `memory\customer-rules.md` |  |
| `memory-index.json` | `memory\memory-index.json` |  |
| `project-index.md` | `memory\project-index.md` |  |
| `prompt-index.md` | `memory\prompt-index.md` |  |
| `bugs.schema.sql` | `memory\schema\bugs.schema.sql` |  |
| `decisions.schema.sql` | `memory\schema\decisions.schema.sql` |  |
| `knowledge.schema.sql` | `memory\schema\knowledge.schema.sql` |  |
| `prompt-cache.schema.sql` | `memory\schema\prompt-cache.schema.sql` |  |
| `technology-stack.json` | `memory\technology-stack.json` |  |
| `token-optimization.md` | `memory\token-optimization.md` |  |
| `UTF8` | `memory\UTF8` |  |

## Prompts (31)

| Name | Path | Description |
|------|------|-------------|
| `adr-generator.prompt.md` | `prompts\adr-generator.prompt.md` |  |
| `ai-integration.prompt.md` | `prompts\ai-integration.prompt.md` |  |
| `api-review.prompt.md` | `prompts\api-review.prompt.md` |  |
| `architecture-review.prompt.md` | `prompts\architecture-review.prompt.md` |  |
| `bazi-calculation.prompt.md` | `prompts\bazi-calculation.prompt.md` |  |
| `bug-fix.prompt.md` | `prompts\bug-fix.prompt.md` |  |
| `code-review.prompt.md` | `prompts\code-review.prompt.md` |  |
| `cost-reduction.prompt.md` | `prompts\cost-reduction.prompt.md` |  |
| `cqrs-implementation.prompt.md` | `prompts\cqrs-implementation.prompt.md` | Prompt chuan de implement CQRS - commands, queries, event bus, projection |
| `crm-saas-review.prompt.md` | `prompts\crm-saas-review.prompt.md` |  |
| `database-design.prompt.md` | `prompts\database-design.prompt.md` |  |
| `ddd-design.prompt.md` | `prompts\ddd-design.prompt.md` |  |
| `deployment.prompt.md` | `prompts\deployment.prompt.md` |  |
| `docker-review.prompt.md` | `prompts\docker-review.prompt.md` |  |
| `ecommerce-review.prompt.md` | `prompts\ecommerce-review.prompt.md` |  |
| `erp-review.prompt.md` | `prompts\erp-review.prompt.md` |  |
| `feature-build.prompt.md` | `prompts\feature-build.prompt.md` |  |
| `frontend-optimization.prompt.md` | `prompts\frontend-optimization.prompt.md` |  |
| `monitoring-setup.prompt.md` | `prompts\monitoring-setup.prompt.md` |  |
| `multi-tenant-setup.prompt.md` | `prompts\multi-tenant-setup.prompt.md` |  |
| `nestjs-review.prompt.md` | `prompts\nestjs-review.prompt.md` |  |
| `numerology-calculation.prompt.md` | `prompts\numerology-calculation.prompt.md` |  |
| `pdf-optimization.prompt.md` | `prompts\pdf-optimization.prompt.md` |  |
| `performance-audit.prompt.md` | `prompts\performance-audit.prompt.md` |  |
| `queue-audit.prompt.md` | `prompts\queue-audit.prompt.md` |  |
| `rag-design.prompt.md` | `prompts\rag-design.prompt.md` |  |
| `refactor.prompt.md` | `prompts\refactor.prompt.md` |  |
| `security-audit.prompt.md` | `prompts\security-audit.prompt.md` |  |
| `supabase-review.prompt.md` | `prompts\supabase-review.prompt.md` |  |
| `testing-strategy.prompt.md` | `prompts\testing-strategy.prompt.md` |  |
| `tuvi-calculation.prompt.md` | `prompts\tuvi-calculation.prompt.md` |  |

## References (4)

| Name | Path | Description |
|------|------|-------------|
| `accessibility-checklist.md` | `references\accessibility-checklist.md` |  |
| `performance-checklist.md` | `references\performance-checklist.md` |  |
| `security-checklist.md` | `references\security-checklist.md` |  |
| `testing-patterns.md` | `references\testing-patterns.md` |  |

## Rules (56)

| Name | Path | Description |
|------|------|-------------|
| `architecture.mdc` | `rules\architecture.mdc` | Kiến trúc hệ thống (Clean Architecture, Dependency Injection) |
| `code-quality.mdc` | `rules\code-quality.mdc` | Chất lượng code (clean code, testing, type safety) |
| `core.mdc` | `rules\core.mdc` | Nguyên tắc nền tảng (YAGNI, DRY, KISS, SOLID) |
| `databases.mdc` | `rules\databases.mdc` | Databases - hợp nhất từ Database Overview, PostgreSQL, MySQL, SQL Server, bao gồm Row Level Security |
| `design-linear.mdc` | `rules\design-linear.mdc` | Quy tắc thiết kế Linear Design System (Dark mode cinematic, hairline borders, lavender accent #5e6ad2) cho frontend, Rea |
| `git-workflow.mdc` | `rules\git-workflow.mdc` | Git workflow (commit, branch, PR conventions) |
| `karpathy-guidelines.mdc` | `rules\karpathy-guidelines.mdc` | Behavioral guidelines to reduce common LLM coding mistakes. Use when writing, reviewing, or refactoring code to avoid ov |
| `llm-providers.mdc` | `rules\llm-providers.mdc` | LLM Providers - hợp nhất từ OpenAI, Gemini, Claude trong Cursor Enterprise Framework |
| `meta_ai-knowledge.mdc` | `rules\meta_ai-knowledge.mdc` | AI Knowledge Stack - hợp nhất từ RAG, Vector Search, WeKnora, pgvector và PDF Engine cho document processing |
| `meta_auth.mdc` | `rules\meta_auth.mdc` | Authentication & Authorization - hợp nhất từ authentication.mdc và authorization.mdc |
| `meta_billing.mdc` | `rules\meta_billing.mdc` | Nguyên tắc và best practices cho Billing Implementation trong Cursor Enterprise Framework |
| `meta_chatbot-development.mdc` | `rules\meta_chatbot-development.mdc` | ChatbotX Development Patterns - Omnichannel Chatbot Marketing Platform. Tích hợp feature scaffold, Drizzle ORM, BullMQ w |
| `meta_cloud-infra.mdc` | `rules\meta_cloud-infra.mdc` | Cloud Infrastructure Architecture - hợp nhất từ Cloud Architecture và Infrastructure Architecture |
| `meta_cloud-providers.mdc` | `rules\meta_cloud-providers.mdc` | Cloud Providers - hợp nhất từ AWS, Azure, GCP trong Cursor Enterprise Framework |
| `meta_cloudflare.mdc` | `rules\meta_cloudflare.mdc` | Cloudflare & CDN - hợp nhất từ cloudflare.mdc và cdn.mdc. Nguyên tắc và best practices cho Cloudflare edge platform và C |
| `meta_coding-standards.mdc` | `rules\meta_coding-standards.mdc` | Tiêu chuẩn viết code thống nhất cho Cursor Enterprise Framework |
| `meta_container-orchestration.mdc` | `rules\meta_container-orchestration.mdc` | Container Orchestration - hợp nhất từ Docker và Kubernetes trong Cursor Enterprise Framework |
| `meta_cost-optimization.mdc` | `rules\meta_cost-optimization.mdc` | Cost & Token Optimization - hợp nhất từ cost-optimization.mdc và token-optimization.mdc |
| `meta_crm-saas.mdc` | `rules\meta_crm-saas.mdc` | Nguyên tắc và best practices cho CRM SaaS Implementation trong Cursor Enterprise Framework |
| `meta_deployment.mdc` | `rules\meta_deployment.mdc` | Deployment & CI/CD - hợp nhất từ deployment.mdc và ci-cd.mdc |
| `meta_multi-tenant.mdc` | `rules\meta_multi-tenant.mdc` | Nguyên tắc và best practices cho Multi-Tenant Architecture trong Cursor Enterprise Framework |
| `meta_observability.mdc` | `rules\meta_observability.mdc` | Observability - hợp nhất từ observability, monitoring, logging. Bao gồm metrics, logs, traces, health checks, alerting,  |
| `meta_operations.mdc` | `rules\meta_operations.mdc` | Operations - hợp nhất từ Alerting và Incident Response trong Cursor Enterprise Framework |
| `meta_performance.mdc` | `rules\meta_performance.mdc` | Performance & Rate Limiting - hợp nhất từ performance.mdc và rate-limiting.mdc |
| `meta_redis.mdc` | `rules\meta_redis.mdc` | Redis Cache & Caching Strategy - hợp nhất từ redis.mdc và caching-strategy.mdc |
| `meta_security.mdc` | `rules\meta_security.mdc` | Security - hợp nhất từ security.mdc, web-security.mdc, secrets-management.mdc. Nguyên tắc và best practices cho bảo mật  |
| `meta_serverless.mdc` | `rules\meta_serverless.mdc` | Serverless & IaC - hợp nhất từ serverless.mdc và infrastructure-as-code.mdc |
| `meta_testing.mdc` | `rules\meta_testing.mdc` | Testing Best Practices - bao gồm unit test, integration test, E2E, và TDD |
| `meta_version-control.mdc` | `rules\meta_version-control.mdc` | Version Control - bao gồm Git, GitHub, Git workflow |
| `meta_vibe-code-protocol.mdc` | `rules\meta_vibe-code-protocol.mdc` | Vibe Code Execution Protocol, Pre/Post Execution Validation, Auth & Payment Handling - workflow execution với pre-review |
| `meta_workflow-engines.mdc` | `rules\meta_workflow-engines.mdc` | Workflow Engines - hợp nhất từ n8n, Trigger.dev, Temporal |
| `proto_context-router.mdc` | `rules\proto_context-router.mdc` | Nguyên tắc Context Router - định tuyến context thông minh đến handlers phù hợp. Tích hợp Antigravity-style request infer |
| `proto_memory-first.mdc` | `rules\proto_memory-first.mdc` | Nguyên tắc Memory First - ưu tiên context từ memory trước mọi truy vấn |
| `proto_multi-language-processing.mdc` | `rules\proto_multi-language-processing.mdc` | Multi-Language Processing - Translation Layer cho Vietnamese, Chinese, Japanese, Korean, Arabic. Chuyển đổi request từ a |
| `proto_multi-language-vibe-code.mdc` | `rules\proto_multi-language-vibe-code.mdc` | Multi-Language Request Processing - Redirect to new modular files |
| `ref_api-patterns.mdc` | `rules\ref_api-patterns.mdc` | API Patterns - hợp nhất từ GraphQL, API Gateway, Service Mesh, REST API trong Cursor Enterprise Framework |
| `ref_architecture-patterns.mdc` | `rules\ref_architecture-patterns.mdc` | Architecture Patterns - hợp nhất từ Clean Architecture, Hexagonal Architecture (Ports & Adapters), CQRS Pattern, Event S |
| `ref_backend-frameworks.mdc` | `rules\ref_backend-frameworks.mdc` | Backend Frameworks - hợp nhất từ NestJS, Laravel, ASP.NET Core trong Cursor Enterprise Framework |
| `ref_enterprise-patterns.mdc` | `rules\ref_enterprise-patterns.mdc` | Enterprise Architecture Patterns - hợp nhất từ Monolith, Microservices, Core Architecture, Enterprise Architecture |
| `ref_frontend-frameworks.mdc` | `rules\ref_frontend-frameworks.mdc` | Frontend Frameworks - hợp nhất từ Next.js, Nuxt.js, Vue.js, Frontend Architecture trong Cursor Enterprise Framework |
| `rule_cms-architecture.mdc` | `rules\rule_cms-architecture.mdc` | Clean Architecture patterns for CMS Landing Enterprise v4 - entity design, repository pattern, service layer, and module |
| `rule_cms-rbac.mdc` | `rules\rule_cms-rbac.mdc` | RBAC (Role-Based Access Control) patterns for CMS Landing Enterprise v4 - roles, permissions, and authorization |
| `rule_cms-responsive.mdc` | `rules\rule_cms-responsive.mdc` | Mobile-first responsive design rules for CMS Landing Enterprise v4 - breakpoints, layouts, touch targets, and navigation |
| `rule_cms-stack.mdc` | `rules\rule_cms-stack.mdc` | Tech stack conventions for CMS Landing Enterprise v4 - Vue 3 frontend, ASP.NET Core backend, Dapper ORM, and deployment |
| `rule_fullstack-development.mdc` | `rules\rule_fullstack-development.mdc` | Fullstack Web Development Rule - ASP.NET Core Web API + React + TypeScript + TSX. Enforces end-to-end data flow, REST co |
| `rule_intent-detection.mdc` | `rules\rule_intent-detection.mdc` | Intent Detection, Skill Auto-Discovery, and Clarification Flow - xác định intent, tự động phát hiện skills/rules, và cla |
| `rule_skill-integration.mdc` | `rules\rule_skill-integration.mdc` | Hướng dẫn skill auto-discovery và execution cho Cursor Enterprise Framework. Định tuyến tự động đến skills phù hợp với p |
| `rule_skill-registry.mdc` | `rules\rule_skill-registry.mdc` | Single Source of Truth cho tất cả skill definitions, triggers, confidence thresholds, và gate mappings. Được sử dụng bởi |
| `rule_task-analyzer.mdc` | `rules\rule_task-analyzer.mdc` | Task Analyzer & Synchronized Context System - Phân tích yêu cầu, tự động phát hiện rules/skills, sinh task manifest với  |
| `RULES-OPTIMIZATION-REPORT.md` | `rules\RULES-OPTIMIZATION-REPORT.md` |  |
| `second-brain-recall.mdc` | `rules\second-brain-recall.mdc` | Second Brain Recall, Verification & Anti-Repetition Protocol (Token Optimization) |
| `security.mdc` | `rules\security.mdc` | Bảo mật cơ bản (OWASP Top 10, secrets management) |
| `security_vbsec.mdc` | `rules\security_vbsec.mdc` | vbsec Security Scanner - 21 rule cross-language vulnerability detection for AI-written code. Reasoning-based scan with L |
| `spec-driven-development.mdc` | `rules\spec-driven-development.mdc` | Spec-Driven Development (SDD) & GitHub Spec Kit workflow rules |
| `supabase.mdc` | `rules\supabase.mdc` | Nguyên tắc và best practices cho Supabase trong Cursor Enterprise Framework |
| `ui-visual-design.mdc` | `rules\ui-visual-design.mdc` | Nguyên tắc và best practices cho UI/Visual Design trong Cursor Enterprise Framework - hướng dẫn tạo giao diện đẹp mắt, c |

## Scripts (40)

| Name | Path | Description |
|------|------|-------------|
| `Analysis-00.toc` | `scripts\build\cursor-setup\Analysis-00.toc` |  |
| `base_library.zip` | `scripts\build\cursor-setup\base_library.zip` |  |
| `cursor-setup.pkg` | `scripts\build\cursor-setup\cursor-setup.pkg` |  |
| `EXE-00.toc` | `scripts\build\cursor-setup\EXE-00.toc` |  |
| `pyimod01_archive.pyc` | `scripts\build\cursor-setup\localpycs\pyimod01_archive.pyc` |  |
| `pyimod02_importers.pyc` | `scripts\build\cursor-setup\localpycs\pyimod02_importers.pyc` |  |
| `pyimod03_ctypes.pyc` | `scripts\build\cursor-setup\localpycs\pyimod03_ctypes.pyc` |  |
| `pyimod04_pywin32.pyc` | `scripts\build\cursor-setup\localpycs\pyimod04_pywin32.pyc` |  |
| `struct.pyc` | `scripts\build\cursor-setup\localpycs\struct.pyc` |  |
| `PKG-00.toc` | `scripts\build\cursor-setup\PKG-00.toc` |  |
| `PYZ-00.pyz` | `scripts\build\cursor-setup\PYZ-00.pyz` |  |
| `PYZ-00.toc` | `scripts\build\cursor-setup\PYZ-00.toc` |  |
| `warn-cursor-setup.txt` | `scripts\build\cursor-setup\warn-cursor-setup.txt` |  |
| `xref-cursor-setup.html` | `scripts\build\cursor-setup\xref-cursor-setup.html` |  |
| `command-registry.ps1` | `scripts\command-registry.ps1` |  |
| `create-compatibility-layer.ps1` | `scripts\create-compatibility-layer.ps1` |  |
| `cursor-setup.spec` | `scripts\cursor-setup.spec` |  |
| `build-embeddings.ps1` | `scripts\embedding-builder\build-embeddings.ps1` |  |
| `compile-knowledge.ps1` | `scripts\knowledge-compiler\compile-knowledge.ps1` |  |
| `Master-Rename-Orchestrator.ps1` | `scripts\Master-Rename-Orchestrator.ps1` |  |
| `build-memory.ps1` | `scripts\memory-builder\build-memory.ps1` |  |
| `ocr_tool.py` | `scripts\ocr_tool.py` |  |
| `packager.ps1` | `scripts\packager.ps1` |  |
| `build-index.ps1` | `scripts\project-index-builder\build-index.ps1` |  |
| `rename-skills-rules.ps1` | `scripts\rename-skills-rules.ps1` |  |
| `setup-local-config.json` | `scripts\setup-local-config.json` |  |
| `setup-local.md` | `scripts\setup-local.md` |  |
| `setup-local.ps1` | `scripts\setup-local.ps1` |  |
| `setup_exe_builder.py` | `scripts\setup_exe_builder.py` |  |
| `setup_local_installer.py` | `scripts\setup_local_installer.py` |  |
| `skill-dependencies.json` | `scripts\skill-dependencies.json` |  |
| `skill-installer.py` | `scripts\skill-installer.py` |  |
| `sync-2026.ps1` | `scripts\sync-2026.ps1` |  |
| `sync-repos.ps1` | `scripts\sync-repos.ps1` |  |
| `task-analyzer.md` | `scripts\task-analyzer.md` |  |
| `task-analyzer.ps1` | `scripts\task-analyzer.ps1` |  |
| `update-references.ps1` | `scripts\update-references.ps1` |  |
| `update-skill-registry.py` | `scripts\update-skill-registry.py` |  |
| `setup-mcp.ps1` | `scripts\weknora\setup-mcp.ps1` |  |
| `setup-mcp.sh` | `scripts\weknora\setup-mcp.sh` |  |

## Skills (209)

| Name | Path | Description |
|------|------|-------------|
| `ai_brainstorming` | `skills\ai_brainstorming` | You MUST use this before any creative work - creating features, building components, adding functionality, modifying beh |
| `ai_dispatching-parallel-agents` | `skills\ai_dispatching-parallel-agents` | Use when facing 2+ independent tasks that can be worked on without shared state or sequential dependencies |
| `ai_enterprise-ai-chatbot-integration` | `skills\ai_enterprise-ai-chatbot-integration` | Tích hợp chatbot và dịch vụ AI xử lý thông tin cho các phân hệ doanh nghiệp gồm CRM, HRM, Sales (Saler) và Hỗ trợ giải q |
| `ai_executing-plans` | `skills\ai_executing-plans` | Use when executing an implementation plan in the current session as the implementer yourself — your human partner chose  |
| `ai_image-enhancer` | `skills\ai_image-enhancer` | Improves the quality of images, especially screenshots, by enhancing |
| `ai_image-finder` | `skills\ai_image-finder` | Tìm ảnh stock miễn phí và tạo ảnh/video bằng AI (Google Flow, Unsplash, |
| `ai_image-generator` | `skills\ai_image-generator` | Tạo ảnh và video theo yêu cầu bằng AI (DALL-E, Google Flow, Midjourney, |
| `ai_image-workflow` | `skills\ai_image-workflow` | Workflow kết hợp image-finder + image-generator + web-cloner. Tìm/tạo |
| `ai_mcp-builder` | `skills\ai_mcp-builder` | Guide for creating high-quality MCP (Model Context Protocol) servers |
| `ai_omega-core` | `skills\ai_omega-core` | Build, run and test agents with Omega, the TypeScript agent framework (@future-agi/omega-sdk, @future-agi/omega-core, @f |
| `ai_omega-integration-author` | `skills\ai_omega-integration-author` | Add or document an Omega integration, such as a model provider, a memory backend, or a realtime, robotics or workflow ru |
| `ai_omega-migrate-from-genkit` | `skills\ai_omega-migrate-from-genkit` | Port a Genkit for JavaScript project (genkit(), defineTool, generate with tools, defineFlow, definePrompt, interrupts, c |
| `ai_omega-migrate-from-langchain` | `skills\ai_omega-migrate-from-langchain` | Port a LangChain.js agent (createAgent, tool, middleware, checkpointer, responseFormat) to Omega, one working path at a  |
| `ai_omega-migrate-from-langgraph` | `skills\ai_omega-migrate-from-langgraph` | Port a LangGraph.js graph (StateGraph, nodes and edges, interrupt and Command resume, checkpointers, thread_id) to an Om |
| `ai_omega-migrate-from-mastra` | `skills\ai_omega-migrate-from-mastra` | Port a Mastra project (Agent, createTool, the Mastra instance, memory, workflows with suspend and resume) to Omega, one  |
| `ai_omega-migrate-from-openai-agents` | `skills\ai_omega-migrate-from-openai-agents` | Port an OpenAI Agents SDK for JavaScript project (Agent, run and Runner, tool with needsApproval, handoffs, guardrails,  |
| `ai_omega-migrate-from-vercel-ai-sdk` | `skills\ai_omega-migrate-from-vercel-ai-sdk` | Port server-side AI SDK code (generateText and streamText with tools, stopWhen and stepCountIs, generateObject, ToolLoop |
| `ai_pixelrag` | `skills\ai_pixelrag` | PixelRAG skill cho Visual Retrieval-Augmented Generation - đọc tài liệu |
| `ai_pytorch-patterns` | `skills\ai_pytorch-patterns` | PyTorch deep learning patterns and best practices for building robust, |
| `ai_second-brain` | `skills\ai_second-brain` | >- |
| `ai_spec-driven-development` | `skills\ai_spec-driven-development` | Master Spec-Driven Development (SDD) orchestrator inspired by GitHub Spec Kit. Enforces 7-phase structured workflow: Con |
| `ai_speckit-implement` | `skills\ai_speckit-implement` | Execute implementation tasks sequentially from tasks.md using strict TDD (Red-Green-Refactor) and automated verification |
| `ai_speckit-plan` | `skills\ai_speckit-plan` | Generate technical blueprints and architecture plans (plan.md) mapping functional requirements into models, API contract |
| `ai_speckit-specify` | `skills\ai_speckit-specify` | Author high-fidelity feature specifications (spec.md) focusing on user problems, scope boundaries, and BDD Given/When/Th |
| `ai_speckit-tasks` | `skills\ai_speckit-tasks` | Decompose technical implementation plans into atomic, sequential, verifiable tasks (tasks.md) ordered by dependency and  |
| `ai_subagent-driven-development` | `skills\ai_subagent-driven-development` | Use when executing implementation plans with independent tasks in the current session |
| `ai_tensorflow-model-deployment` | `skills\ai_tensorflow-model-deployment` | Deploy and serve TensorFlow models |
| `ai_video-generation` | `skills\ai_video-generation` | AI Video Generation Skill - Auto-generate short videos (9:16) from URLs |
| `ai_weknora-agent` | `skills\ai_weknora-agent` | WeKnora Agent Skill - ReAct autonomous reasoning agent với multi-step |
| `ai_weknora-kb` | `skills\ai_weknora-kb` | WeKnora Knowledge Base Skill - RAG implementation, document Q&A, FAQ |
| `ai_writing-plans` | `skills\ai_writing-plans` | Use when you have a spec or requirements for a multi-step task, before touching code |
| `code_fastapi-martinholovsky` | `skills\code_fastapi-martinholovsky` | REST API and WebSocket development with FastAPI emphasizing security, |
| `code_full-output` | `skills\code_full-output` | Enforces complete, unabridged code generation. Overrides truncation behavior, |
| `code_fullstack-web-development` | `skills\code_fullstack-web-development` | Build, modify, debug fullstack web apps using ASP.NET Core Web API, React |
| `code_graphql` | `skills\code_graphql` | Expert in GraphQL API development with type-safe patterns and optimization |
| `code_karpathy` | `skills\code_karpathy` | Universal coding discipline overlay for all vibe coding agents (Cursor |
| `code_ponytail` | `skills\code_ponytail` | Ponytail 5 - Lazy Senior Dev Mode. Minimum code, maximum effect. The smallest change that fully solves the task with YAG |
| `code_using-superpowers` | `skills\code_using-superpowers` | Use when starting any conversation - establishes how to find and use skills, requiring skill invocation before ANY respo |
| `code_vibe-coding` | `skills\code_vibe-coding` | Vibe Coding - Unified overlay skill kết hợp Think First (karpathy) + |
| `db_adbc` | `skills\db_adbc` | Connect to and work with databases using Arrow Database Connectivity |
| `db_data-distributed-storage` | `skills\db_data-distributed-storage` | Use this skill when designing distributed storage for HDFS, S3, ADLS, |
| `db_data-quality` | `skills\db_data-quality` | Data quality and database skill covering data validation, integrity, |
| `db_mysql` | `skills\db_mysql` | Plan and review MySQL/InnoDB schema, indexing, query tuning, transactions, |
| `db_mysql-patterns` | `skills\db_mysql-patterns` | MySQL and MariaDB schema, query, indexing, transaction, replication, |
| `db_redis-observability` | `skills\db_redis-observability` | Redis observability guidance — which metrics to monitor (memory, connections, |
| `db_sql-server-table-reconciliation` | `skills\db_sql-server-table-reconciliation` | Use when: comparing SQL Server tables across instances, data migration |
| `db_tensorflow-data-pipelines` | `skills\db_tensorflow-data-pipelines` | Create efficient data pipelines with tf.data |
| `doc_ai-copywriter` | `skills\doc_ai-copywriter` | Write copy that converts and doesn''t sound like a robot. Two jobs in |
| `doc_book-to-skill` | `skills\doc_book-to-skill` | Converts books and documents (PDF, EPUB, DOCX, HTML, Markdown, plain |
| `doc_microsoft-docs` | `skills\doc_microsoft-docs` | This skill should be used to retrieve and cite current official Microsoft |
| `doc_report-writing` | `skills\doc_report-writing` | Bug bounty report writing for H1/Bugcrowd/Intigriti/Immunefi — report templates, human tone guidelines, impact-first wri |
| `doc_simple-english` | `skills\doc_simple-english` | Transforms complex technical content into clear, accessible Simple English |
| `doc_writing-skills` | `skills\doc_writing-skills` | Use when creating new skills, editing existing skills, or verifying skills work before deployment |
| `infra_deploy-vercel` | `skills\infra_deploy-vercel` | Deploy applications and websites to Vercel. Use when the user requests |
| `infra_finishing-a-development-branch` | `skills\infra_finishing-a-development-branch` | Use when implementation is complete, all tests pass, and you need to decide how to integrate the work |
| `infra_prefect` | `skills\infra_prefect` | Prefect is a modern workflow orchestration framework for Python data |
| `infra_using-git-worktrees` | `skills\infra_using-git-worktrees` | Use when starting feature work that needs isolation from current workspace or before executing implementation plans - en |
| `perf_code-graph-analysis` | `skills\perf_code-graph-analysis` | Code Graph Analysis Skill skill |
| `perf_composition-patterns` | `skills\perf_composition-patterns` | React composition patterns that scale. Use when refactoring components |
| `perf_perf-optimization` | `skills\perf_perf-optimization` | Performance optimization skill covering memory optimization, speed enhancement, |
| `perf_react-best-practices` | `skills\perf_react-best-practices` | React and Next.js performance optimization guidelines from Vercel Engineering. |
| `sec_apk-redteam-pipeline` | `skills\sec_apk-redteam-pipeline` | End-to-end Android APK red-team pipeline — automated APK acquisition (Play Store + apkpure + apkmirror fallback), jadx d |
| `sec_aws-cognito-admin` | `skills\sec_aws-cognito-admin` | Cognito user pool administration — look up users, confirm accounts, reset |
| `sec_bb-local-toolkit` | `skills\sec_bb-local-toolkit` | Use the full bug bounty workflow when you also need the local path of a tool, wordlist, or clone (SecLists, jhaddix, ffu |
| `sec_bb-methodology` | `skills\sec_bb-methodology` | Use at the START of any bug bounty hunting session, when switching targets, or when feeling lost about what to do next.  |
| `sec_bct-compliance` | `skills\sec_bct-compliance` | >- |
| `sec_bug-bounty` | `skills\sec_bug-bounty` | Guide a bug bounty task from recon and HackerOne scope through research, vulnerability testing, finding validation, and  |
| `sec_bugcrowd-reporting` | `skills\sec_bugcrowd-reporting` | Bugcrowd-specific reporting tactics complementing report-writing: VRT category search-and-fallback strategy when no exac |
| `sec_cloud-iam-deep` | `skills\sec_cloud-iam-deep` | Cloud IAM red-team attack chain across AWS, Azure, GCP — focused on EXTERNAL exploitation paths and post-credential-disc |
| `sec_enterprise-vpn-attack` | `skills\sec_enterprise-vpn-attack` | External SSL VPN / remote-access appliance attack matrix — Cisco ASA/AnyConnect, Fortinet FortiGate/FortiOS, Citrix NetS |
| `sec_evidence-hygiene` | `skills\sec_evidence-hygiene` | Evidence-capture and PoC-redaction discipline for bug-bounty submissions: cookie redaction protocol (which fields to mas |
| `sec_exploit-completion` | `skills\sec_exploit-completion` | Drive a single exploit attempt all the way to proof instead of giving up one step early — for the failure where you foun |
| `sec_hackingtool` | `skills\sec_hackingtool` | Pentesting and OSINT bridge to AKCodez/hackingtool-plugin (183 tools |
| `sec_hunt-api-misconfig` | `skills\sec_hunt-api-misconfig` | Hunt API security misconfiguration — mass assignment, prototype pollution, HTTP verb tampering. Mass assignment: send {i |
| `sec_hunt-aspnet` | `skills\sec_hunt-aspnet` | Hunt ASP.NET-specific surface — ViewState deserialization (signed-only vs encrypted), machineKey recovery, dual-parser M |
| `sec_hunt-ato` | `skills\sec_hunt-ato` | Hunt account takeover taxonomy — 9 distinct paths to ATO, plus chains. Paths: (1) password reset flaws (host-header inje |
| `sec_hunt-auth-bypass` | `skills\sec_hunt-auth-bypass` | Hunting skill for auth bypass vulnerabilities. Built from 12 public bug bounty reports across SAML XSW / parser-differen |
| `sec_hunt-brute-force` | `skills\sec_hunt-brute-force` | Hunt Missing/Weak Rate Limiting — login brute force, OTP/2FA brute force (10^6 keyspace), password-reset-token brute, cr |
| `sec_hunt-business-logic` | `skills\sec_hunt-business-logic` | Hunting skill for business logic vulnerabilities. Built from 12 public bug bounty reports. Covers coupon-race-stacking ( |
| `sec_hunt-cache-poison` | `skills\sec_hunt-cache-poison` | Hunting skill for cache poison vulnerabilities. Built from 10 public bug bounty reports including X-Forwarded-Host poiso |
| `sec_hunt-captcha-bypass` | `skills\sec_hunt-captcha-bypass` | Hunt CAPTCHA Bypass — 6 distinct patterns: (1) CAPTCHA field simply omitted from the request (server-side validation abs |
| `sec_hunt-cicd` | `skills\sec_hunt-cicd` | Hunt CI/CD pipeline vulnerabilities — GitHub Actions workflow injection (pull_request_target Pwnrequest + ${{ }}-into-sh |
| `sec_hunt-clickjacking` | `skills\sec_hunt-clickjacking` | Hunt Clickjacking — missing X-Frame-Options / CSP frame-ancestors lets an attacker embed the target page in an invisible |
| `sec_hunt-cloud-misconfig` | `skills\sec_hunt-cloud-misconfig` | Hunt cloud / infrastructure misconfigurations. AWS: public S3 buckets (s3:GetObject anonymous), permissive bucket polici |
| `sec_hunt-cors` | `skills\sec_hunt-cors` | Hunt CORS Misconfiguration — origin-reflection with credentials, null-origin trust, subdomain-regex bypass (unanchored v |
| `sec_hunt-csrf` | `skills\sec_hunt-csrf` | Hunting skill for csrf vulnerabilities. Built from 15 public bug bounty reports including modern variants — SameSite=Lax |
| `sec_hunt-deserialization` | `skills\sec_hunt-deserialization` | Hunt Insecure Deserialization — Java gadget chains (ysoserial), PHP object injection (phpggc), Python pickle RCE, .NET B |
| `sec_hunt-dispatch` | `skills\sec_hunt-dispatch` | Skill-set loader for /hunt orchestrator. Fingerprints the target, picks the right platform attack skills, and loads the  |
| `sec_hunt-dom` | `skills\sec_hunt-dom` | Hunt client-side DOM vulnerabilities — DOM Clobbering (overwrite JS globals via HTML injection), PostMessage hijacking ( |
| `sec_hunt-exceptional-conditions` | `skills\sec_hunt-exceptional-conditions` | Hunt mishandling of exceptional conditions — feed an endpoint malformed/unexpected input (wrong type, broken JSON, overs |
| `sec_hunt-file-upload` | `skills\sec_hunt-file-upload` | Hunt file upload bugs — RCE via webshell, XSS via SVG/HTML, SSRF via XXE in DOCX, path traversal via filename. Bypass ta |
| `sec_hunt-fintech-graphql` | `skills\sec_hunt-fintech-graphql` | Hunt fintech-specific GraphQL vulnerabilities: money-movement mutations (transfers, redemptions, withdrawals, card top-u |
| `sec_hunt-forgot-password` | `skills\sec_hunt-forgot-password` | Hunt Forgot Password / Account Recovery Authentication Flaws — 5 distinct patterns: (1) username enumeration via differe |
| `sec_hunt-graphql` | `skills\sec_hunt-graphql` | Hunting skill for graphql vulnerabilities. Built from 12 public bug bounty reports across IDOR via node() / GID, mutatio |
| `sec_hunt-grpc` | `skills\sec_hunt-grpc` | Hunt gRPC vulnerabilities — server reflection enabled (enumerate all services/methods), missing authentication / metadat |
| `sec_hunt-host-header` | `skills\sec_hunt-host-header` | Hunt Host Header Injection — password reset poisoning → ATO, web cache poisoning via unkeyed Host/X-Forwarded-Host, rout |
| `sec_hunt-html-injection` | `skills\sec_hunt-html-injection` | Hunt HTML Injection — user-supplied input is rendered as raw HTML in the response without sanitisation, allowing an atta |
| `sec_hunt-http-smuggling` | `skills\sec_hunt-http-smuggling` | Hunt HTTP request smuggling (CL.TE, TE.CL, H2.CL, H2.TE). Cause: front-end proxy and back-end server disagree on where o |
| `sec_hunt-idor` | `skills\sec_hunt-idor` | Hunting skill for idor vulnerabilities. Built from 26 public bug bounty reports. Use when hunting idor on any target. |
| `sec_hunt-jwt-crypto` | `skills\sec_hunt-jwt-crypto` | Hunt JWT cryptographic failures — alg:none signature-stripping and RS256→HS256 key-confusion that let an attacker forge  |
| `sec_hunt-k8s` | `skills\sec_hunt-k8s` | Hunt Kubernetes & Docker — API anonymous access, kubelet 10250 exec (SPDY/WebSocket, NOT plain POST) and the simpler /ru |
| `sec_hunt-laravel` | `skills\sec_hunt-laravel` | Hunt Laravel specific vulnerabilities — Debug mode leakage (APP_DEBUG=true exposes full stack trace + env vars), Laravel |
| `sec_hunt-ldap` | `skills\sec_hunt-ldap` | Hunt LDAP Injection and XPath Injection — authentication bypass, blind char-by-char attribute exfiltration, AD user/grou |
| `sec_hunt-lfi` | `skills\sec_hunt-lfi` | Hunt Local File Inclusion (LFI), Remote File Inclusion (RFI), and Path Traversal — /etc/passwd read, log poisoning → RCE |
| `sec_hunt-llm-ai` | `skills\sec_hunt-llm-ai` | Hunt LLM/AI feature bugs — prompt injection, indirect injection, exfiltration via tool-use/markdown, ASCII smuggling, ag |
| `sec_hunt-mfa-bypass` | `skills\sec_hunt-mfa-bypass` | Hunt MFA / 2FA bypass — 7 distinct patterns. (1) MFA not enforced on sensitive endpoints (password change, email change  |
| `sec_hunt-misc` | `skills\sec_hunt-misc` | Hunting skill for misc vulnerabilities. Built from 225 public bug bounty reports. Use when hunting misc on any target. |
| `sec_hunt-nextjs` | `skills\sec_hunt-nextjs` | Hunt Next.js specific vulnerabilities — Server Actions arbitrary function execution, Middleware auth bypass via static a |
| `sec_hunt-nodejs` | `skills\sec_hunt-nodejs` | Hunt Node.js specific vulnerabilities — Prototype Pollution → RCE chains (lodash/merge/assign), Express trust proxy misc |
| `sec_hunt-nosqli` | `skills\sec_hunt-nosqli` | Hunt NoSQL Injection — MongoDB operator injection ($where, $regex, $gt, $ne), CouchDB, Redis command injection, auth byp |
| `sec_hunt-ntlm-info` | `skills\sec_hunt-ntlm-info` | Hunt NTLM/Negotiate information disclosure on internet-reachable IIS/SharePoint/Exchange. Anonymous NTLM Type-2 challeng |
| `sec_hunt-oauth` | `skills\sec_hunt-oauth` | Hunting skill for oauth vulnerabilities. Built from 19 public bug bounty reports. Use when hunting oauth on any target. |
| `sec_hunt-open-redirect` | `skills\sec_hunt-open-redirect` | Hunt Open Redirect — all types including low-impact, chained to OAuth token theft → ATO, phishing chains. URL parameter  |
| `sec_hunt-race-condition` | `skills\sec_hunt-race-condition` | Hunting skill for race condition vulnerabilities. Built from 12 public bug bounty reports including modern HTTP/2 single |
| `sec_hunt-rag-vector` | `skills\sec_hunt-rag-vector` | Hunt vector-store / embedding-layer weaknesses in RAG pipelines (OWASP LLM08 Vector and Embedding Weaknesses) — persiste |
| `sec_hunt-rce` | `skills\sec_hunt-rce` | Hunting skill for rce vulnerabilities. Built from 67 public bug bounty reports. Use when hunting rce on any target. |
| `sec_hunt-saml` | `skills\sec_hunt-saml` | Hunt SAML / SSO attacks. Patterns: XML Signature Wrapping (XSW) — modify Assertion while keeping Signature valid by relo |
| `sec_hunt-session` | `skills\sec_hunt-session` | Hunt Session Management vulnerabilities — session fixation (no regeneration on login), insufficient invalidation on logo |
| `sec_hunt-shadow-api` | `skills\sec_hunt-shadow-api` | Hunt shadow / zombie / undocumented API surface (OWASP API9 Improper Inventory Management) — enumerate the full API vers |
| `sec_hunt-sharepoint` | `skills\sec_hunt-sharepoint` | Hunt Microsoft SharePoint Server (2013/2016/2019/Subscription Edition) on-prem farms — anonymous endpoint enumeration, v |
| `sec_hunt-source-leak` | `skills\sec_hunt-source-leak` | Hunt source code and build artifact leakage — JavaScript source maps (.js.map) reconstructing TypeScript/ES6 source, Swa |
| `sec_hunt-spa-api` | `skills\sec_hunt-spa-api` | Discover a single-page-app's hidden backend API from its public JS bundle, then test that API for broken access control  |
| `sec_hunt-springboot` | `skills\sec_hunt-springboot` | Hunt Spring Boot specific vulnerabilities — Actuator endpoints (heapdump, env, loggers, mappings, shutdown), Spring Expr |
| `sec_hunt-sqli` | `skills\sec_hunt-sqli` | Hunting skill for sqli vulnerabilities. Built from 12 public bug bounty reports including modern NoSQL injection (Rocket |
| `sec_hunt-ssrf` | `skills\sec_hunt-ssrf` | Hunting skill for ssrf vulnerabilities. Built from 15 public bug bounty reports including AWS metadata SSRF (HackerOne $ |
| `sec_hunt-ssti` | `skills\sec_hunt-ssti` | Hunt server-side template injection (SSTI) across Jinja2 (Flask/Django), Twig (Symfony), Freemarker (Java), ERB (Rails), |
| `sec_hunt-subdomain` | `skills\sec_hunt-subdomain` | Hunting skill for subdomain takeover vulnerabilities. Includes modern provider fingerprints — Microsoft Azure DevOps `cl |
| `sec_hunt-tls-network` | `skills\sec_hunt-tls-network` | Hunt TLS/SSL and DNS misconfigurations — missing HSTS (downgrade attack), weak cipher suites, expired/invalid certificat |
| `sec_hunt-websocket` | `skills\sec_hunt-websocket` | Hunt WebSocket vulnerabilities — Cross-Site WebSocket Hijacking (CSWSH), missing/weak Origin validation on the WS handsh |
| `sec_hunt-xss` | `skills\sec_hunt-xss` | Hunting skill for xss vulnerabilities. Built from 174 public bug bounty reports. Use when hunting xss on any target. For |
| `sec_hunt-xxe` | `skills\sec_hunt-xxe` | Hunting skill for xxe vulnerabilities. Built from 10 public bug bounty reports including SVG-upload XXE, Office-doc (PPT |
| `sec_ios-redteam-pipeline` | `skills\sec_ios-redteam-pipeline` | End-to-end iOS red-team pipeline — IPA acquisition (App Store extraction, TestFlight, enterprise/ad-hoc sideload), class |
| `sec_m365-entra-attack` | `skills\sec_m365-entra-attack` | Microsoft 365 / Entra ID red-team attack chain — current 2026 reality. AADSTS code reference, user enumeration vectors ( |
| `sec_meme-coin-audit` | `skills\sec_meme-coin-audit` | Meme coin and token security audit — rug pull detection (honeypot, hidden mint, fee manipulation, LP lock bypass), Solan |
| `sec_mid-engagement-ir-detection` | `skills\sec_mid-engagement-ir-detection` | Methodology for detecting client SOC patches, attacker activity, and security-state changes that occur DURING a red-team |
| `sec_offensive-osint` | `skills\sec_offensive-osint` | Operational arsenal for authorized external red-team and bug-bounty recon. Concrete probes, wordlists, regexes, dorks, c |
| `sec_okta-attack` | `skills\sec_okta-attack` | Okta-as-IdP red-team attack chain — tenant discovery, user enumeration (multiple vectors), authentication flow analysis  |
| `sec_osint-methodology` | `skills\sec_osint-methodology` | Plan and run OSINT for authorized red-team reconnaissance and external attack-surface assessments. Use for seed discover |
| `sec_pay2s` | `skills\sec_pay2s` | Pay2S (Vietnam Bank Webhook & Recipient Name Lookup): Tích hợp Webhook biến động số dư tài khoản ngân hàng, xác thực Bea |
| `sec_payos` | `skills\sec_payos` | PayOS (Vietnam Open Banking & VietQR Payment Gateway): API v2 integration, payment link creation, checkout flow, webhook |
| `sec_project-audit-optimizer` | `skills\sec_project-audit-optimizer` | Rà soát codebase theo phạm vi người dùng yêu cầu rồi tối ưu UI/UX, responsive/chống che khuất, hiệu năng, ổn định và thị |
| `sec_rea-analysis-optimization` | `skills\sec_rea-analysis-optimization` | Optimize REA providers and shared analysis workflows for agent context, latency, CPU, and memory while preserving correc |
| `sec_rea-changelog-update` | `skills\sec_rea-changelog-update` | Prepare or rewrite REA release changelogs and GitHub release notes from pinned Git history, with verified contributor th |
| `sec_rea-ci-tests-audit` | `skills\sec_rea-ci-tests-audit` | Audit REA CI and test suites for correctness, fixture drift, false passes, and measured performance; use for suite or wo |
| `sec_rea-tool-design` | `skills\sec_rea-tool-design` | Audit, investigate, design, or change REA investigation tools, CLI/MCP contracts, provider capabilities, and Evidence se |
| `sec_recon-scope-triage` | `skills\sec_recon-scope-triage` | Triage ASM/recon output for ownership before testing — separate the target's real assets from namespace-collision noise. |
| `sec_redteam-mindset` | `skills\sec_redteam-mindset` | Red-team operator discipline — the mindset corrections that separate offensive testing from defensive WAPT. Built from a |
| `sec_redteam-report-template` | `skills\sec_redteam-report-template` | Client-facing red-team deliverable format — codifies the Subject / Observations / Description / Impact / Recommendation  |
| `sec_reverse-api-engineer` | `skills\sec_reverse-api-engineer` | Reverse engineer a website's private HTTP API into a typed, runnable client (Python, TypeScript, Go and 7 more) with the |
| `sec_reverse-engineer-anything` | `skills\sec_reverse-engineer-anything` | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA, and build agent |
| `sec_security-arsenal` | `skills\sec_security-arsenal` | Security payloads, bypass tables, wordlists, gf pattern names, always-rejected bug list, and conditionally-valid-with-ch |
| `sec_security-review` | `skills\sec_security-review` | Comprehensive security review skill for code analysis, vulnerability |
| `sec_sepay` | `skills\sec_sepay` | SePay (Vietnam payments): integration, CLI and the rules for questions on the user's own SePay data. Load it before call |
| `sec_supply-chain-attack-recon` | `skills\sec_supply-chain-attack-recon` | External recon for software supply-chain attack surface — package-namespace squatting candidates, dependency-confusion v |
| `sec_triage-validation` | `skills\sec_triage-validation` | Finding validation before writing any report — 7-Question Gate (all 7 questions), 4 pre-submission gates, always-rejecte |
| `sec_vbs-scan-security` | `skills\sec_vbs-scan-security` | Use when scanning code for security vulnerabilities. Use when user says |
| `sec_vietnam-payment-review` | `skills\sec_vietnam-payment-review` | Review skill cho Vietnamese online payment integrations (MoMo, SePay, |
| `sec_vmware-vcenter-attack` | `skills\sec_vmware-vcenter-attack` | VMware vSphere / vCenter Server external attack matrix — version fingerprinting, the high-impact CVE chain (CVE-2021-219 |
| `sec_web2-recon` | `skills\sec_web2-recon` | Web2 recon pipeline — subdomain enumeration (subfinder, Chaos API, assetfinder), live host discovery (dnsx, httpx), URL  |
| `sec_web3-audit` | `skills\sec_web3-audit` | Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-by-one, ora |
| `social_pinterest-scraper` | `skills\social_pinterest-scraper` | Tìm kiếm, duyệt và trích xuất ảnh & video chất lượng cao từ Pinterest (https://www.pinterest.com/) qua MCP server và Pyt |
| `special_bazi` | `skills\special_bazi` | 四柱八字命理分析。通过交互式步骤收集出生信息（姓名、曾用名、阳历/农历生日、时辰、性别、出生地）， 排出四柱八字，参照经典命理典籍（穷通宝典、三命通会、滴天髓、渊海子平、子平真诠等）进行专业分析。 |
| `special_vietnam-address` | `skills\special_vietnam-address` | Skill chuyên về xử lý địa chỉ Việt Nam - autocomplete, validation, phân |
| `test_aoti-debug` | `skills\test_aoti-debug` | Debug AOTInductor (AOTI) errors and crashes. Use when encountering AOTI |
| `test_diagnosing-superpowers` | `skills\test_diagnosing-superpowers` | Use when a superpowers session went wrong and your human partner wants to know why — repeated work, ignored plans, stumb |
| `test_receiving-code-review` | `skills\test_receiving-code-review` | Use when receiving code review feedback, before implementing suggestions, especially if feedback seems unclear or techni |
| `test_requesting-code-review` | `skills\test_requesting-code-review` | Use when completing tasks, implementing major features, or before merging to verify work meets requirements |
| `test_systematic-debugging` | `skills\test_systematic-debugging` | Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes |
| `test_test-analysis` | `skills\test_test-analysis` | Comprehensive test analysis skill covering functional, UI, integration, |
| `test_test-driven-development` | `skills\test_test-driven-development` | Use when implementing any feature or bugfix, before writing implementation code |
| `test_verification-before-completion` | `skills\test_verification-before-completion` | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running verifi |
| `ui_artifacts-builder` | `skills\ui_artifacts-builder` | Suite of tools for creating elaborate, multi-component HTML artifacts |
| `ui_banner-design` | `skills\ui_banner-design` | Design banners for social media, ads, website heroes, creative assets, and print. Multiple art direction options with op |
| `ui_brand` | `skills\ui_brand` | Brand voice, visual identity, messaging frameworks, asset management, brand consistency. Activate for branded content, t |
| `ui_canvas-design` | `skills\ui_canvas-design` | Create beautiful visual art in .png and .pdf documents using design philosophy. |
| `ui_dashboard-ui` | `skills\ui_dashboard-ui` | Dashboard & Form UI optimization skill. Professional component design |
| `ui_design` | `skills\ui_design` | Comprehensive design skill: brand identity, design tokens, UI styling, logo generation (55 styles, Gemini, Atlas Cloud,  |
| `ui_evondev-ui-ux` | `skills\ui_evondev-ui-ux` | Gu UI/UX cho hệ thống app — dashboard, danh sách, bảng, form, cài đặt, |
| `ui_frontend-redesign` | `skills\ui_frontend-redesign` | Upgrades existing websites and apps to premium quality. Audits current |
| `ui_frontend-review` | `skills\ui_frontend-review` | Comprehensive frontend code review skill with mandatory pre-review scope |
| `ui_frontend-taste` | `skills\ui_frontend-taste` | Anti-slop frontend skill for landing pages, portfolios, and redesigns. |
| `ui_hallmark` | `skills\ui_hallmark` | Design skill for websites and new pages that look designed, not generated. Use when the user asks to build or design som |
| `ui_landing-page-pro` | `skills\ui_landing-page-pro` | Professional Landing Page Skill cho SaaS, Products, E-commerce. Sections: |
| `ui_open-design` | `skills\ui_open-design` | Integrate Open Design MCP for UI generation, design systems, prototypes, decks, and image workflows. |
| `ui_slides` | `skills\ui_slides` | Create strategic HTML presentations with Chart.js, design tokens, responsive layouts, copywriting formulas, and contextu |
| `ui_theme-factory` | `skills\ui_theme-factory` | Toolkit for styling artifacts with a theme. These artifacts can be slides, |
| `ui_ui-styling` | `skills\ui_ui-styling` | Create beautiful, accessible user interfaces with shadcn/ui components (built on Radix UI + Tailwind), Tailwind CSS util |
| `ui_ui-ux-pro-max` | `skills\ui_ui-ux-pro-max` | UI/UX design intelligence for web, mobile, and desktop. This skill should be used when designing, building, reviewing, o |
| `ui_uupm-design-system` | `skills\ui_uupm-design-system` | Token architecture, component specifications, and slide generation. Three-layer tokens (primitive→semantic→component), C |
| `ui_visual-explainer` | `skills\ui_visual-explainer` | Generate self-contained HTML visual explanations for systems, code changes, |
| `ui_web-design-guidelines` | `skills\ui_web-design-guidelines` | Review UI code for Web Interface Guidelines compliance. Use when asked |
| `util_create-pull-request` | `skills\util_create-pull-request` | Create a GitHub pull request following project conventions. Use when |
| `util_csv-wrangling` | `skills\util_csv-wrangling` | Standard workflow order, tool selection matrix, and composition patterns |
| `util_document-ocr` | `skills\util_document-ocr` | Document OCR Skill - Text Extraction from Images skill |
| `util_jq-json-processing` | `skills\util_jq-json-processing` | jq JSON processing: query, filter, transform JSON. Use when parsing |
| `util_microsoft-code-reference` | `skills\util_microsoft-code-reference` | Find working code samples, verify API signatures, and fix Microsoft SDK |
| `util_senior-data-engineer` | `skills\util_senior-data-engineer` | Data engineering skill for building scalable data pipelines, ETL/ELT |
| `util_skill-installer` | `skills\util_skill-installer` | Skill Dependency Auto-Installer skill |
| `util_skill-share` | `skills\util_skill-share` | A skill that creates new agent skills and automatically shares them on |
| `util_stability` | `skills\util_stability` | Stability and reliability skill covering error handling, resilience patterns, |
| `util_utility-helpers` | `skills\util_utility-helpers` | Utility helpers skill covering common utilities, synchronization tools, |
| `util_webapp-testing` | `skills\util_webapp-testing` | Toolkit for interacting with and testing local web applications using |
| `util_youtube-downloader` | `skills\util_youtube-downloader` | Download YouTube videos with customizable quality and format options. |
| `web_browser-use` | `skills\web_browser-use` | Autonomous web browsing and agentic web automation using browser-use and Playwright. Enables AI agents to interact with  |
| `web_cloner` | `skills\web_cloner` | 网页复刻提示词生成器。输入一张/多张网页截图或一个网页 URL，反推出一份「确定性复刻 prompt」——用于授权页面、用户自有页面、内部研究或本地视觉回归。触发词：复刻、clone、1:1还原、仿做网页、生成复刻prompt。 |
| `web_full-site-clone` | `skills\web_full-site-clone` | Clone toàn bộ website bao gồm tất cả pages, routes, URLs. Kết hợp site-crawler, |
| `web_route-discovery` | `skills\web_route-discovery` | Phát hiện routes cho SPA (React, Vue, Next.js) và SSR applications. |
| `web_site-crawler` | `skills\web_site-crawler` | Site crawler cho phát hiện toàn bộ URLs, routes, links trong website. |
| `web_web-ai-reasoning-integration` | `skills\web_web-ai-reasoning-integration` | Tích hợp trợ lý AI suy luận bám mục tiêu có tra cứu Internet trực tiếp (Wikipedia VI/EN, Hacker News) và đọc tệp đính kè |

## Templates (6)

| Name | Path | Description |
|------|------|-------------|
| `adr-template.md` | `templates\adr-template.md` |  |
| `bug-template.md` | `templates\bug-template.md` |  |
| `feature-spec-template.md` | `templates\feature-spec-template.md` |  |
| `GETTING-STARTED.md` | `templates\GETTING-STARTED.md` |  |
| `naming-convention.md` | `templates\naming-convention.md` |  |
| `session-summary-template.md` | `templates\session-summary-template.md` |  |

## Workflows (11)

| Name | Path | Description |
|------|------|-------------|
| `build-feature.md` | `workflows\build-feature.md` |  |
| `build-rag.md` | `workflows\build-rag.md` |  |
| `create-report.md` | `workflows\create-report.md` |  |
| `create-tenant.md` | `workflows\create-tenant.md` |  |
| `deployment.md` | `workflows\deployment.md` |  |
| `fix-bug.md` | `workflows\fix-bug.md` |  |
| `generate-pdf.md` | `workflows\generate-pdf.md` |  |
| `optimize-performance.md` | `workflows\optimize-performance.md` |  |
| `review-code.md` | `workflows\review-code.md` |  |
| `review-security.md` | `workflows\review-security.md` |  |
| `web-content-extraction.md` | `workflows\web-content-extraction.md` |  |