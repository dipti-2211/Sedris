"""Broad everyday colour names for 8-bit sRGB samples."""
from colorsys import rgb_to_hsv
from functools import lru_cache

NEUTRALS = {"black", "grey", "white"}


@lru_cache(maxsize=4096)
def family(r: int, g: int, b: int) -> str:
    """Use absolute spread near black, relative spread elsewhere."""
    high, low = max(r, g, b), min(r, g, b)
    spread = high - low
    if high <= 32 or (high <= 54 and spread <= 13):
        return "black"
    if spread <= max(12, high * 0.105):
        return "white" if low >= 199 else "grey"

    hue, saturation, _ = rgb_to_hsv(r, g, b)
    hue *= 360
    # Orange and red are particularly dependent on brightness and saturation.
    if hue < 14 or hue >= 345:
        if high >= 170 and saturation < 0.59:
            return "pink"
        if 7 <= hue < 14 and high < 161 and saturation < 0.78:
            return "brown"
        return "red"
    if hue < 48:
        if high >= 173 and saturation < 0.36:
            return "beige"
        if high < 175 or (high < 201 and saturation < 0.51):
            return "brown"
        return "orange" if hue < 42 else "yellow"
    if hue < 70:
        return "yellow" if high >= 145 else "olive green"
    if hue < 166:
        return "green"
    if hue < 193:
        return "turquoise" if high >= 178 else "teal"
    if hue < 255:
        return "blue"
    if hue < 313:
        return "purple"
    return "pink" if high >= 146 else "purple"


def shade(name: str, brightness: float, saturation: float) -> str:
    """Add a useful qualifier only when the evidence is clear."""
    if name in {"blue", "green", "red", "purple", "brown", "grey", "pink"}:
        if brightness < (88 if name == "grey" else 124):
            return "dark " + name
        if brightness >= 191 and saturation < 0.43:
            return "light " + name
    return name
