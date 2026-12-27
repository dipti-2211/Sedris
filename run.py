"""Batch entry point. Example: python run.py samples -o results.csv"""
import argparse
import csv
import os
import sys
import tempfile
from pathlib import Path
from time import perf_counter

from colour import Reading, analyse

SUFFIXES = {".jpg", ".jpeg", ".jfif", ".png", ".webp", ".tif", ".tiff",
            ".bmp", ".gif", ".heic", ".heif", ".avif"}
COLUMNS = ("image", "response", "time_taken_seconds")


def images(folder: Path):
    if not folder.is_dir():
        raise ValueError(f"Expected an image directory: {folder}")
    files = (p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()
             and p.suffix.lower() in SUFFIXES and not p.name.startswith("._"))
    return sorted(files, key=lambda p: p.relative_to(folder).as_posix())


def timed(path: Path) -> tuple[Reading, float]:
    start = perf_counter()
    try:
        reading = analyse(path)
    except Exception as exc:  # Isolate decoder/plugin failures to one row.
        print(f"Skipped {path}: {exc}", file=sys.stderr)
        reading = Reading("I couldn't read that image. Please try again.", "error")
    return reading, perf_counter() - start


def batch(folder: Path, output: Path) -> tuple[int, int]:
    if output.suffix.lower() != ".csv":
        raise ValueError("Choose a .csv output file.")
    files = images(folder)
    output.parent.mkdir(parents=True, exist_ok=True)
    errors = 0
    # Replace only after a successful write. An interruption preserves the old CSV.
    tmp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                      dir=output.parent, delete=False)
    try:
        with tmp:
            writer = csv.writer(tmp)
            writer.writerow(COLUMNS)
            for path in files:
                reading, seconds = timed(path)
                errors += reading.reason == "error"
                writer.writerow((path.relative_to(folder).as_posix(),
                                 reading.response, f"{seconds:.6f}"))
        os.replace(tmp.name, output)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return len(files), errors


def main():
    parser = argparse.ArgumentParser(description="Describe colours in a folder, offline.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("results.csv"))
    args = parser.parse_args()
    try:
        count, errors = batch(args.folder, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"{count} images, {errors} unreadable. Wrote {args.output}")
    if not count:
        print("No supported images found. CSV contains only the header.", file=sys.stderr)


if __name__ == "__main__":
    main()
