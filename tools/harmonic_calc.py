#!/usr/bin/env python3
"""谐波命中计算本地适配壳。

当前 Sprint 0 直接委派 Echo 原生实现，后续 Sprint 可在此扩展 EMC 专属能力
（如交调、混频、带外泄露预估）。
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ECHO_SCRIPT = Path(__file__).parent.parent / "vendor" / "echo" / "tools" / "harmonic_calc.py"


def main() -> int:
    if not ECHO_SCRIPT.exists():
        print(
            f"[harmonic-calc] Echo submodule not initialized at {ECHO_SCRIPT}\n"
            "Run: git submodule update --init vendor/echo",
            file=sys.stderr,
        )
        return 2

    return subprocess.call([sys.executable, str(ECHO_SCRIPT), *sys.argv[1:]])


if __name__ == "__main__":
    sys.exit(main())
