"""The colour door of every picture: the palette by priority, the report-colour filter and the white-text fill.

paleta_pro(brand, hex_hint, seed_text) -> 6 roles: brand → hint (if mimo_report) → nearest catalogue style passing
mimo_report → a stable hue from seed_text. paleta(b) bends them into a drawing palette. ok_style(name) = a catalogue
style without a report colour; nearest_style(hex, styles) = the one of `styles` with the nearest accent. Invariants: without a brand
no colour of the report (teal family, #006BFF blue); a white-text fill keeps its hue at ≥4.5:1 and is never darker
than DARK (no black or navy surface); the canvas stays light unless the person's own brand is dark, then it is the
brand's own canvas, near-black too (platno lowers the floor to it). Text on the canvas takes `text`, `text_muted`,
`text_accent` (light on a dark scene, ≥4.5:1); text on cards and screens keeps `ink`, `muted`, `accent_text`.
"""
import colorsys, hashlib, json
from pathlib import Path

from obrazky_nabidka import STYLES, _lum, brand_of
from znacka import DARK_CANVAS

TOK = json.loads((Path(__file__).resolve().parent.parent / "tokeny.json").read_text(encoding="utf-8"))
WHITE = "#ffffff"
NEVER_TEXT_BG = [c.lower() for c in TOK["rules"]["white_text_fills"]["never_text_background"]]
DARK = 0.06  # navy #2A3450 is 0.035: no surface that dark
S = TOK["designs"]["sesit"]
REPORT = ((160, 192, 0.15, 0.0, 1.0), (200, 235, 0.5, 0.25, 0.72))  # hue from-to, min saturation, lightness from-to (HLS)


def contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)))
    return (y + 0.05) / (x + 0.05)


def mix(a, b, t):
    """Colour a moved t of the way to b (0 = a, 1 = b)."""
    x, y = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#%02x%02x%02x" % tuple(round(u + (v - u) * t) for u, v in zip(x, y))


def _hls(c):
    h, l, s = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return h * 360, l, s


def _hex(h, l, s):
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h / 360 % 1, l, s))


def mimo_report(hexc):
    """False for the report's colours: the teal family (#0d9488 … #F0FAF9, tints too) and blues near #006BFF."""
    h, l, s = _hls(hexc)
    return not any(a <= h <= z and s >= smin and lo <= l <= hi for a, z, smin, lo, hi in REPORT)


def _window(c, lo, hi):
    """Same hue and saturation, lightness moved until lo ≤ luminance ≤ hi (bisection on HLS lightness)."""
    if lo <= _lum(c) <= hi:
        return c.lower()
    h, l, s = _hls(c)
    down = _lum(c) > hi
    a, z = (0.0, l) if down else (l, 1.0)
    for _ in range(40):
        m = (a + z) / 2
        a, z = (a, m) if (_lum(_hex(h, m, s)) > hi if down else _lum(_hex(h, m, s)) >= lo) else (m, z)
    return _hex(h, a if down else z, s)


def white_fill(c):
    """The colour white text can stand on: same hue, ≥4.5:1, never below DARK."""
    return _window(c, DARK + 0.002, 1.05 / 4.5 - 0.05 - 0.002)


def _ok(acc):
    return mimo_report(acc) and mimo_report(white_fill(acc))  # a navy lifted to DARK may land on the report blue


def _from_accent(acc):
    h, _, s = _hls(acc)
    return {"canvas": _hex(h, .96, min(s, .5)).upper(), "surface": "#FFFFFF", "ink": _hex(h, .14, min(s, .45)).upper(),
            "muted": _hex(h, .34, min(s, .16)).upper(), "line": _hex(h, .87, min(s, .22)).upper(), "accent": acc.upper()}


def _seed_hue(text):
    n = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) % 300
    for a, z, *_ in REPORT:  # walk the hue circle with the report bands cut out
        n += (z - a + 1) if n >= a else 0
    return n % 360


def ok_style(name):
    return name in STYLES and all(map(mimo_report, STYLES[name]["colors"].values()))


