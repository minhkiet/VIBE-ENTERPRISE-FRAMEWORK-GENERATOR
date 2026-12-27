#!/usr/bin/env python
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
