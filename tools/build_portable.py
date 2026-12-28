#!/usr/bin/env python
"""
Build Vibe Framework Portable Edition.

Produces a self-contained, zero-dependency portable distribution of `vibe_framework`
that can be copied anywhere and attached to unlimited external projects without `pip install`:

Outputs (default under `output/`):
- `output/vibe-framework-portable/`          (ready-to-run portable directory)
- `output/vibe-framework-portable/vibe-framework.pyz`  (single-file Python zipapp)
- `output/vibe-framework-portable.zip`       (compressed archive ready to distribute)

Usage:
    python tools/build_portable.py
    python tools/build_portable.py --output D:/Tools/vibe-framework-portable --no-zip
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import zipapp
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

EXCLUDED_DIR_NAMES = {
    "__pycache__",
    ".cache",
    ".pytest_cache",
    "build",
    "dist",
    "tests",
    "vibe_framework.egg-info",
    ".second_brain",
}
EXCLUDED_EXTENSIONS = {".pyc", ".pyo"}
EXCLUDED_ROOT_FILES = {"build.bat", "build_uv.bat", "dashboard.bat"}

MCP_SCRIPTS = (
    "second_brain_server.py",
    "framework_server.py",
    "file_server.py",
    "mcp_runtime.py",
)

PORTABLE_PY_CONTENT = '''#!/usr/bin/env python
"""Standalone entrypoint for Vibe Framework Portable Edition."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_PORTABLE_ROOT = Path(__file__).resolve().parent
os.environ.setdefault("VIBE_PORTABLE_HOME", str(_PORTABLE_ROOT))
if str(_PORTABLE_ROOT) not in sys.path:
    sys.path.insert(0, str(_PORTABLE_ROOT))

from vibe_framework.portable import main

if __name__ == "__main__":
    raise SystemExit(main())
'''

PYZ_MAIN_CONTENT = '''from __future__ import annotations
import sys
from vibe_framework.portable import main

if __name__ == "__main__":
    raise SystemExit(main())
