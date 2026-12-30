<div align="center">

<img src="assets/banner.svg" alt="CubeByteWitness · Byte offsets 8 and 18 in a big-endian BIP file" width="100%">

**Check ENVI cube sizes and read exact samples at known coordinates to catch interleave or byte-order mistakes.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Before running a calibration pipeline, check one known pixel in each band. A complete file can still return an unexpected number at the right coordinate.

## One minute · Correct byte count, wrong sample

The [cube](examples/cube.raw) has all 20 expected bytes. Add `"expected_values":[2,13]` to compare two probes. The second sample is actually 14 at byte offset 18.

Run from the checkout with Python 3.11+. No install needed.

```bash
python cubebytewitness.py examples/known_samples.json --json
```

[Input](examples/known_samples.json) · [Full report](examples/known_samples.report.json) · Exit `1` · `details.probes[1]`

```json
{"index": [1, 1, 1], "byte_offset": 18, "value": 14, "expected_value": 13, "matches": false}
```

Provide one finite numeric value per probe in the same order. The default comparison is exact, including unsigned 64-bit integers. Optional `absolute_tolerance` is nonnegative and inclusive. Missing or non-finite samples always fail. Compare raw stored values before calibration. Matching a few coordinates cannot validate the rest of the cube.

<img src="assets/demo.svg" alt="known_samples.json · CubeByteWitness terminal output and exit 1" width="100%">

## Why CubeByteWitness?

- A file ends early.
- A header offset moves the first sample.
- An interleave change scrambles a probe.

<img src="assets/concept.svg" alt="Byte offsets 8 and 18 in a big-endian BIP file" width="100%">

Skip the four-byte header and read two signed 16-bit samples per pixel. At offset **18**, `00 0E` decodes to **14**. The expected value is 13.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python cubebytewitness.py examples/clean.json
python -m pip install .
cubebytewitness examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
cubebytewitness examples/flagged.json
```

## How it works

Check ENVI payload size and probe physical samples.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["binary"] = "short.raw"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "expected_bytes": 20,
  "actual_bytes": 18,
  "delta_bytes": -2,
  "probes": 2
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
cubebytewitness examples/clean.json --json > report.json
```

## Input and output

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `header` | `cube.hdr` | `cube.hdr` |
| `binary` | `cube.raw` | `short.raw` |
| `probes` | array (2) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `expected_bytes` | `20` | `20` |
| `actual_bytes` | `20` | `18` |
| `delta_bytes` | `0` | `-2` |
| `probes` | `2` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
cubebytewitness [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The field guide below describes the assumptions and edge cases for this calculation.

## Field guide

### Verify the byte layout before loading a hyperspectral cube

An ENVI header can describe the wrong binary file, endian order, interleave or dimensions. A successful read alone does not show that the intended samples occupy the expected offsets. CubeByteWitness checks the physical byte layout and reads explicit coordinates directly from the binary file, without loading the entire cube.

| Check | Evidence returned |
|---|---|
| Expected payload length | Header offset + samples × lines × bands × bytes per sample |
| Payload mismatch | Actual length and signed byte difference |
| Index layout | Physical byte offsets for BSQ, BIL and BIP |
| Scalar decoding | Signed/unsigned integers and floats with little- or big-endian byte order |
| Probe validity | Raw decoded values or null for incomplete/nonfinite samples |

Use it before dataset ingestion, after converting image storage layout, or while diagnosing a truncated binary file.

### Quick start

Python 3.11+. [Download ZIP](https://github.com/llwwx/CubeByteWitness/archive/refs/heads/main.zip), extract it and open a terminal inside the extracted directory. Use the standard-library CLI directly:

```bash
python cubebytewitness.py examples/clean.json
python cubebytewitness.py examples/flagged.json --json
```

No installation or external libraries are required to run from source. To install the local project when Python build tools are available:

```bash
python -m pip install .
cubebytewitness examples/clean.json --json
```

The tool is local and runs without a GPU, API key or network access. The installation command installs this checked-out source, not a package from a public registry.

### A worked example with real bytes

The included [header](examples/cube.hdr) describes a synthetic 2 × 2 × 2, big-endian int16, BIP cube with a four-byte header offset. Its expected length is 4 + 2 × 2 × 2 × 2 = 20 bytes. Use this [input](examples/clean.json) from the examples directory:

```json
{
  "header": "cube.hdr",
  "binary": "cube.raw",
  "probes": [[0, 1, 0], [1, 1, 1]]
}
```

| Fixture | Expected bytes | Actual bytes | Delta | Exit code |
|---|---:|---:|---:|---:|
| [Complete cube](examples/clean.json) | 20 | 20 | 0 | 0 |
| [Truncated cube](examples/flagged.json) | 20 | 18 | −2 | 1 |

The [complete report](examples/clean.report.json) records probe [0,1,0] at byte 8 with raw value 2, and [1,1,1] at byte 18 with value 14. The [truncated report](examples/flagged.report.json) records the latter probe as null. These actual fixture outputs demonstrate a reproducible byte-level check; they are not remote-sensing accuracy metrics.

### Input and interpretation

| Field | Requirement |
|---|---|
| `header`, `binary` | Relative regular-file paths contained inside the JSON file's directory |
| `probes` | At most 100,000 arrays of `[row, column, band]`, indexed from zero |

The parser accepts ENVI Standard real scalar types 1, 2, 3, 4, 5, 12, 13, 14 and 15. It validates required decimal integer fields, header signature, layout, byte order, exact length and coordinate bounds. See [ENVI header documentation](https://www.nv5geospatialsoftware.com/docs/enviheaderfiles.html) for format details.

For a width W, height H, band count B and scalar width S, the seek position is the header offset plus S multiplied by the interleave-specific linear index:

| Interleave | Linear index for row r, column c, band z |
|---|---|
| BSQ | (z × H + r) × W + c |
| BIL | (r × B + z) × W + c |
| BIP | (r × W + c) × B + z |

`--json` emits `schema_version`, `ok`, `summary`, and `details`. Exit code **0** means the checks passed; **1** means a valid input was flagged; **2** means invalid input or file error.

### Python API

Run from the extracted repository:

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["probes"])
```

### Scope and reliability

This is a byte-layout verifier, not a hyperspectral reflectance calibrator, georeferencing tool or semantic correctness checker. It supports flat, uncompressed ENVI Standard cubes with real scalar values, not complex samples. Matching file size and selected probes do not prove all metadata, calibration or values are correct. Compare probe values with independent references when available.

### Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

Tests cover exact physical offsets, interleaves, endianness, truncated input, malformed metadata and nonregular file/probe rejection. [CI](.github/workflows/ci.yml) builds wheels on Linux, Windows and macOS, and runs the installed CLI outside the checkout.

[Issues](https://github.com/llwwx/CubeByteWitness/issues) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [0BSD license](LICENSE)

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
