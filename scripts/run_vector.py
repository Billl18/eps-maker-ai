#!/usr/bin/env python3
"""
Vector Generator AI CLI entry point (alias to run_eps.py).
Exports twin lossless .svg + .eps (4K pt, matching stem) and 300 PPI PNG preview.
"""

import sys
from pathlib import Path

_DIR = str(Path(__file__).resolve().parent)
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

from run_eps import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
