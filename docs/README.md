# Rebuilding the submission

The detector and tests run from the [project root](../) with Pillow. These two optional scripts reproduce the eight-page report and submission ZIP. They require the original nine photos and their expectation sheet in `my_photos/`, which stay outside the public repository.

Run from the project root on macOS with the original inputs and the fonts listed in `build_pdfs.py`. Use Python 3.11 with Pillow 10.2.0 to reproduce the original trial environment.

```sh
python -m pip install -r requirements.txt reportlab
python run.py samples -o results/results.csv
python evaluate.py samples -o results
python benchmark.py > results/benchmark.csv
python run.py my_photos -o results/personal/results.csv
python evaluate.py my_photos -o results/personal
python docs/build_pdfs.py
python docs/package.py
```

Review the measured benchmark values and photo observations before publishing. The report includes fixed measurements from the original run. If you change the test set, update the report text, checks and photo list in the scripts.

The PDF under `output/pdf/` includes previews. The archive under `output/` contains the original photos, results and offline reviews. Keep these outputs out of version control.
