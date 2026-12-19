# ParFlow v1.0 benchmark evidence

Measured on 2026-12-18 with the included reproducible script:

```bash
python scripts/benchmark.py --files 50 --workers 5
```

## Machine

- OS: Linux x86_64
- CPU: AMD EPYC 9D64
- CPU cores available to the test process: 4
- RAM available to the test environment: 7.8 GiB
- Python: 3.12.3
- FFmpeg: 8.1.2

## Workload

- Batch size: 50 files
- Input: generated PNG images, 1200x800
- Conversion: PNG to JPEG with `img_convert`
- Every output is verified non-empty by the benchmark script

## Result

```text
Machine: Linux x86_64 | Python 3.12.3
Workload: 50 PNG images (1200x800) converted to JPEG
1 lane:  1.35s
5 lanes: 0.75s
Thread speedup: 1.80x
5 process lanes: 1.13s
Process speedup: 1.20x
```

The thread backend is the default. The process backend is available with
`--backend process`; on this small test environment its process-startup and
byte-copying overhead makes it slower than threads for this workload.
