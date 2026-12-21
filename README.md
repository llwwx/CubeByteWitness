<div align="center">

<h1>CubeByteWitness</h1>

<p><strong>Witness the actual bytes of an ENVI raster</strong></p>

<p>Validate payload length · decode physical samples · diagnose truncation</p>

<p>
  <a href="https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml"><img src="https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-0BSD-475569?style=flat-square" alt="0BSD license"></a>
  <img src="https://img.shields.io/badge/offline-local%20first-0D9488?style=flat-square" alt="Offline, local first">
</p>

<p><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://github.com/llwwx/CubeByteWitness/archive/refs/heads/main.zip">Download ZIP</a> · <a href="examples/">Example data</a> · <a href="tests/">Tests</a></p>

<img src="assets/demo.svg" alt="Witness the actual bytes of an ENVI raster" width="900">

</div>

## Verify the byte layout before loading a hyperspectral cube

An ENVI header can describe the wrong binary file, endian order, interleave or dimensions. A successful read alone does not show that the intended samples occupy the expected offsets. CubeByteWitness checks the physical byte layout and reads explicit coordinates directly from the binary file, without loading the entire cube.

| Check | Evidence returned |
|---|---|
| Expected payload length | Header offset + samples × lines × bands × bytes per sample |
| Payload mismatch | Actual length and signed byte difference |
| Index layout | Physical byte offsets for BSQ, BIL and BIP |
| Scalar decoding | Signed/unsigned integers and floats with little- or big-endian byte order |
| Probe validity | Raw decoded values or null for incomplete/nonfinite samples |

Use it before dataset ingestion, after converting image storage layout, or while diagnosing a truncated binary file.

## Quick start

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

## A worked example with real bytes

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

## Input and interpretation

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

## Python API

Run from the extracted repository:

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["probes"])
```

## Scope and reliability

This is a byte-layout verifier, not a hyperspectral reflectance calibrator, georeferencing tool or semantic correctness checker. It supports flat, uncompressed ENVI Standard cubes with real scalar values, not complex samples. Matching file size and selected probes do not prove all metadata, calibration or values are correct. Compare probe values with independent references when available.

### Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

Tests cover exact physical offsets, interleaves, endianness, truncated input, malformed metadata and nonregular file/probe rejection. [CI](.github/workflows/ci.yml) builds wheels on Linux, Windows and macOS, and runs the installed CLI outside the checkout.

[Issues](https://github.com/llwwx/CubeByteWitness/issues) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [0BSD license](LICENSE)
