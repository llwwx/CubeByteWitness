import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cubebytewitness import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "cubebytewitness",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "cubebytewitness", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_physical_offset(self):
        self.assertEqual(
            analyze(GOOD, ROOT)["details"]["probes"],
            [
                {"index": [0, 1, 0], "byte_offset": 8, "value": 2},
                {"index": [1, 1, 1], "byte_offset": 18, "value": 14},
            ],
        )

    def test_short(self):
        self.assertEqual(analyze(BAD, ROOT)["summary"]["delta_bytes"], -2)

    def test_interleaves(self):
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for layout, values in [
                ("bsq", [1, 2, 3, 4, 11, 12, 13, 14]),
                ("bil", [1, 2, 11, 12, 3, 4, 13, 14]),
            ]:
                (p / "cube.hdr").write_text(
                    (ROOT / "cube.hdr")
                    .read_text()
                    .replace("bip", layout)
                    .replace("byte order = 1", "byte order = 0")
                )
                (p / "cube.raw").write_bytes(b"ABCD" + struct.pack("<8h", *values))
                self.assertEqual(
                    [x["value"] for x in analyze(GOOD, p)["details"]["probes"]], [2, 14]
                )

    def test_reject_malformed_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "cube.raw").write_bytes((ROOT / "cube.raw").read_bytes())
            header = (ROOT / "cube.hdr").read_text(encoding="utf-8")
            for change in [
                header.replace("samples = 2", "samples = 0_2"),
                header + "\nextra = value}\n",
                header + "\n= missing key\n",
            ]:
                (p / "cube.hdr").write_text(change, encoding="utf-8")
                with self.assertRaises(ValueError):
                    analyze(GOOD, p)

    def test_paths_and_coordinates_fail_without_reading_nonregular_files(self):
        import os
        import shutil

        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            shutil.copyfile(ROOT / "cube.hdr", p / "cube.hdr")
            shutil.copyfile(ROOT / "cube.raw", p / "cube.raw")
            (p / "directory").mkdir()
            for path in [str(p / "cube.raw"), "directory"]:
                with self.assertRaises(ValueError):
                    analyze(dict(GOOD, binary=path), p)
            for probes in ["000", {"0": [0, 0, 0]}, [[0, 0]], ["000"]]:
                with self.assertRaises(ValueError):
                    analyze(dict(GOOD, probes=probes), p)
            if hasattr(os, "mkfifo"):
                os.mkfifo(p / "fifo")
                with self.assertRaisesRegex(ValueError, "regular file"):
                    analyze(dict(GOOD, binary="fifo"), p)