'''

VIBE_BAT_CONTENT = """@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
python "%VIBE_PORTABLE_HOME%\\portable.py" %*
exit /b %ERRORLEVEL%
"""

VIBE_PS1_CONTENT = """param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ForwardArgs
)
$PortableRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:VIBE_PORTABLE_HOME = $PortableRoot
& python (Join-Path $PortableRoot "portable.py") @ForwardArgs
exit $LASTEXITCODE
"""

VIBE_SH_CONTENT = """#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export VIBE_PORTABLE_HOME="$SCRIPT_DIR"
exec python3 "$SCRIPT_DIR/portable.py" "$@"
"""

MCP_BAT_CONTENT = """@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
set "PYTHONPATH=%VIBE_PORTABLE_HOME%"
python "%VIBE_PORTABLE_HOME%\\mcp\\second_brain_server.py" %*
exit /b %ERRORLEVEL%
"""

DASHBOARD_BAT_CONTENT = """@echo off
setlocal
set "VIBE_PORTABLE_HOME=%~dp0"
set "VIBE_PORTABLE_HOME=%VIBE_PORTABLE_HOME:~0,-1%"
set "TARGET_PROJECT=%~1"
if "%TARGET_PROJECT%"=="" set "TARGET_PROJECT=%CD%"
echo Starting Vibe Portable Dashboard for: %TARGET_PROJECT%
echo Open: http://127.0.0.1:8765
python "%VIBE_PORTABLE_HOME%\\portable.py" --project "%TARGET_PROJECT%" serve --host 127.0.0.1 --port 8765
exit /b %ERRORLEVEL%
"""

PORTABLE_README_CONTENT = """# Vibe Framework — Portable Edition (Zero-Install, Multi-Project)

Phiên bản độc lập (**Portable**) của `vibe_framework` + **Second Brain v2.3** (4-stage Grounded RAG, Token Optimizer, Contradiction Guard, Auto-Recall Hooks, MCP Servers, Dashboard).
**Không cần `pip install`** — chỉ cần Python 3.10+ (pure stdlib) và có thể copy thư mục này sang bất kỳ máy tính hoặc dự án nào.

## Cấu trúc bản Portable
- `portable.py` / `vibe.bat` / `vibe.ps1` / `vibe.sh`: Launcher CLI đa nền tảng (hỗ trợ cờ `--project <thư_mục_dự_án>`).
- `vibe-framework.pyz`: Bản chạy **1 file duy nhất** (`python vibe-framework.pyz ...`).
- `vibe_framework/`: Thư viện lõi đầy đủ (Second Brain v2.3, TokenOptimizer, SessionMemory, ContextBuilder, CodeGraph, Dashboard, SpecKit, VibeSync).
- `mcp/`: 3 MCP stdio server độc lập (`second_brain_server.py` 12 tools, `framework_server.py`, `file_server.py`).
- `hooks/second-brain-recall.js`: Node hook wrapper tự động gợi ý ngữ cảnh (Auto-Recall / Pre-Compact).
- `templates/`: Mẫu `ai_second-brain/SKILL.md` và rule `second-brain-recall.mdc` để gắn vào dự án ngoài.

## Sử dụng nhanh cho BẤT KỲ dự án nào

### 1. Kiểm tra môi trường
```bash
# Windows
vibe.bat doctor
# PowerShell / macOS / Linux / 1-file .pyz
python portable.py doctor
python vibe-framework.pyz doctor
```

### 2. Gắn bản Portable vào một dự án bất kỳ (1 lệnh duy nhất)
```bash
# Gắn vào dự án cho Cursor (hoặc --target all cho Cursor, Claude, Codex, Antigravity, Windsurf, Cline, Roo)
vibe.bat init-project "D:\\Projects\\MyApp" --target cursor --target claude --with-hooks
```
Lệnh này sẽ:
- Tự tạo kho tri thức cô lập `<MyApp>/.second_brain/data/vault/` (mỗi dự án 1 bộ não riêng, không lẫn dữ liệu).
- Gộp cấu hình MCP (`second-brain`, `vibe-framework`, `file-ops`) không phá hỏng các MCP sẵn có của dự án.
- Chép skill `ai_second-brain` và rule `second-brain-recall.mdc` vào dự án.

### 3. Dùng trực tiếp Second Brain cho từng dự án
```bash
# Lưu quyết định / nguyên nhân lỗi (tự khử trùng lặp & tự supersede bản cũ mâu thuẫn)
vibe.bat --project "D:\\Projects\\MyApp" brain remember --title "Auth ADR" --content "JWT RS256 TTL 15 phút." --tags auth,adr --auto-supersede

# Đề xuất brief tiết kiệm token (Progressive Disclosure 2 tầng, tránh lặp lại theo session)
vibe.bat --project "D:\\Projects\\MyApp" brain suggest "JWT TTL bao lâu?" --session-id s1 --max-tokens 600

# Xác thực khẳng định (chặn sai số & đảo nghĩa + kiểm tra file nguồn bị đổi)
vibe.bat --project "D:\\Projects\\MyApp" brain verify "JWT TTL 60 phút"

# Xem thống kê tiết kiệm token & mở Dashboard
vibe.bat --project "D:\\Projects\\MyApp" stats
dashboard.bat "D:\\Projects\\MyApp"
```

### 4. Tùy chọn nâng cao (không bắt buộc)
Bản portable chạy 100% offline không cần cài thêm thư viện nào. Nếu muốn mở rộng thêm:
- `pip install numpy` -> bật cache ma trận C-speed cho >10.000 chunk.
- `pip install fastembed` + đặt `EMBED_PROVIDER=auto-local` -> bật embedding dense đa ngôn ngữ offline (`multilingual-e5-small`).
- `pip install pypdf httpx fastapi uvicorn` -> bật đọc PDF, gọi OpenAI/Ollama/Notion API và HTTP REST API.
"""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _copy_vibe_framework_clean(src_pkg: Path, dest_pkg: Path) -> int:
    count = 0
    for item in sorted(src_pkg.rglob("*")):
        rel = item.relative_to(src_pkg)
        if any(part in EXCLUDED_DIR_NAMES for part in rel.parts):
            continue
        if item.is_dir():
            continue
        if item.suffix.lower() in EXCLUDED_EXTENSIONS:
            continue
        if len(rel.parts) == 1 and item.name in EXCLUDED_ROOT_FILES:
            continue
        target = dest_pkg / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        count += 1
    return count


def _read_version(src_pkg: Path) -> str:
    init_py = (src_pkg / "__init__.py").read_text(encoding="utf-8")
    for line in init_py.splitlines():
        if line.strip().startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "1.7.0"


def build_portable_bundle(
    repo_root: Path,
    output_dir: Path,
    create_zip: bool = True,
    create_pyz: bool = True,
) -> Dict[str, object]:
    repo_root = repo_root.resolve()
    output_dir = output_dir.resolve()
    src_pkg = repo_root / "vibe_framework"
    if not (src_pkg / "__init__.py").is_file():
        raise FileNotFoundError(f"vibe_framework package not found at {src_pkg}")

    version = _read_version(src_pkg)

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy clean vibe_framework package
    pkg_dest = output_dir / "vibe_framework"
    pkg_files = _copy_vibe_framework_clean(src_pkg, pkg_dest)

    # 2. Copy standalone MCP servers
    mcp_dest = output_dir / "mcp"
    mcp_dest.mkdir(parents=True, exist_ok=True)
    mcp_copied: List[str] = []
    for name in MCP_SCRIPTS:
        src = repo_root / "mcp" / name
        if src.is_file():
            shutil.copy2(src, mcp_dest / name)
            mcp_copied.append(name)

    # 3. Copy Node auto-recall hook wrapper
    hook_src = repo_root / "hooks" / "ecc_hooks" / "scripts" / "second-brain-recall.js"
    hooks_copied: List[str] = []
    if hook_src.is_file():
        hook_dest = output_dir / "hooks" / "second-brain-recall.js"
        hook_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(hook_src, hook_dest)
        hooks_copied.append("hooks/second-brain-recall.js")

    # 4. Copy essential Second Brain skill & rule templates
    templates_copied: List[str] = []
    rule_candidates = [
        repo_root / "vibe-code-framework" / "07-adapters" / "cursor" / "rules" / "second-brain-recall.mdc",
        repo_root / ".cursor" / "rules" / "second-brain-recall.mdc",
    ]
    rule_src = next((p for p in rule_candidates if p.is_file()), rule_candidates[0])
    template_pairs = [
        (
            repo_root / "vibe-code-framework" / "03-skills" / "ai_second-brain" / "SKILL.md",
            output_dir / "templates" / "skills" / "ai_second-brain" / "SKILL.md",
        ),
        (
            rule_src,
            output_dir / "templates" / "rules" / "second-brain-recall.mdc",
        ),
    ]
    for src, dst in template_pairs:
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            templates_copied.append(dst.relative_to(output_dir).as_posix())

    # 5. Write cross-platform launchers & README
    (output_dir / "portable.py").write_text(PORTABLE_PY_CONTENT, encoding="utf-8")
    (output_dir / "vibe.bat").write_text(VIBE_BAT_CONTENT, encoding="utf-8")
    (output_dir / "vibe.ps1").write_text(VIBE_PS1_CONTENT, encoding="utf-8")
    vibe_sh = output_dir / "vibe.sh"
    vibe_sh.write_text(VIBE_SH_CONTENT, encoding="utf-8", newline="\n")
    try:
        vibe_sh.chmod(vibe_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass
    (output_dir / "second-brain-mcp.bat").write_text(MCP_BAT_CONTENT, encoding="utf-8")
    (output_dir / "dashboard.bat").write_text(DASHBOARD_BAT_CONTENT, encoding="utf-8")
    (output_dir / "README.md").write_text(PORTABLE_README_CONTENT, encoding="utf-8")

    # 6. Build single-file executable zipapp (`vibe-framework.pyz`)
    pyz_path: Path | None = None
    if create_pyz:
        with tempfile.TemporaryDirectory() as stage:
            stage_path = Path(stage)
            shutil.copytree(pkg_dest, stage_path / "vibe_framework")
            (stage_path / "__main__.py").write_text(PYZ_MAIN_CONTENT, encoding="utf-8")
            pyz_path = output_dir / "vibe-framework.pyz"
            zipapp.create_archive(
                stage_path,
                target=pyz_path,
                interpreter="/usr/bin/env python3",
                compressed=True,
            )

    # 7. Write portable manifest with SHA-256 checksums
    file_hashes: Dict[str, str] = {}
    all_files = sorted(p for p in output_dir.rglob("*") if p.is_file())
    for f in all_files:
        file_hashes[f.relative_to(output_dir).as_posix()] = _sha256_file(f)

    manifest = {
        "name": "vibe-framework-portable",
        "version": version,
        "second_brain_version": "2.3.0",
        "built_at": datetime.now(timezone.utc).isoformat(),
        "zero_dependency_core": True,
        "python_requires": ">=3.10",
        "package_files": pkg_files,
        "mcp_servers": mcp_copied,
        "hooks": hooks_copied,
        "templates": templates_copied,
        "has_pyz": bool(pyz_path and pyz_path.is_file()),
        "total_files": len(file_hashes) + 1,
        "checksums_sha256": file_hashes,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 8. Compress into portable .zip archive next to output_dir
    zip_path: Path | None = None
    if create_zip:
        zip_path = output_dir.parent / f"{output_dir.name}.zip"
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for f in sorted(p for p in output_dir.rglob("*") if p.is_file()):
                arcname = f"{output_dir.name}/{f.relative_to(output_dir).as_posix()}"
                zf.write(f, arcname=arcname)

    return {
        "ok": True,
        "version": version,
        "output_dir": str(output_dir),
        "pyz_path": str(pyz_path) if pyz_path else None,
        "pyz_size_kb": round(pyz_path.stat().st_size / 1024, 1) if (pyz_path and pyz_path.exists()) else 0,
        "zip_path": str(zip_path) if zip_path else None,
        "zip_size_kb": round(zip_path.stat().st_size / 1024, 1) if (zip_path and zip_path.exists()) else 0,
        "total_files": manifest["total_files"],
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Vibe Framework Portable Edition")
    parser.add_argument(
        "--output",
        "-o",
        default="output/vibe-framework-portable",
        help="Destination folder for portable bundle (default: output/vibe-framework-portable)",
    )
    parser.add_argument("--no-zip", action="store_true", help="Skip creating .zip archive")
    parser.add_argument("--no-pyz", action="store_true", help="Skip creating single-file .pyz zipapp")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent
    out = Path(args.output)
    if not out.is_absolute():
        out = repo_root / out

    report = build_portable_bundle(
        repo_root=repo_root,
        output_dir=out,
        create_zip=not args.no_zip,
        create_pyz=not args.no_pyz,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
