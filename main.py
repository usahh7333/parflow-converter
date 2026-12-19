#!/usr/bin/env python3
"""ParFlow command-line entry point.

Examples:
    python main.py list-tools
    python main.py demo
    python main.py run img_convert photo.png --output photo.jpg --param target_format=JPEG
    python main.py run img_resize images/*.png --output resized --param width=800 --param height=600
    python main.py gui

The conversion core is local and deterministic. It does not require an AI
service or an API key. A small number of clearly labelled optional tools use
the network, a system program such as FFmpeg/Tesseract, or a local AI model.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

__version__ = "1.0.0"

GROUP_NAMES = {
    1: "Everyday conversions",
    2: "Documents, data & text",
    3: "Media & batch",
    4: "Advanced pipelines",
}
NETWORK_TOOLS: set[str] = set()
OPTIONAL_AI_TOOLS: set[str] = set()
OPTIONAL_TOOLS: set[str] = set()
MULTI_INPUT_TOOLS = {
    "pdf_merge",
    "image_to_pdf",
    "excel_merge",
    "video_merge",
    "video_montage",
}


def _parse_param(raw: str) -> tuple[str, Any]:
    if "=" not in raw:
        raise argparse.ArgumentTypeError(f"Parameter must use key=value: {raw!r}")
    key, value = raw.split("=", 1)
    key = key.strip()
    if not key:
        raise argparse.ArgumentTypeError("Parameter name cannot be empty")
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return key, lowered == "true"
    try:
        return key, json.loads(value)
    except json.JSONDecodeError:
        return key, value


def _tool_note(tool_id: str) -> str:
    if tool_id in NETWORK_TOOLS:
        return "network"
    if tool_id in OPTIONAL_AI_TOOLS:
        return "optional local AI"
    if tool_id in OPTIONAL_TOOLS:
        return "optional dependency"
    return "local"


def cmd_list_tools(args: argparse.Namespace) -> int:
    from core.registry import TOOLS, list_by_group, search_tools

    tools = search_tools(args.search) if args.search else list(TOOLS.values())
    if args.json:
        print(json.dumps([
            {
                "id": tool.id,
                "name": tool.name,
                "group": GROUP_NAMES[tool.group],
                "accepts": tool.accepts,
                "returns": tool.returns,
                "dependency": _tool_note(tool.id),
            }
            for tool in tools
        ], indent=2))
        return 0 if tools else 1
    if not tools:
        print(f"No tools match {args.search!r}.")
        return 1

    if args.search:
        for tool in tools:
            print(f"{tool.id:20} {tool.name} [{_tool_note(tool.id)}]")
        return 0

    for group in sorted(GROUP_NAMES):
        group_tools = list_by_group(group)
        print(f"\n{GROUP_NAMES[group]} ({len(group_tools)})")
        for tool in group_tools:
            print(f"  {tool.id:20} {tool.name} [{_tool_note(tool.id)}]")
    print(f"\n{len(TOOLS)} tools total. All 54 tools are local: no AI model, API key, or network is required.")
    return 0


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(2, 10_000):
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find a free output name for {path}")


def _output_paths(
    inputs: list[Path],
    output: Path | None,
    default_filename: str,
    *,
    multi_input: bool,
) -> list[Path]:
    suffix = Path(default_filename).suffix or ".bin"
    if multi_input or len(inputs) == 1:
        if output is None:
            stem = inputs[0].stem if inputs else Path(default_filename).stem
            return [_unique_path(Path.cwd() / f"{stem}-parflow{suffix}")]
        if output.exists() and output.is_dir():
            stem = inputs[0].stem if inputs else Path(default_filename).stem
            return [_unique_path(output / f"{stem}-parflow{suffix}")]
        return [output]

    output_dir = output or (Path.cwd() / "parflow-output")
    output_dir.mkdir(parents=True, exist_ok=True)
    return [
        _unique_path(output_dir / f"{input_path.stem}-parflow{suffix}")
        for input_path in inputs
    ]


async def _run_tasks(tasks: list, files: dict[str, bytes], workers: int, backend: str = "thread"):
    from core.executor import ParallelExecutor

    executor = ParallelExecutor(max_parallel=workers, backend=backend)
    return await executor.run(tasks, files)


def cmd_run(args: argparse.Namespace) -> int:
    from core.executor import _default_filename
    from core.models import Task
    from core.registry import TOOLS

    if args.tool not in TOOLS:
        print(f"Unknown tool: {args.tool}\nRun: python main.py list-tools", file=sys.stderr)
        return 2

    inputs = [Path(value).expanduser() for value in args.inputs]
    missing = [str(path) for path in inputs if not path.is_file()]
    if missing:
        print("Input file(s) not found:\n  " + "\n  ".join(missing), file=sys.stderr)
        return 2

    params = dict(args.param or [])
    multi_input = args.tool in MULTI_INPUT_TOOLS
    files: dict[str, bytes] = {}
    tasks: list[Task] = []

    for index, input_path in enumerate(inputs):
        key = f"{index:04d}-{input_path.name}"
        files[key] = input_path.read_bytes()
        if not multi_input:
            task_params = dict(params)
            task_params.setdefault("ext", input_path.suffix.lstrip(".").lower() or "bin")
            tasks.append(Task(tool_id=args.tool, params=task_params, file_key=key))

    if multi_input:
        task_params = dict(params)
        if inputs and inputs[0].suffix:
            task_params.setdefault("ext", inputs[0].suffix.lstrip(".").lower())
        tasks = [Task(tool_id=args.tool, params=task_params)]

    outputs = _output_paths(
        inputs,
        Path(args.output).expanduser() if args.output else None,
        _default_filename(args.tool),
        multi_input=multi_input,
    )

    started = time.perf_counter()
    results = asyncio.run(_run_tasks(tasks, files, args.workers, args.backend))
    elapsed = time.perf_counter() - started

    failures = 0
    for result, output_path in zip(results, outputs):
        if result.success and result.data is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(result.data)
            print(f"OK   {result.tool_id}: {output_path} ({len(result.data):,} bytes)")
        else:
            failures += 1
            print(f"FAIL {result.tool_id}: {result.error}", file=sys.stderr)

    print(
        f"Finished {len(results) - failures}/{len(results)} task(s) "
        f"in {elapsed:.2f}s with up to {args.workers} parallel lane(s)."
    )
    return 1 if failures else 0


def _demo_samples() -> list[tuple[str, str, str, dict[str, Any], bytes]]:
    """Bundled examples in a checkout; generated samples when installed."""
    examples = ROOT / "examples"
    paths = [examples / "sample.png", examples / "sample.txt", examples / "sample.wav"]
    if all(path.is_file() for path in paths):
        payloads = [path.read_bytes() for path in paths]
    else:
        import io
        import math
        import struct
        import wave

        from PIL import Image, ImageDraw

        image = Image.new("RGB", (640, 400), (8, 12, 24))
        draw = ImageDraw.Draw(image)
        for lane, color in enumerate([(0, 200, 255), (79, 110, 247), (139, 92, 246), (30, 217, 138), (245, 166, 35)]):
            x = 70 + lane * 105
            draw.rounded_rectangle((x, 110, x + 64, 300), radius=16, fill=color)
        draw.text((70, 55), "ParFlow parallel lanes", fill="white")
        image_buffer = io.BytesIO()
        image.save(image_buffer, format="PNG")

        audio_buffer = io.BytesIO()
        with wave.open(audio_buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            frames = b"".join(
                struct.pack("<h", int(12000 * math.sin(2 * math.pi * 440 * index / 8000)))
                for index in range(8000)
            )
            wav.writeframes(frames)

        payloads = [
            image_buffer.getvalue(),
            b"ParFlow converts files locally.\nNo AI models.\nNo uploads.\n",
            audio_buffer.getvalue(),
        ]

    return [
        ("image_to_pdf", "sample.png", "sample-image.pdf", {}, payloads[0]),
        ("text_to_json", "sample.txt", "sample-text.json", {}, payloads[1]),
        ("audio_extract", "sample.wav", "sample-audio.mp3", {"ext": "wav"}, payloads[2]),
    ]


def cmd_demo(args: argparse.Namespace) -> int:
    """Convert image, text, and audio examples in parallel."""
    from core.models import Task

    jobs = _demo_samples()
    output_dir = Path(args.output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, bytes] = {}
    tasks: list[Task] = []
    outputs: list[Path] = []
    for index, (tool_id, input_name, output_name, params, payload) in enumerate(jobs):
        key = f"{index:04d}-{input_name}"
        files[key] = payload
        tasks.append(Task(tool_id=tool_id, params=params, file_key=key))
        outputs.append(output_dir / output_name)

    print("Running image, text, and audio examples in parallel (no AI models)...")
    started = time.perf_counter()
    results = asyncio.run(_run_tasks(tasks, files, args.workers, args.backend))
    elapsed = time.perf_counter() - started

    failures = 0
    for (tool_id, input_name, _, _, _), result, output_path in zip(jobs, results, outputs):
        if result.success and result.data is not None:
            output_path.write_bytes(result.data)
            print(f"OK   {input_name} -> {output_path} ({len(result.data):,} bytes)")
        else:
            failures += 1
            print(f"FAIL {tool_id} ({input_name}): {result.error}", file=sys.stderr)
            if tool_id == "audio_extract":
                print("     The audio lane needs FFmpeg installed and on PATH.", file=sys.stderr)

    print(f"Demo finished in {elapsed:.2f}s.")
    return 1 if failures else 0



IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff", "tif"}
VIDEO_EXTENSIONS = {"mp4", "mkv", "webm", "avi", "mov", "m4v"}
AUDIO_EXTENSIONS = {"wav", "mp3", "m4a", "aac", "flac", "ogg"}


def _convert_tool(input_path: Path, target: str) -> tuple[str, dict[str, Any]] | None:
    """Map a familiar input/output pair to the right ParFlow tool."""
    source = input_path.suffix.lower().lstrip(".")
    target = target.lower().lstrip(".")
    if source in IMAGE_EXTENSIONS:
        if target == "pdf":
            return "image_to_pdf", {}
        if target in IMAGE_EXTENSIONS:
            return "img_convert", {"target_format": "JPEG" if target in {"jpg", "jpeg"} else target.upper()}
    if source == "pdf":
        if target == "txt":
            return "pdf_to_text", {}
        if target == "docx":
            return "pdf_to_word", {}
        if target == "pdf":
            return "pdf_compress", {}
        if target == "zip":
            return "pdf_split", {}
    if source in {"docx", "doc"} and target == "pdf":
        return "word_to_pdf", {}
    if source in {"xlsx", "xls"}:
        if target == "csv":
            return "excel_to_csv", {}
        if target == "docx":
            return "excel_report", {}
        if target == "txt":
            return "data_summary", {}
    if source == "csv":
        if target == "xlsx":
            return "csv_to_excel", {}
        if target == "txt":
            return "data_summary", {}
    if source in {"txt", "md"} and target == "json":
        return "text_to_json", {}
    if source in AUDIO_EXTENSIONS and target == "mp3":
        return "audio_extract", {"ext": source}
    if source in VIDEO_EXTENSIONS:
        if target == "mp3":
            return "audio_extract", {"ext": source}
        if target in VIDEO_EXTENSIONS:
            return "video_convert", {"src_ext": source, "target_ext": target}
        if target == "zip":
            return "video_frames", {"ext": source}
        if target == "json":
            return "video_metadata", {"ext": source}
    return None


def cmd_convert(args: argparse.Namespace) -> int:
    """Friendly conversion command: `parflow convert photo.png --to jpg`."""
    from core.models import Task

    inputs = [Path(value).expanduser() for value in args.inputs]
    missing = [str(path) for path in inputs if not path.is_file()]
    if missing:
        print("Input file(s) not found:\n  " + "\n  ".join(missing), file=sys.stderr)
        return 2

    target = args.to.lower().lstrip(".")
    jobs = []
    unsupported = []
    for input_path in inputs:
        mapped = _convert_tool(input_path, target)
        if mapped is None:
            unsupported.append(f"{input_path.name} -> .{target}")
        else:
            jobs.append((input_path, *mapped))
    if unsupported:
        print(
            "No automatic conversion for:\n  " + "\n  ".join(unsupported)
            + "\nRun `parflow list-tools` to choose a tool explicitly.",
            file=sys.stderr,
        )
        return 2

    output = Path(args.output).expanduser() if args.output else None
    if output is not None and len(jobs) > 1 and not (output.exists() and output.is_dir()):
        # For a batch, --output is a directory; create it rather than
        # guessing that the user wanted one overwritten file.
        output.mkdir(parents=True, exist_ok=True)

    files: dict[str, bytes] = {}
    tasks: list[Task] = []
    outputs: list[Path] = []
    for index, (input_path, tool_id, params) in enumerate(jobs):
        key = f"{index:04d}-{input_path.name}"
        files[key] = input_path.read_bytes()
        tasks.append(Task(tool_id=tool_id, params=params, file_key=key))
        if output is None:
            outputs.append(_unique_path(input_path.with_suffix(f".{target}")))
        elif len(jobs) == 1 and not output.is_dir():
            outputs.append(output)
        else:
            outputs.append(_unique_path(output / f"{input_path.stem}.{target}"))

    started = time.perf_counter()
    results = asyncio.run(_run_tasks(tasks, files, args.workers, args.backend))
    elapsed = time.perf_counter() - started
    failures = 0
    report = []
    for (input_path, tool_id, _), result, output_path in zip(jobs, results, outputs):
        if result.success and result.data is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(result.data)
            report.append({
                "input": str(input_path), "tool": tool_id,
                "output": str(output_path), "bytes": len(result.data), "ok": True,
            })
            if not args.json:
                print(f"OK   {input_path.name} -> {output_path} ({len(result.data):,} bytes)")
        else:
            failures += 1
            report.append({
                "input": str(input_path), "tool": tool_id,
                "error": result.error, "ok": False,
            })
            if not args.json:
                print(f"FAIL {input_path.name}: {result.error}", file=sys.stderr)

    if args.json:
        print(json.dumps({"ok": failures == 0, "seconds": round(elapsed, 3), "results": report}, indent=2))
    else:
        print(f"Finished {len(results) - failures}/{len(results)} conversion(s) in {elapsed:.2f}s.")
    return 1 if failures else 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Show exactly what is installed; no guessing and no AI dependency."""
    checks = []

    def package(label: str, module: str, required: bool = True):
        found = importlib.util.find_spec(module) is not None
        checks.append({"name": label, "ok": found, "required": required})
        return found

    def program(label: str, executable: str, required: bool = False):
        found = shutil.which(executable) is not None
        checks.append({"name": label, "ok": found, "required": required})
        return found

    checks.append({"name": f"Python {sys.version_info.major}.{sys.version_info.minor}", "ok": sys.version_info >= (3, 10), "required": True})
    package("Pillow (images)", "PIL")
    package("pypdf + ReportLab (PDF)", "pypdf")
    package("openpyxl (Excel)", "openpyxl")
    package("python-docx (Word)", "docx")
    package("qrcode", "qrcode")
    program("FFmpeg (video/audio)", "ffmpeg")
    program("FFprobe (media metadata)", "ffprobe")
    program("LibreOffice (best Word-to-PDF layout)", "libreoffice")
    package("PyQt5 (optional GUI)", "PyQt5", required=False)

    core_ok = all(check["ok"] for check in checks if check["required"])
    if args.json:
        print(json.dumps({"core_ok": core_ok, "ai_required": False, "checks": checks}, indent=2))
    else:
        print("ParFlow doctor")
        for check in checks:
            mark = "OK  " if check["ok"] else ("MISS" if check["required"] else "----")
            suffix = "" if check["required"] else " (optional)"
            print(f"{mark} {check['name']}{suffix}")
        print("\nCore ready." if core_ok else "\nCore is missing a required package; run: pip install -r requirements.txt")
        print("All 54 tools are local: no AI model, API key, or network is required.")
    return 0 if core_ok else 1


