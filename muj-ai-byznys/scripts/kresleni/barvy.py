"""Colours of a no-key picture: the frozen tokens, the allowed white-text fills and the palette of one brief."""
import json
from pathlib import Path

from obrazky_nabidka import _lum, style_of

TOK = json.loads((Path(__file__).resolve().parent.parent / "tokeny.json").read_text(encoding="utf-8"))
WHITE = "#ffffff"
ALLOWED = [c.lower() for c in TOK["rules"]["white_text_fills"]["allowed"]]
NEVER_TEXT_BG = [c.lower() for c in TOK["rules"]["white_text_fills"]["never_text_background"]]
DARK = 0.06  # lowest allowed white-text fill is 0.088; navy #2A3450 is 0.035
S = TOK["designs"]["sesit"]


def contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)))
    return (y + 0.05) / (x + 0.05)


def _near(hexc, pool):
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return min(pool, key=lambda p: sum((u - v) ** 2 for u, v in zip(rgb(hexc), rgb(p))))


def mix(a, b, t):
    """Colour a moved t of the way to b (0 = a, 1 = b)."""
    x, y = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#%02x%02x%02x" % tuple(round(u + (v - u) * t) for u, v in zip(x, y))


def paleta(b, viewer="kupujici"):
    """The person's style (or own web) colours, bent to the owner rules: a warm light canvas tinted with the style's
    accent, allowed text fills, light device frames."""
    c = style_of(b, viewer)["colors"]
    fill = _near(c["accent"], ALLOWED)
    base = c["canvas"] if _lum(c["canvas"]) >= 0.7 else S["soft"]
    canvas = mix(c["accent"], WHITE, .9) if _lum(base) > .9 else base  # a white page gets the style's warm tint
    ink = c["ink"] if contrast(c["ink"], canvas) >= 7 else S["ink"]
    return {"canvas": canvas, "surface": c["surface"] if _lum(c["surface"]) >= 0.7 else WHITE, "paper": WHITE,
            "ink": ink, "muted": c["muted"] if contrast(c["muted"], WHITE) >= 4.5 else S["muted"],
            "line": c["line"] if _lum(c["line"]) >= 0.5 else S["line"],
            "fill": fill, "accent_text": fill if contrast(fill, canvas) >= 4.5 else TOK["shared"]["accent_text"],
            "tint": mix(fill, WHITE, .88), "soft": mix(fill, WHITE, .94), "frame": "#E6EAF1", "frame2": "#D8DEE9",
            "gold": S["gold"], "wall": mix(canvas, WHITE, .35), "desk": mix(mix(c["accent"], "#D9B48F", .85), WHITE, .35),
            "desk2": mix(mix(c["accent"], "#D9B48F", .85), "#8A6A4F", .25), "skin": "#E3B48F", "skin2": "#C98F68",
            "leaf": "#5E9C6B", "leaf2": "#3F7D52"}
