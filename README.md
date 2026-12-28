# Colour • Offline wearable backend

A single command turns a folder of photos into short, speakable colour descriptions. Aim at the object of interest. A centre-weighted vote favours the target over the background. Busy scenes get a prompt to move closer.

Run the evaluation below to generate an offline case review that compares the proposed method with a whole-frame vote and one centre pixel. The two example photographs are credited sample images. The other twelve cases are generated controls. The separate submission includes nine personal test photos. This public repository keeps those images and their embedded previews private.

## Run

Use Python 3.10+ with Pillow. Python 3.11 is a tested choice. From the extracted project directory, set up once while online.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows use `py -3.11 -m venv .venv` and `.venv\Scripts\activate` in Command Prompt, then run the same pip command.

**One command after setup, entirely offline**

```sh
python run.py samples -o results.csv
```

Replace `samples` with a path such as `"/path/to/my photos"`. The default output is `results.csv` in the current directory. On macOS or Linux, `sh run.sh samples -o results.csv` is equivalent. The launcher prefers the local virtual environment. No model weights, server, GPU, audio engine or runtime downloads are needed.

```csv
image,response,time_taken_seconds
controls/red_target.png,Red in the centre.,0.007618
photos/flower.jpg,Orange and red.,0.010979
```

The example rows come from a measured run. Times vary. The timer includes opening, decoding, sampling and text generation, excludes process startup and CSV writing, and may include first-use codec initialisation. The device can send the response string to its own speech engine.

- The scanner walks subfolders in sorted relative-path order, skips file symlinks and macOS sidecar files, and ignores unrelated extensions. Filenames are preserved as UTF-8 CSV fields. Import filenames as text when opening untrusted data in spreadsheets.
- JPEG, PNG, WebP, BMP, GIF and TIFF are recognised. Decoder support varies by Pillow build, especially AVIF. Only the first frame is read. For HEIC/HEIF, install `python -m pip install pillow-heif` at setup or export JPEG. The optional plugin was not tested.
- Corrupt or unsupported recognised files produce a retry row and a diagnostic on stderr. An empty folder produces the header and a warning. Invalid paths fail with a nonzero exit code. A completed run replaces its output CSV.
- The decode guard allows up to 64 million pixels for JPEG and 20 million for other formats. Large PNGs can still use more memory. The wearable should preferably request a small sRGB JPEG or RGB frame. Transparent inputs use a white matte. Fully transparent inputs get an error row.
- The colour answer describes appearance in this frame. Lighting, reflections and framing can change it. Do not infer object identity, safety, ripeness or signal state from colour alone.

## Verify and explore

```sh
python -m unittest discover -s tests -v
python run.py samples -o results/results.csv
python evaluate.py samples -o results
python benchmark.py > results/benchmark.csv
```

The 18 automated tests cover colour rules, orientation, mixed file types, error handling, CSV structure and the evaluation workflow. The optional `python tests/make_controls.py` rebuilds the 12 generated controls. [Photo credits and licences](samples/ATTRIBUTION.txt) travel with the samples.

| Evidence | What it measures |
| --- | --- |
| `results/results.csv` | Exact assignment schema from the batch script |
| `results/evaluation.csv` | Separate analysis run with expectations, actual speech, observations, decision reason and baselines |
| `results/review.html` | Self-contained review with overlays, filters and embedded previews. Open locally. |
| `results/benchmark.csv` | Warm latency and process peak resident memory per workload. Memory is blank outside macOS/Linux. |

**13 of 14 example cases matched** the accepted colour families or retry categories. This is a development check, not an accuracy estimate. The missed case deliberately places the red target off-axis. The accepted sets ignore light/dark qualifiers and word order. Inspect wording separately. Measurements were made on an arm64 Mac, not wearable hardware.

## Personal photo trial

Six of nine selected views matched the expected colour families or retry prompt. Four responses named the intended colours and two correctly asked for a closer view. These related photos use visual estimates and demonstrate how framing influences the result.

| Test | Result |
| --- | --- |
| Stack of clothes, pointing at pink, then a close-up | A retry was appropriate for the stack. Pointing above the centre still produced a retry. The close-up returned “Pink.” |
| Orange shirt among other clothes, then a closer view of the print | “Mostly orange.” changed to “Mostly orange, with some beige.” Beige or white was accepted for the cream lettering. |
| Grey fabric beside a seam | The centre pixel read black. The weighted vote returned “Mostly grey.” |
| Laptop sleeve beside a scarf, then a closer view of its stripes | The first view prompted a useful retry. The second gave grey and dark brown, missing narrow white stripes. |
| Small pink case on patterned bedding | The centre pixel read pink, but the wider vote included enough background to trigger a retry. |

To try your own photos, put them in `my_photos/` and run the following commands. Fill in the generated expectation sheet before the second command. The review embeds photo previews, so keep it private if the photos are private.

```sh
python evaluate.py my_photos --init
python evaluate.py my_photos -o results/personal
```

## Structure

- `run.py` handles batch input, timing and CSV output. `run.sh` is the optional shell launcher.
- `colour/engine.py` decodes the image, measures three disjoint zones and decides what to say. `colour/palette.py` maps RGB to everyday names.
- `evaluate.py` and `review.html.in` build the optional diagnostic report. `benchmark.py` times fresh worker processes. None is required by the batch command.
- `samples/expected.csv` defines the example cases.
- [Report and packaging scripts](docs/) rebuild the separate submission with its original private inputs. They are optional for running and testing the detector.