def cmd_gui(_args: argparse.Namespace) -> int:
    try:
        from parflow.main import main as gui_main
    except ImportError as exc:
        print(
            "The desktop GUI needs the optional PyQt5 dependency.\n"
            "Install it with: pip install -r requirements-gui.txt\n"
            f"Import error: {exc}",
            file=sys.stderr,
        )
        return 2
    gui_main()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="parflow",
        description="Local-first parallel file converter. No AI service or API key required.",
    )
    parser.add_argument("--version", action="version", version=f"ParFlow {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    list_parser = subparsers.add_parser("list-tools", help="List all 54 tools")
    list_parser.add_argument("search", nargs="?", help="Optional search text")
    list_parser.add_argument("--json", action="store_true", help="Machine-readable output")
    list_parser.set_defaults(func=cmd_list_tools)

    run_parser = subparsers.add_parser("run", help="Run one tool on one or many files")
    run_parser.add_argument("tool", help="Tool id, for example img_convert")
    run_parser.add_argument("inputs", nargs="+", help="Input file(s)")
    run_parser.add_argument(
        "-o",
        "--output",
        help="Output file for one task, or output directory for many files",
    )
    run_parser.add_argument(
        "--param",
        action="append",
        type=_parse_param,
        metavar="KEY=VALUE",
        help="Tool parameter; repeat as needed",
    )
    run_parser.add_argument("--workers", type=int, default=5, help="Parallel lanes (default: 5)")
    run_parser.add_argument("--backend", choices=["thread", "process"], default="thread", help="Parallel backend (default: thread)")
    run_parser.set_defaults(func=cmd_run)

    demo_parser = subparsers.add_parser(
        "demo", help="Convert the bundled image, text, and audio examples"
    )
    demo_parser.add_argument(
        "--output-dir", default="examples/output", help="Demo output directory"
    )
    demo_parser.add_argument("--workers", type=int, default=5, help="Parallel lanes (default: 5)")
    demo_parser.add_argument("--backend", choices=["thread", "process"], default="thread", help="Parallel backend (default: thread)")
    demo_parser.set_defaults(func=cmd_demo)

    convert_parser = subparsers.add_parser(
        "convert", help="Convert by file type, for example: convert photo.png --to jpg"
    )
    convert_parser.add_argument("inputs", nargs="+", help="Input file(s)")
    convert_parser.add_argument("--to", required=True, help="Target extension, for example jpg, pdf, txt, csv, mp3")
    convert_parser.add_argument("-o", "--output", help="Output file, or directory for a batch")
    convert_parser.add_argument("--workers", type=int, default=5, help="Parallel lanes (default: 5)")
    convert_parser.add_argument("--backend", choices=["thread", "process"], default="thread", help="Parallel backend (default: thread)")
    convert_parser.add_argument("--json", action="store_true", help="Machine-readable output")
    convert_parser.set_defaults(func=cmd_convert)

    doctor_parser = subparsers.add_parser("doctor", help="Check core and optional dependencies")
    doctor_parser.add_argument("--json", action="store_true", help="Machine-readable output")
    doctor_parser.set_defaults(func=cmd_doctor)

    gui_parser = subparsers.add_parser("gui", help="Launch the optional desktop GUI")
    gui_parser.set_defaults(func=cmd_gui)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if not hasattr(args, "func"):
        # `python main.py` remains the desktop entry point when PyQt5 exists.
        # Without the optional GUI dependency, show useful CLI help instead
        # of failing with a traceback.
        try:
            import PyQt5  # noqa: F401
        except ImportError:
            parser.print_help()
            print("\nTip: run `python main.py demo` to verify the local core.")
            return 0
        return cmd_gui(args)
    if getattr(args, "workers", 5) < 1:
        parser.error("--workers must be at least 1")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
