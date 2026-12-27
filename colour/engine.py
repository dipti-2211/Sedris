"""Small, deterministic spatial colour estimator. No model or network calls."""
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from .palette import NEUTRALS, family, shade

SIDE = 112
ZONES = (0.16, 0.42, 0.80)  # Squares as fractions of the shorter side
WEIGHTS = (0.50, 0.35, 0.15)


@dataclass(frozen=True)
class Reading:
    response: str
    reason: str
    # Diagnostic evidence only. These shares are not probabilities of correctness.
    scores: tuple[tuple[str, float], ...] = ()
    core: tuple[tuple[str, float], ...] = ()


def thumbnail(path: Path, size: int = SIDE) -> Image.Image:
    """Reduce JPEG during decode. Keep other full-resolution decodes bounded."""
    if path.suffix.lower() in {".heic", ".heif"}:
        try:
            from pillow_heif import register_heif_opener
        except ImportError as exc:
            raise ValueError("HEIC needs pillow-heif or a JPEG export") from exc
        register_heif_opener()
    with Image.open(path) as src:
        limit = 64_000_000 if src.format == "JPEG" else 20_000_000
        if src.width * src.height > limit:
            raise ValueError("Image exceeds the decode limit")
        src.draft("RGB", (size, size))
        src.thumbnail((size, size), Image.Resampling.BOX)
        img = ImageOps.exif_transpose(src)
        profile = src.info.get("icc_profile")
    if "A" in img.getbands() or "transparency" in img.info:
        rgba = img.convert("RGBA")
        if rgba.getchannel("A").getbbox() is None:
            raise ValueError("Empty transparent image")
        img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), rgba)
    rgb = img.convert("RGB")
    if profile and len(profile) < 2_000_000:
        try:
            return ImageCms.profileToProfile(rgb, BytesIO(profile), ImageCms.createProfile("sRGB"))
        except (ImageCms.PyCMSError, OSError, ValueError):
            pass  # Missing or unusable RGB profile: assume sRGB.
    return rgb


def shares(counts: Counter) -> dict[str, float]:
    total = sum(counts.values())
    return {key: value / total for key, value in counts.most_common()}


def measure(image: Image.Image):
    """Measure three disjoint regions so the centre is not counted twice."""
    w, h = image.size
    half = min(w, h) / 2
    inner, middle, outer = [half * f for f in ZONES]
    rings = [Counter(), Counter(), Counter()]
    brightness, saturation = Counter(), Counter()
    pixels = image.load()
    dark = clipped = total = 0
    for y in range(h):
        dy = abs(y + 0.5 - h / 2)
        if dy > outer:
            continue
        for x in range(w):
            distance = max(dy, abs(x + 0.5 - w / 2))
            if distance > outer:
                continue
            ring = 0 if distance <= inner else 1 if distance <= middle else 2
            rgb = pixels[x, y]
            name = family(*rgb)
            rings[ring][name] += 1
            high, low = max(rgb), min(rgb)
            brightness[name] += high
            saturation[name] += (high - low) / max(1, high)
            dark += high <= 20
            clipped += low >= 250
            total += 1
    counts = sum(rings, Counter())
    labels = {n: shade(n, brightness[n] / k, saturation[n] / k) for n, k in counts.items()}
    return [shares(r) for r in rings], labels, dark / total, clipped / total


def describe(image: Image.Image) -> Reading:
    """Choose the shortest useful phrase given the central evidence."""
    if min(image.size) < 16:
        return Reading("Too little detail. Try a closer photo.", "small")
    rings, labels, dark, clipped = measure(image)
    core, middle, outer = rings
    weighted = Counter()
    for weight, ring in zip(WEIGHTS, rings):
        for name, fraction in ring.items():
            weighted[name] += weight * fraction
    ranking = weighted.most_common()
    first, share = ranking[0]
    second, runner = ranking[1] if len(ranking) > 1 else ("", 0)
    central = next(iter(core))

    def result(text: str, why: str) -> Reading:
        return Reading(text, why, tuple(ranking), tuple(core.items()))

    if dark >= 0.85 and core.get('black', 0) >= 0.75:
        return result("It looks black. Try more light to check.", "low_light")
    if clipped >= 0.94 and core.get('white', 0) >= 0.75:
        return result("It looks white. Glare may hide the colour.", "clipped")

    # A small, centred item can be outvoted even with spatial weighting.
    if core[central] >= 0.78 and outer.get(central, 0) < 0.30:
        return result(f"{labels[central].capitalize()} in the centre.", "centre")
    if share < 0.38 or (len(ranking) > 2 and ranking[2][1] >= 0.19):
        return result("Several colours. Move closer to one item.", "mixed")

    main = labels[first].capitalize()
    if runner >= 0.23 and core.get(second, 0) >= 0.12:
        # A neutral gradient often comes from shade across a single surface.
        if {first, second} <= NEUTRALS and "grey" in (first, second):
            return result(f"Mostly {labels[first]}.", "neutral")
        if share - runner <= 0.15:
            return result(f"{main} and {labels[second]}.", "pair")
        return result(f"Mostly {labels[first]}, with some {labels[second]}.", "accent")
    if share >= 0.85:
        return result(main + ".", "single")
    if core.get(first, 0) < 0.30:
        return result("Several colours. Move closer to one item.", "mixed")
    return result(f"Mostly {labels[first]}.", "dominant")


def analyse(path: str | Path) -> Reading:
    """Public one-image API. Callers handle decode failures."""
    return describe(thumbnail(Path(path)))
