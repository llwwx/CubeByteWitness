"""Regressions for known samples."""

import json
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cubebytewitness import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="known_samples"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class KnownSamplesTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("known_samples.report"))
        self.assertEqual(data, example())

    def test_right_size_wrong_value_and_inclusive_tolerance(self):
        result = analyze(example(), ROOT)
        self.assertEqual(result["summary"]["delta_bytes"], 0)
        self.assertEqual(result["summary"]["probe_mismatches"], 1)
        self.assertTrue(analyze(dict(example(), absolute_tolerance=1), ROOT)["ok"])

    def test_uint64_last_bit_is_not_lost(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "cube.hdr").write_text(
                "ENVI\nsamples=1\nlines=1\nbands=1\nheader offset=0\nbyte order=0\ninterleave=bsq\ndata type=15\n",
                encoding="utf8",
            )
            target = 2**63 + 1
            (root / "cube.raw").write_bytes(struct.pack("<Q", target))
            data = dict(example(), probes=[[0, 0, 0]], expected_values=[target])
            self.assertTrue(analyze(data, root)["ok"])
            self.assertFalse(analyze(dict(data, expected_values=[target - 1]), root)["ok"])
            self.assertFalse(
                analyze(dict(data, expected_values=[float(target)], absolute_tolerance=0.5), root)[
                    "ok"
                ]
            )

    def test_truncated_probe_never_matches(self):
        got = analyze(dict(example("flagged"), expected_values=[0], absolute_tolerance=1e12), ROOT)
        self.assertEqual(got["summary"]["probe_mismatches"], 1)
        self.assertIsNone(got["details"]["probes"][0]["value"])

    def test_invalid_expectations(self):
        for bad in [[], [2], [2, False], [None, 13], [2, float("nan")]]:
            with self.assertRaises(ValueError):
                analyze(dict(example(), expected_values=bad), ROOT)
        with self.assertRaises(ValueError):
            analyze(dict(example(), absolute_tolerance=-1), ROOT)
        with self.assertRaises(ValueError):
            analyze(dict(example("clean"), absolute_tolerance=1), ROOT)
