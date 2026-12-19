#!/usr/bin/env python3
"""One-command ParFlow verification: registry, doctor checks, and demo.

Run after `pip install .`:

    python scripts/verify.py

It does not need pytest. The full 61-test suite remains `python -m pytest -q`.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.registry import TOOLS


def main() -> int:
    started = time.perf_counter()
    groups = {group: sum(tool.group == group for tool in TOOLS.values()) for group in range(1, 5)}
    print(f"Registered tools: {len(TOOLS)} (groups: {groups})")
    assert len(TOOLS) == 54, "Expected exactly 54 registered tools"
    assert groups == {1: 25, 2: 17, 3: 9, 4: 3}, f"Unexpected group counts: {groups}"

    for command in (
        [sys.executable, str(ROOT / "main.py"), "doctor"],
        [sys.executable, str(ROOT / "main.py"), "--version"],
    ):
        subprocess.run(command, check=True)

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "demo", "--output-dir", tmp],
            check=True,
        )
        outputs = sorted(path.name for path in Path(tmp).iterdir())
        print(f"Demo outputs: {outputs}")
        assert outputs == ["sample-audio.mp3", "sample-image.pdf", "sample-text.json"]

    print(f"Verification passed in {time.perf_counter() - started:.2f}s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
