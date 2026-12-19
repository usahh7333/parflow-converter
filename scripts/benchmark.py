#!/usr/bin/env python3
"""Reproducible local benchmark: sequential work vs ParFlow lanes.

Generates the same image batch in memory, converts every file once with one
lane and once with five lanes, and verifies every output. No network or AI.
"""

from __future__ import annotations

import argparse
import asyncio
import io
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw

from core.executor import ParallelExecutor
from core.models import Task


def make_batch(count: int) -> dict[str, bytes]:
    files = {}
    for index in range(count):
        image = Image.new("RGB", (1200, 800), (index * 37 % 255, 80, 180))
        draw = ImageDraw.Draw(image)
        for lane in range(5):
            x = 80 + lane * 210
            draw.rounded_rectangle((x, 180, x + 150, 620), radius=28, fill=(0, 200, 255))
        draw.text((80, 80), f"ParFlow benchmark {index + 1}", fill="white")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        files[f"image-{index:03d}.png"] = buffer.getvalue()
    return files


async def run_batch(files: dict[str, bytes], workers: int, backend: str = "thread") -> float:
    tasks = [
        Task(
            tool_id="img_convert",
            params={"target_format": "JPEG"},
            file_key=key,
        )
        for key in files
    ]
    started = time.perf_counter()
    results = await ParallelExecutor(max_parallel=workers, backend=backend).run(tasks, files)
    elapsed = time.perf_counter() - started
    if not all(result.success and result.data for result in results):
        failures = [result.error for result in results if not result.success]
        raise RuntimeError(f"Benchmark conversion failed: {failures}")
    return elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", type=int, default=50, help="Images to convert (default: 50)")
    parser.add_argument("--workers", type=int, default=5, help="Parallel lanes (default: 5)")
    args = parser.parse_args()

    files = make_batch(args.files)
    sequential = asyncio.run(run_batch(files, workers=1))
    parallel = asyncio.run(run_batch(files, workers=args.workers))
    process = asyncio.run(run_batch(files, workers=args.workers, backend="process"))
    speedup = sequential / parallel if parallel else 0
    process_speedup = sequential / process if process else 0

    print(f"Machine: {platform.system()} {platform.machine()} | Python {platform.python_version()}")
    print(f"Workload: {args.files} PNG images (1200x800) converted to JPEG")
    print(f"1 lane:  {sequential:.2f}s")
    print(f"{args.workers} lanes: {parallel:.2f}s")
    print(f"Thread speedup: {speedup:.2f}x")
    print(f"{args.workers} process lanes: {process:.2f}s")
    print(f"Process speedup: {process_speedup:.2f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
