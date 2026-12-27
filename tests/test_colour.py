import csv
import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageCms

from colour import analyse
from colour.engine import describe, thumbnail
from colour.palette import family
from run import COLUMNS, batch, timed


class DecisionTests(unittest.TestCase):
    def test_everyday_colours(self):
        for name, rgb in {
            "red": (211, 30, 45), "orange": (237, 134, 20), "yellow": (234, 210, 36),
            "green": (34, 130, 58), "turquoise": (42, 198, 197), "blue": (38, 65, 206),
            "purple": (130, 50, 180), "pink": (250, 175, 196), "brown": (122, 78, 38),
            "beige": (223, 207, 170), "grey": (118, 120, 124), "white": (221, 224, 226),
            "black": (42, 40, 41), "teal": (10, 125, 120), "olive green": (96, 102, 23),
        }.items():
            with self.subTest(name=name):
                self.assertEqual(family(*rgb), name)

    def test_dark_neutral_noise(self):
        self.assertEqual(family(13, 9, 26), "black")

    def test_background_does_not_trigger_quality_warning(self):
        for background in ("black", "white", "blue"):
            img = Image.new("RGB", (100, 100), background)
            ImageDraw.Draw(img).rectangle((40, 40, 59, 59), "red")
            self.assertEqual(describe(img).response, "Red in the centre.")

    def test_uniform_brightness_changes(self):
        for intensity in (65, 110, 160, 210, 250):
            img = Image.new("RGB", (60, 80), (10, intensity, 30))
            self.assertIn("green", describe(img).response.lower())

    def test_accent(self):
        img = Image.new("RGB", (100, 100), "blue")
        for x in range(0, 100, 3):
            ImageDraw.Draw(img).line((x, 0, x, 99), "yellow")
        self.assertEqual(describe(img).reason, "accent")

    def test_tiny_image(self):
        self.assertEqual(describe(Image.new("RGB", (2, 2))).reason, "small")

    def test_samples_are_repeatable_and_short(self):
        from run import images
        for path in images(Path(__file__).resolve().parents[1] / "samples"):
            with self.subTest(file=path.name):
                result = analyse(path)
                self.assertEqual(result, analyse(path))
                self.assertAlmostEqual(sum(v for _, v in result.scores), 1)
                self.assertLessEqual(len(result.response.split()), 10)


class FileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_csv_contract_fault_isolation_and_relative_paths(self):
        (self.folder / "b").mkdir()
        (self.folder / "a.jpg").write_bytes(b"broken")
        (self.folder / "notes.txt").write_text("skip")
        filename = 'rose, गुलाब.PNG'
        Image.new("RGB", (60, 120), "red").save(self.folder / "b" / filename)
        output = self.folder / "out" / "results.csv"
        with redirect_stderr(io.StringIO()), patch("socket.socket", side_effect=AssertionError):
            self.assertEqual(batch(self.folder, output), (2, 1))
        with output.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))
        self.assertEqual(tuple(rows[0]), COLUMNS)
        self.assertEqual(rows[1][0], "a.jpg")
        self.assertIn("try again", rows[1][1])
        self.assertEqual(rows[2][:2], [f"b/{filename}", "Red."])
        self.assertTrue(all(float(row[2]) >= 0 for row in rows[1:]))

    def test_empty_directory(self):
        output = self.folder / "out.csv"
        self.assertEqual(batch(self.folder, output), (0, 0))
        self.assertEqual(output.read_text().strip(), ",".join(COLUMNS))

    def test_missing_folder_does_not_replace_results(self):
        out = self.folder / "previous.csv"
        out.write_text("previous")
        with self.assertRaises(ValueError):
            batch(self.folder / "missing", out)
        self.assertEqual(out.read_text(), "previous")

    def test_invalid_output_protects_source(self):
        with self.assertRaises(ValueError):
            batch(self.folder, self.folder / "photo.jpg")

    def test_transparent_input(self):
        path = self.folder / "alpha.png"
        img = Image.new("RGBA", (70, 70), (0, 0, 0, 0))
        img.save(path)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(timed(path)[0].reason, "error")
        ImageDraw.Draw(img).rectangle((21, 21, 49, 49), "green")
        img.save(path)
        self.assertIn("green", analyse(path).response.lower())

    def test_exif_and_jpeg_reduction(self):
        path = self.folder / "phone.jpg"
        img = Image.new("RGB", (4032, 3024), "#143080")
        exif = Image.Exif()
        exif[274] = 6
        img.save(path, exif=exif)
        self.assertEqual(thumbnail(path).size, (84, 112))
        self.assertIn("blue", analyse(path).response.lower())

    def test_embedded_rgb_profile(self):
        path = self.folder / "tagged.png"
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
        Image.new("RGB", (120, 80), (220, 16, 18)).save(path, icc_profile=profile.tobytes())
        self.assertEqual(analyse(path).response, "Red.")

    def test_grayscale_palette_and_cmyk(self):
        for mode, ext in (("L", "png"), ("P", "gif"), ("CMYK", "jpg")):
            path = self.folder / f"sample.{ext}"
            Image.new("RGB", (80, 80), "#888888").convert(mode).save(path)
            self.assertIn("grey", analyse(path).response.lower())
