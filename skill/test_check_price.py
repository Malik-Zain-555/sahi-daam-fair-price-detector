"""Run from the repo root:  python -m unittest skill/test_check_price.py"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "islamabad-fair-price" / "scripts"))
import check_price as cp  # noqa: E402

MODEL = cp.load_model()


class Tests(unittest.TestCase):
    def test_area_units(self):
        for text, marla in [("10 marla", 10), ("1 Kanal", 20), ("1 kanal 5 marla", 25),
                            ("500 sq yd", 20), ("2,250 sqft", 10), ("356 sq. yards", 14.24)]:
            self.assertAlmostEqual(cp.parse_area(text), marla, msg=text)

    def test_price_units(self):
        for text, lakh in [("5.5 crore", 550), ("550 lakh", 550), ("1 crore 25 lacs", 125),
                           ("PKR 55,000,000", 550), ("1 arab", 10000), ("Rs. 3 cr", 300)]:
            self.assertAlmostEqual(cp.parse_price(text), lakh, msg=text)

    def test_unclear_input_is_rejected(self):
        for bad in ("10", "", "-5 marla", "ten marla", "0 marla", "5-10 marla"):
            with self.assertRaises(cp.InputError, msg=bad):
                cp.parse_area(bad)
        for bad in ("550", "-5 crore", "call", "0 crore"):
            with self.assertRaises(cp.InputError, msg=bad):
                cp.parse_price(bad)

    def test_locations(self):
        for text, want in [("F-7/2", "F-7"), ("f7", "F-7"), ("Sector G 13, Islamabad", "G-13"),
                           ("G-13/2, G-13", "G-13"), ("DHA Phase 2", "DHA Defence Phase 2"),
                           ("bahria enclave", "Bahria Enclave"), ("B-17", "B-17"), ("D-12/1", "D-12"),
                           ("Rawalpindi Housing Society", MODEL["aliases"]["rawalpindi housing society"])]:
            self.assertEqual(cp.match_location(MODEL, text), want, msg=text)
        for bad in ("Gulshan-e-Iqbal, Karachi", "Gulberg, Lahore", "DHA Phase 5 Lahore",
                    "Bahria Town Rawalpindi", "Lahore", "Islamabad", ""):
            with self.assertRaises(cp.InputError, msg=bad):
                cp.match_location(MODEL, bad)

    def test_verdicts(self):
        est = cp.check(MODEL, "G-13", "10 marla", 5, 5)["estimate_lakh"]
        for factor, verdict in [(1, "Fair"), (1.3, "Overpriced"), (0.7, "Underpriced"), (0.3, "Suspicious")]:
            got = cp.check(MODEL, "G-13", "10 marla", 5, 5, f"{est * factor} lakh")
            self.assertEqual(got["verdict"], verdict)

    def test_csv_keeps_bad_rows(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.csv"
            with open(path, "w", newline="") as f:
                csv.writer(f).writerows([["Location", "Area", "Beds", "Baths", "Price"],
                                         ["F-10", "1 kanal", 6, 6, "14 crore"],
                                         ["Lahore", "1 kanal", 6, 6, "14 crore"]])
            good, bad = cp.check_csv(MODEL, path)
        self.assertIn("verdict", good)
        self.assertIn("error", bad)


if __name__ == "__main__":
    unittest.main()
