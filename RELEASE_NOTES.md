# ParFlow v1.0

**54 file tools. Five parallel lanes. Zero AI models.**

ParFlow v1.0 converts private files locally instead of uploading them to a
cloud converter. Every one of the 54 registered tools is exercised
individually by the test suite with real inputs and validated outputs.

## Highlights

- PDF, image, Excel, CSV, text, ZIP, video, and audio tools
- Batch conversion across five parallel lanes
- Friendly CLI: `parflow convert photo.png --to jpg`
- `parflow doctor` dependency check and `parflow demo`
- Arabic and English requests through a deterministic local rule parser
- Optional PyQt5 desktop GUI
- MIT licence

## Requirements

- Python 3.10+
- FFmpeg for video/audio tools
- LibreOffice optional for best Word-to-PDF layout fidelity

## Install

```bash
python -m pip install .
parflow doctor
parflow demo
```

Background removal is deterministic and intended for solid or near-solid
backgrounds such as logos, product shots, and screenshots.

## Test and benchmark results

- **61 tests passing**, including one individually named test for each of the
  54 tools.
- Benchmark workload: 50 PNG images (1200x800) converted to JPEG.
- 1 lane: **1.35s**
- 5 thread lanes: **0.75s** (**1.80x speedup**; AMD EPYC 9D64, 4 cores available, Python 3.12.3)

Reproduce it with:

```bash
python scripts/benchmark.py --files 50 --workers 5
```
