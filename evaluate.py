"""Build an offline inspection report. Kept separate from the wearable path."""
import argparse
import base64
import csv
import io
from collections import Counter
from html import escape
from pathlib import Path
from string import Template

from colour.engine import Reading, ZONES, thumbnail
from colour.palette import family
from run import images, timed

FIELDS = ("image", "scenario", "expected", "accept", "observation")
OUT = ("image", "scenario", "expected", "response", "verdict", "observation",
       "time_taken_seconds", "reason", "frame_mode", "centre_pixel", "decision")
PROMPTS = {"low_light", "clipped", "mixed", "small", "error"}


def decision(reading: Reading) -> str:
    """The benchmark compares colour families or prompt type, ignoring shades."""
    if reading.reason in PROMPTS:
        return reading.reason
    if reading.reason == "centre":
        return reading.core[0][0]
    count = 2 if reading.reason in {"pair", "accent"} else 1
    return "+".join(sorted(k for k, _ in reading.scores[:count]))


def verdict(accept: str, actual: str) -> str:
    if not accept.strip():
        return "Unscored"
    allowed = {"+".join(sorted(v.strip().lower() for v in group.split("+")))
               for group in accept.split("|")}
    return "Match" if actual in allowed else "Review"


def make_template(folder, target):
    paths = images(folder)
    if not paths:
        raise ValueError("Add photos first, then initialise the sheet.")
    with target.open("x", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for path in paths:
            writer.writerow([path.relative_to(folder).as_posix(), "", "", "", ""])


def load_cases(folder: Path, sheet: Path):
    with sheet.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError(f"Expected columns: {', '.join(FIELDS)}")
        cases = {}
        for row in reader:
            name = row["image"]
            if not name or name in cases or None in row or None in row.values():
                raise ValueError(f"Invalid or duplicate case on line {reader.line_num}")
            cases[name] = row
    files = {p.relative_to(folder).as_posix(): p for p in images(folder)}
    if not files or cases.keys() != files.keys():
        raise ValueError(f"Check photo list. Unlisted: {sorted(files.keys() - cases.keys())}. "
                         f"Missing: {sorted(cases.keys() - files.keys())}.")
    return [(files[name], case) for name, case in cases.items()]


def baselines(path):
    img = thumbnail(path)
    w, h = img.size
    counts = Counter(family(*img.getpixel((x, y))) for x in range(w) for y in range(h))
    return counts.most_common(1)[0][0], family(*img.getpixel((w // 2, h // 2)))


def picture(path):
    img = thumbnail(path, 660)
    data = io.BytesIO()
    img.save(data, format="JPEG", quality=86)
    url = "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode()
    side = min(img.size)
    regions = "".join(f'<rect x="{(img.width-side*z)/2}" y="{(img.height-side*z)/2}" '
                      f'width="{side*z}" height="{side*z}"/>' for z in ZONES)
    return url, f'<svg aria-hidden="true" viewBox="0 0 {img.width} {img.height}">{regions}</svg>'


def panel(index, row, result, url, overlay):
    fields = {k: escape(v) for k, v in row.items()}
    name = fields["image"]
    scenario = fields["scenario"] or name
    status = fields["verdict"]
    note = fields["observation"] or "No observation recorded."
    nav = f'''<button type="button" data-index="{index}" data-status="{status}">
      <img alt="" src="{url}"><span>{scenario}<small>{status}</small></span></button>'''
    bars = "".join(f'<li><span>{escape(label)}</span><meter min="0" max="1" value="{value}"></meter>'
                   f'<b>{100*value:.0f}%</b></li>' for label, value in result.scores[:4])
    body = f'''<article aria-label="{scenario}">
      <div class="meta"><span>CASE {index+1:02d} &nbsp; / &nbsp; {name}</span>
      <span>{float(row["time_taken_seconds"])*1000:.1f} ms</span></div>
      <h2>{scenario}</h2>
      <div class="pair">
        <div class="stage"><figure><img src="{url}" alt="{scenario}">{overlay}</figure></div>
        <section><h3>Spoken response</h3><blockquote>“{fields["response"]}”</blockquote>
        <h3>Expected</h3><p>{fields["expected"] or "Unspecified"}</p>
        <strong class="{status}">{status}</strong></section>
      </div>
      <div class="insight"><h3>Observation</h3><p>{note}</p></div>
      <div class="pair evidence">
        <div><h3>Weighted support</h3><ul>{bars}</ul>
        <small>Up to four families. Shares indicate spatial support, not accuracy.</small></div>
        <div><h3>Compare methods</h3><dl>
        <dt>Whole frame</dt><dd>{fields["frame_mode"]}</dd>
        <dt>Centre pixel</dt><dd>{fields["centre_pixel"]}</dd>
        <dt>Decision rule</dt><dd>{fields["reason"].replace("_"," ")}</dd>
        </dl></div>
      </div>
    </article>'''
    return nav, body


def evaluate(folder, sheet, out):
    cases = load_cases(folder, sheet)
    out.mkdir(parents=True, exist_ok=True)
    if sheet.resolve() in {(out / f).resolve() for f in ("evaluation.csv", "review.html")}:
        raise ValueError("Keep the expectation sheet separate from the outputs.")
    rows, nav, panels = [], [], []
    for i, (path, case) in enumerate(cases):
        reading, seconds = timed(path)
        key = decision(reading)
        mode = pixel = "unavailable"
        url = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E"
        overlay = ""
        if reading.reason != "error":
            mode, pixel = baselines(path)
            url, overlay = picture(path)
        row = dict(case, response=reading.response, verdict=verdict(case["accept"], key),
                   time_taken_seconds=f"{seconds:.6f}", reason=reading.reason,
                   frame_mode=mode, centre_pixel=pixel, decision=key)
        button, article = panel(i, row, reading, url, overlay)
        nav.append(button)
        panels.append(article)
        rows.append(row)
    with (out / "evaluation.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=OUT, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    template = Template(Path(__file__).with_name("review.html.in").read_text(encoding="utf-8"))
    counts = Counter(r["verdict"] for r in rows)
    html = template.substitute(nav="".join(nav), panels="".join(panels), total=len(rows),
                               matches=counts["Match"], misses=counts["Review"])
    (out / "review.html").write_text(html, encoding="utf-8")
    print(f"{dict(counts)}. Open {out / 'review.html'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sheet", type=Path, help="Defaults to FOLDER/expected.csv")
    parser.add_argument("--init", action="store_true", help="Create a blank sheet without predicting")
    parser.add_argument("-o", "--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    sheet = args.sheet or args.folder / "expected.csv"
    try:
        if args.init:
            make_template(args.folder, sheet)
            print(f"Fill in {sheet} before evaluating.")
        else:
            evaluate(args.folder, sheet, args.out)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
