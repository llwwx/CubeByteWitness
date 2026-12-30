"""Check ENVI payload size and probe physical samples."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "CubeByteWitness"
TAGLINE = "Check ENVI payload size and probe physical samples."


def _expected_probes(data, requested):
    if "expected_values" not in data:
        if "absolute_tolerance" in data:
            raise ValueError("absolute_tolerance requires expected_values")
        return None, 0
    expected = data["expected_values"]
    if not requested or not isinstance(expected, list) or len(expected) != len(requested):
        raise ValueError("expected_values must align with nonempty probes")
    for value in expected:
        num(value)  # Validate only. Preserve integer precision for 64-bit payloads.
    tolerance = num(data.get("absolute_tolerance", 0))
    if tolerance < 0:
        raise ValueError("negative absolute_tolerance")
    return expected, tolerance


def _matches(observed, expected, tolerance):
    if observed is None:
        return False
    if not tolerance:
        return observed == expected
    if isinstance(observed, int) and isinstance(expected, int):
        return abs(observed - expected) <= tolerance
    # Avoid narrowing a 64-bit integer when the reference is floating point.
    from fractions import Fraction

    return abs(Fraction(observed) - Fraction(expected)) <= tolerance


def analyze(data, base_dir):
    import struct

    def safe(k):
        value = data[k]
        if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
            raise ValueError(f"{k} must be a relative path")
        p = (base_dir / value).resolve()
        if not p.is_relative_to(base_dir.resolve()):
            raise ValueError("path outside input directory")
        if not p.is_file():
            raise ValueError(f"{k} must refer to a regular file")
        return p

    header = safe("header")
    if header.stat().st_size > 2_000_000:
        raise ValueError("header too large")
    s = header.read_text(encoding="utf-8-sig")
    if not s.splitlines() or s.splitlines()[0].strip().upper() != "ENVI":
        raise ValueError("ENVI signature")
    fields = {}
    pending = ""
    for line in s.splitlines()[1:]:
        if not pending and (not line.strip() or line.lstrip().startswith(";")):
            continue
        pending += line + "\n"
        if pending.count("{") > pending.count("}"):
            continue
        if pending.count("{") < pending.count("}"):
            raise ValueError("unbalanced header braces")
        k, sep, v = pending.partition("=")
        k = k.strip().lower()
        if not sep or not k or k in fields:
            raise ValueError("malformed or duplicate header field")
        fields[k] = v.strip()
        pending = ""
    if pending:
        raise ValueError("unterminated header field")

    def header_integer(key, lo, hi):
        value = fields[key]
        if not re.fullmatch(r"[+-]?[0-9]+", value):
            raise ValueError(f"{key} must be a decimal integer")
        return integer(int(value), lo, hi)

    w, h, b = [header_integer(k, 1, 10**7) for k in ("samples", "lines", "bands")]
    offset = header_integer("header offset", 0, 10**9)
    order = header_integer("byte order", 0, 1)
    layout = fields["interleave"].lower()
    types = {1: "B", 2: "h", 3: "i", 4: "f", 5: "d", 12: "H", 13: "I", 14: "q", 15: "Q"}
    typ = header_integer("data type", 1, 15)
    if order not in (0, 1) or layout not in ("bsq", "bil", "bip") or typ not in types:
        raise ValueError("unsupported layout/type/order")
    if fields.get("file type", "ENVI Standard").lower() != "envi standard":
        raise ValueError("unsupported file type")
    fmt = (">" if order else "<") + types[typ]
    size = struct.calcsize(fmt)
    expected = offset + w * h * b * size
    path = safe("binary")
    actual = path.stat().st_size
    probes = []
    requested = data["probes"]
    if not isinstance(requested, list) or len(requested) > 100000:
        raise ValueError("probes must be a list of at most 100000 coordinates")
    values, tolerance = _expected_probes(data, requested)
    with path.open("rb") as f:
        for index, coordinate in enumerate(requested):
            if not isinstance(coordinate, list) or len(coordinate) != 3:
                raise ValueError("probe must contain [row, column, band]")
            row, col, band = coordinate
            r = integer(row, 0, h - 1)
            c = integer(col, 0, w - 1)
            z = integer(band, 0, b - 1)
            idx = {
                "bsq": (z * h + r) * w + c,
                "bil": (r * b + z) * w + c,
                "bip": (r * w + c) * b + z,
            }[layout]
            pos = offset + idx * size
            raw = b""
            if pos + size <= actual:
                f.seek(pos)
                raw = f.read(size)
            val = struct.unpack(fmt, raw)[0] if len(raw) == size else None
            if isinstance(val, float) and not math.isfinite(val):
                val = None
            probes.append({"index": [r, c, z], "byte_offset": pos, "value": val})
            if values is not None:
                target = values[index]
                probes[-1].update(expected_value=target, matches=_matches(val, target, tolerance))
    result = report(
        actual == expected and all(p["value"] is not None for p in probes),
        {
            "expected_bytes": expected,
            "actual_bytes": actual,
            "delta_bytes": actual - expected,
            "probes": len(probes),
        },
        {"interleave": layout, "probes": probes},
    )

    if values is not None:
        misses = sum(not item["matches"] for item in probes)
        result["summary"]["probe_mismatches"] = misses
        result["ok"] = result["ok"] and misses == 0
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        if not ns.input.is_file():
            raise ValueError("input must be a regular file")
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
