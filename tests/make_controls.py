"""Generate repeatable test inputs. These are diagrams, never camera evidence."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "samples" / "controls"


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    # Size is divisible by the analysis side so band positions are reproducible.
    size = 448
    for key, colour in {
        "navy": "#163168", "black_fabric": "#26262a", "low_light": "#05070b",
        "glare": "#fffefd", "cream": "#ecd9ac", "white": "#e9eaed",
    }.items():
        Image.new("RGB", (size, size), colour).save(OUT / f"{key}.png")

    for key, shift in [("red_target", 0), ("off_axis", 115)]:
        img = Image.new("RGB", (size, size), "#2563b4")
        pen = ImageDraw.Draw(img)
        pen.ellipse((172 + shift, 172, 276 + shift, 276), fill="#d41c31")
        img.save(OUT / f"{key}.png")

    for key, colours in {
        "two_tone": ("#28282a", "#f2f1ef"),
        "stripes": ("#1764ba", "#f5f3ee"),
        "busy": ("#be1e27", "#228836", "#285dc8", "#efb328"),
    }.items():
        img = Image.new("RGB", (size, size))
        pen = ImageDraw.Draw(img)
        width = 224 if key == "two_tone" else 28
        for i in range(size // width):
            pen.rectangle((i * width, 0, (i + 1) * width - 1, size - 1),
                          fill=colours[i % len(colours)])
        img.save(OUT / f"{key}.png")

    # A white specular highlight on a green surface.
    img = Image.new("RGB", (size, size), "#30804a")
    ImageDraw.Draw(img).ellipse((214, 214, 234, 234), fill="white")
    img.save(OUT / "reflection.png")


if __name__ == "__main__":
    generate()