def nearest_style(hexc, styles):
    """The style of `styles` whose accent is nearest to hexc (RGB distance; a tie keeps the first)."""
    rgb = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]  # noqa: E731
    return min(styles, key=lambda k: sum((u - v) ** 2 for u, v in zip(rgb(STYLES[k]["colors"]["accent"]), rgb(hexc))))


def paleta_pro(brand=None, hex_hint=None, seed_text=""):
    """The 6 colour roles of one picture: the brand as is, else never a report colour."""
    if brand:
        return brand["colors"]
    if hex_hint and _ok(hex_hint):
        return _from_accent(hex_hint)
    if hex_hint:
        ok = [k for k, st in STYLES.items() if _ok(st["colors"]["accent"])]
        return _from_accent(STYLES[nearest_style(hex_hint, ok)]["colors"]["accent"])
    return _from_accent(_hex(_seed_hue(seed_text or ""), .45, .65))


def na_platne(c, canvas):
    """(text, text_muted, text_accent) on the canvas of a dark scene: the brand's own when they read, else lifted."""
    def svetla(f, k):
        while contrast(f, canvas) < k:
            f = mix(f, WHITE, .1)
        return f
    return svetla(c["ink"], 7), svetla(c["muted"], 4.5), svetla(c["accent"], 4.5)


def paleta(b, viewer="kupujici", tma_ok=False):
    """Drawing palette of a brief: its brand, else its plan colour `barva`, else its style's accent (report colours swapped),
    bent to the rules: a white-text fill in the accent's hue, light device frames and cards with dark text; the canvas is
    light and tinted with the accent. tma_ok = the caller writes canvas text in the `text*` roles: a dark brand (canvas
    under znacka.DARK_CANVAS) then keeps its own dark scene with its glow (`tma`)."""
    br = brand_of(b)
    seed = (b.get("offer") or {}).get("name") or b.get("industry") or ""
    c = paleta_pro(br, b.get("barva") or (STYLES[b["style"]]["colors"]["accent"] if b.get("style") in STYLES else None), seed)
    fill = white_fill(c["accent"])
    tma = tma_ok and bool(br) and _lum(c["canvas"]) < DARK_CANVAS
    base = c["canvas"] if _lum(c["canvas"]) >= 0.7 else S["soft"]
    # a dark brand keeps its own canvas; a white page gets the accent's tint
    canvas = c["canvas"].lower() if tma else mix(c["accent"], WHITE, .9) if _lum(base) > .9 else base.lower()
    tint = mix(fill, WHITE, .88)
    acc_text = fill
    while min(contrast(acc_text, WHITE if tma else canvas), contrast(acc_text, tint)) < 4.5:  # a dark scene: cards carry it
        acc_text = mix(acc_text, "#000000", .08)
    glow = {"tma": True, "glow": c["accent"].lower()} if tma else {}
    ink = c["ink"] if not tma and contrast(c["ink"], canvas) >= 7 else S["ink"]
    muted = c["muted"] if contrast(c["muted"], WHITE) >= 4.5 else S["muted"]
    t = na_platne(c, canvas) if tma else (ink, muted, acc_text)
    return {**glow, "canvas": canvas, "text": t[0], "text_muted": t[1], "text_accent": t[2],
            "surface": c["surface"] if _lum(c["surface"]) >= 0.7 else WHITE, "paper": WHITE,
            "ink": ink, "muted": muted,
            "line": c["line"] if _lum(c["line"]) >= 0.5 else S["line"],
            "fill": fill, "accent_text": acc_text, "tint": tint, "soft": mix(fill, WHITE, .94), "frame": "#E6EAF1",
            "frame2": "#D8DEE9", "gold": S["gold"], "wall": mix(canvas, WHITE, .12 if tma else .35), "desk": mix(mix(c["accent"], "#D9B48F", .85), WHITE, .35),
            "desk2": mix(mix(c["accent"], "#D9B48F", .85), "#8A6A4F", .25), "skin": "#E3B48F", "skin2": "#C98F68",
            "leaf": "#5E9C6B", "leaf2": "#3F7D52", "skel": "#DCE3ED"}
