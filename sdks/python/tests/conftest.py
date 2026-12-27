"""Ensure local `sdks/python` package is importable when running pytest from repo root."""

from __future__ import annotations

import sys
from pathlib import Path

SDK_ROOT = str(Path(__file__).resolve().parent.parent)
if SDK_ROOT not in sys.path:
    sys.path.insert(0, SDK_ROOT)
