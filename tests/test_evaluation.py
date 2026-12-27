import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image

from evaluate import decision, evaluate, load_cases, make_template, verdict
from colour import analyse


class ReviewTests(unittest.TestCase):
    def test_sample_regression_including_known_limitation(self):
        folder = Path(__file__).resolve().parents[1] / "samples"
        cases = load_cases(folder, folder / "expected.csv")
        self.assertEqual(len(cases), 14)
        misses = [p.name for p, row in cases
                  if verdict(row["accept"], decision(analyse(p))) != "Match"]
        self.assertEqual(misses, ["off_axis.png"])

    def test_matching_rules(self):
        self.assertEqual(verdict("orange|red+orange", "orange+red"), "Match")
        self.assertEqual(verdict("red", "red+white"), "Review")
        self.assertEqual(verdict("", "blue"), "Unscored")

    def test_new_photo_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            Image.new("RGB", (44, 44), "blue").save(folder / "b.jpg")
            sheet = folder / "expected.csv"
            make_template(folder, sheet)
            with self.assertRaises(FileExistsError):
                make_template(folder, sheet)
            with sheet.open(newline="") as f:
                rows = list(csv.reader(f))
            rows[1][1:] = ["Blue mug", "Blue.", "blue", "<example>"]
            with sheet.open("w", newline="") as f:
                csv.writer(f).writerows(rows)
            with redirect_stdout(io.StringIO()):
                evaluate(folder, sheet, folder)
            html = (folder / "review.html").read_text()
            self.assertIn("&lt;example&gt;", html)
            self.assertIn('data-status="Match"', html)
            self.assertIn("data:image/jpeg;base64,", html)
            (folder / "b.jpg").unlink()
            with self.assertRaises(ValueError):
                load_cases(folder, sheet)
