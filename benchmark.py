"""Measure warm inference, with a separate process for each workload."""
import csv
import json
import math
import platform
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import PIL
from PIL import Image

from colour import analyse
from run import images

ROOT = Path(__file__).resolve().parent


def measure(folder, rounds):
    files = images(folder)
    for path in files:
        analyse(path)
    from time import perf_counter
    times = []
    for _ in range(rounds):
        for path in files:
            start = perf_counter()
            analyse(path)
            times.append((perf_counter() - start) * 1000)
    rss = ""
    if sys.platform in {"darwin", "linux"}:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss = round(peak / (1048576 if sys.platform == "darwin" else 1024), 1)
    return [len(times), round(statistics.median(times), 2),
            round(sorted(times)[math.ceil(.95 * len(times)) - 1], 2), rss]


def main():
    writer = csv.writer(sys.stdout)
    writer.writerow(["workload", "calls", "median_ms", "p95_ms", "peak_rss_mib",
                     "platform", "architecture", "python", "pillow"])
    with tempfile.TemporaryDirectory() as tmp:
        # Create a deterministic 12 MP camera-sized test without storing a huge fixture.
        # Fixture generation stays outside the measured processes.
        large = Image.new("RGB", (4000, 3000))
        with Image.open(ROOT / "samples/photos/flower.jpg") as tile:
            for x in range(0, 4000, tile.width):
                for y in range(0, 3000, tile.height):
                    large.paste(tile, (x, y))
        jobs = [("samples", ROOT / "samples", 10)]
        for ext in ("jpg", "png"):
            folder = Path(tmp) / ext
            folder.mkdir()
            large.save(folder / f"tiles.{ext}", quality=90)
            jobs.append((f"12MP {ext}", folder, 20))
        large.close()
        for name, folder, rounds in jobs:
            args = [sys.executable, __file__, str(folder), str(rounds)]
            values = json.loads(subprocess.check_output(args))
            writer.writerow([name, *values, platform.system(), platform.machine(),
                             platform.python_version(), PIL.__version__])


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(measure(Path(sys.argv[1]), int(sys.argv[2]))))
    else:
        main()
