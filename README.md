<p align="center">
  <img src="assets/logo.png" alt="ParFlow logo" width="170">
</p>

<h1 align="center">ParFlow</h1>

<p align="center">
  <strong>ParFlow v1.0 — 54 file tools. Five parallel lanes. Zero AI models.</strong><br>
  Convert private files locally instead of uploading them to a cloud converter.
</p>

<p align="center">
  <img alt="ParFlow v1.0" src="https://img.shields.io/badge/release-v1.0-8b5cf6">
  <img alt="54 of 54 tools tested" src="https://img.shields.io/badge/tools-54%2F54%20tested-00c8ff">
  <img alt="No AI models" src="https://img.shields.io/badge/AI%20models-none-22c55e">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776ab">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-f59e0b">
</p>

<p align="center">
  <img src="assets/gui-screenshot.png" alt="ParFlow desktop interface" width="900">
</p>

## Why ParFlow?

Online converters are convenient until the file is private, large, or one of
dozens you need to process at once. They commonly add upload limits, queues,
accounts, watermarks, and a simple question: where did your document go?

ParFlow keeps every conversion on your computer. Independent files run across
five parallel lanes by default, and every registered tool is exercised
individually by the test suite.

- **54/54 tools tested individually** with real PDF, Word, Excel, CSV, image,
  text, ZIP, video, and audio inputs.
- **No AI models** to download, no API keys, and no network requirement.
- **Arabic and English requests** through a deterministic local rule parser.
- **CLI and optional desktop GUI** from the same tool registry.

## Quick start

Requires Python 3.10 or newer. Video/audio tools also need
[FFmpeg](https://ffmpeg.org/) on `PATH`.

```bash
git clone https://github.com/usahh7333/parflow-converter.git
cd parflow-converter
python -m pip install .
parflow doctor
parflow demo
```

The demo converts the bundled image, text, and audio examples in parallel.

## Everyday commands

Convert by file type, without remembering tool IDs:

```bash
parflow convert photo.png --to jpg
parflow convert report.pdf --to txt
parflow convert sales.xlsx --to csv
parflow convert images/*.png --to jpg --output converted
```

Use a specific tool:

```bash
parflow list-tools
parflow list-tools pdf
parflow run img_resize images/*.png --output resized --param width=800 --param height=600
parflow run pdf_merge first.pdf second.pdf --output merged.pdf
parflow run image_palette photo.png --output palette.json
parflow run img_bg_remove logo.png --output logo-transparent.png
```

Launch the optional desktop GUI:

```bash
python -m pip install ".[gui]"
parflow gui
```

## Tools

| Category | Count | Purpose |
|---|---:|---|
| Everyday conversions | 25 | PDF, Word, Excel/CSV, image, text, QR, password, and ZIP renaming |
| Documents, data & text | 17 | Palettes, reports, filtering, summaries, transliteration, background removal, URL cleaning |
| Media & batch | 9 | Video trim/merge/convert/compress/frames/metadata, waveform, batch reports/conversion |
| Advanced pipelines | 3 | Video montage, scene detection, and multi-tool pipelines |
| **Total** | **54** | Every tool local and individually tested |

See the complete [54-tool catalog](docs/TOOLS.md), with one line explaining
the purpose, input, and output of every tool.

### Offline-first alternatives

ParFlow deliberately replaces external APIs and AI models with deterministic
local tools:

| Instead of | ParFlow uses |
|---|---|
| Cloud OCR service | `image_palette` and `batch_image_info` local image analysis |
| Translation API | `text_transliterate` Arabic/Latin transliteration |
| URL-shortening service | `url_clean` tracking-parameter removal |
| AI background-removal model | `img_bg_remove` border flood-fill for solid backgrounds |
| Speech-recognition model | `audio_waveform` local waveform rendering |
| AI request routing | Deterministic Arabic/English rule parser |

### Honest limits

- Background removal is deterministic flood-fill for **solid or near-solid
  backgrounds** such as logos, product shots, and screenshots. It is not a
  photographic segmentation model.
- Word-to-PDF prefers LibreOffice for layout fidelity and falls back to a
  readable text PDF when LibreOffice is unavailable.
- FFmpeg is required for video/audio tools; `parflow doctor` reports exactly
  what is installed.

## Benchmark

Reproduce the local benchmark on your own machine:

```bash
python scripts/benchmark.py --files 50 --workers 5
```

On the development test machine, 50 PNG images converted to JPEG in 1.35s
with one lane and 0.75s with five thread lanes (1.80x speedup). Your CPU, disk, and file
types will change the result; the script prints the machine and workload so
the number can be checked rather than trusted. Full machine and workload details are in [docs/BENCHMARK.md](docs/BENCHMARK.md).

## Arabic and English requests

The desktop GUI includes a small deterministic Arabic/English rule parser.
For example, “حول PDF إلى Word” and “convert PDF to Word” both select
`pdf_to_word`. This is ordinary pattern matching in the repository — not an
AI service and not a network call.

## Verify in under a minute

```bash
python -m pip install . && python scripts/verify.py
```

That checks the 54-tool registry and category counts, runs `parflow doctor`,
and converts the image, text, and audio demo in parallel.

## Development

```bash
python -m pip install -r requirements.txt pytest
python -m pytest -q
```

`tests/test_all_tools.py` contains one individually named test per tool and
fails if a registered tool has no test case. Please keep new tools local and
deterministic, and add a real input/output validation for each one.

## Project layout

```text
main.py          CLI, demo, doctor, and optional GUI launcher
core/            Tool registry, task model, and parallel executor
tools/           PDF, image, Excel/text, video/audio, and batch tools
nlp/             Local Arabic/English rule parser
parflow/         Optional PyQt5 desktop interface
examples/        Image, text, and audio files used by the demo
scripts/         Reproducible benchmark and one-command verification
tests/           CLI tests plus one test per registered tool
```

## Licence

ParFlow's project code is available under the [MIT License](LICENSE).

Third-party dependencies keep their own licences. In particular, the optional
PyQt5 GUI dependency is GPL/commercial dual-licensed, so review its terms
before redistributing a combined GUI build. The default CLI does not require
PyQt5.
