# CubeByteWitness

[![CI](https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml)

**Check ENVI payload size and probe physical samples.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Read a real ENVI header and binary payload, validate byte count, compute physical offsets for BSQ/BIL/BIP, decode explicit probes with endian handling. Reference: https://www.nv5geospatialsoftware.com/docs/enviheaderfiles.html

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
cubebytewitness examples/clean.json
cubebytewitness examples/flagged.json --json
```

Or run without installing: `python cubebytewitness.py examples/clean.json`.

## Input contract

header and binary paths relative to the JSON file directory (regular files only, no escape outside that directory); probes list [row,column,band], zero-based, at most 100,000 coordinates. Real scalar ENVI types only. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
expected_bytes: 20
actual_bytes: 20
delta_bytes: 0
probes: 2
exit: 0
```
### Flagged fixture

```text
expected_bytes: 20
actual_bytes: 18
delta_bytes: -2
probes: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Flat uncompressed ENVI Standard data, not complex samples or georeferencing. Exact length required. Probe values are raw, not calibrated reflectance.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
