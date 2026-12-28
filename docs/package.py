"""Build the reviewed Sedris submission. Keep personal images on an explicit list."""
import csv
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "output/Sedris-Colour-Submission.zip"
TRIAL_PHOTOS = (
    "01-stack.jpg", "02-pointing-pink.jpg", "03-pink-close-up.jpg",
    "04-orange-shirt.jpg", "05-shirt-print.jpg", "06-grey-fabric.jpg",
    "07-sleeve-and-scarf.jpg", "08-scarf-stripes.jpg", "09-pink-case.jpg",
)


def paths():
    yield from (
        "README.md", "requirements.txt", "run.py", "run.sh", "benchmark.py",
        "evaluate.py", "review.html.in", "output/pdf/Sedris-Colour.pdf",
        "colour/__init__.py", "colour/palette.py", "colour/engine.py",
        "tests/test_colour.py", "tests/test_evaluation.py", "tests/make_controls.py",
        "samples/ATTRIBUTION.txt", "results/benchmark.csv",
    )
    for folder, results in (("my_photos", "results/personal"), ("samples", "results")):
        sheet = f"{folder}/expected.csv"
        yield sheet
        with (ROOT / sheet).open(encoding="utf-8", newline="") as f:
            names = [row["image"] for row in csv.DictReader(f)]
        if folder == "my_photos" and tuple(names) != TRIAL_PHOTOS:
            raise ValueError("Review the personal photo list before packaging.")
        for name in names:
            path = (ROOT / folder / name).resolve()
            if not path.is_relative_to(ROOT / folder):
                raise ValueError(f"Unexpected photo path: {name}")
            yield f"{folder}/{name}"
        for filename in ("results.csv", "evaluation.csv", "review.html"):
            yield f"{results}/{filename}"


if __name__ == "__main__":
    files = sorted(paths())
    tmp = BUNDLE.with_suffix(".zip.tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(ROOT / path, "Colour/" + path)
    tmp.replace(BUNDLE)
    print(f"{len(files)} files in {BUNDLE.name}")
