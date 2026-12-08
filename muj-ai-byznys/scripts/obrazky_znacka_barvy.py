"""The colours of a web read by obrazky_znacka.py: the scheme, the 6 roles and a second accent.

schema(css, inline) -> (light|dark, page background, page text): from the html/body/:root rules (their background and
    canvas variable, never a widget's) and the html/body style attribute; no signal or signals that disagree -> light.
roles(theme, pairs, found, logo, scheme, bg, text) -> 6 roles or None; druha(accent, found) -> a second accent or None.
"""
import colorsys
import re

import znacka

HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB = re.compile(r"rgba?\(\s{0,8}(\d{1,3})[ ,]{1,8}(\d{1,3})[ ,]{1,8}(\d{1,3})")
HSL = re.compile(r"(?:hsla?\()?\s*(\d+(?:\.\d+)?)(?:deg)?[ ,]+(\d+(?:\.\d+)?)%[ ,]+(\d+(?:\.\d+)?)%")
# SEC-3: bounded runs and 1 start per name, so hostile CSS stays linear (512 KB < 1 s, test_znacka_offline)
VAR = re.compile(r"(?<![\w-])(--[\w-]{1,64})\s{0,16}:\s{0,16}(#[0-9a-fA-F]{3,6}\b|rgba?\([^)]{0,60}\)|(?:hsla?\(\s{0,8})?\d{1,3}(?:\.\d{1,4})?(?:deg)?[ ,]{1,8}\d{1,3}(?:\.\d{1,4})?%[ ,]{1,8}\d{1,3}(?:\.\d{1,4})?%)")
PAGE = re.compile(r"(?<![\w.#:\[-])(?:html|body|:root)\s{0,16}\{([^{}]*)\}")
BG = re.compile(r"background(?:-color)?\s{0,16}:\s{0,16}([^;}!]{1,200})")
INK = re.compile(r"(?:^|[;{\s])color\s{0,16}:\s{0,16}([^;}!]{1,200})")
VARS = (("canvas", r"canvas|\bbg\b|background|page"), ("surface", r"surface|card|panel"), ("line", r"border|line|divider|stroke"),
        ("muted", r"muted|secondary|subtle|gr[ae]y"), ("ink", r"text|foreground|\bfg\b|ink|body-color|heading"),
        ("accent", r"primary|brand|accent|main|theme"))
TMAVE = {"surface": "#141414", "muted": "#A3A3A3", "line": "#2A2A2A", "ink": "#F2F2F2"}
ODSTUP = 40  # hue degrees between the 2 accents


def hex_of(s):
    """#RRGGBB of a CSS colour (hex, rgb(), hsl() or a bare HSL triplet), else None."""
    s = s.strip() if isinstance(s, str) else ""
    m = HEX.fullmatch(s)
    if m:
        h = m.group(1)
        return "#" + (h if len(h) == 6 else "".join(c * 2 for c in h)).upper()
    m = RGB.match(s)
    if m:
        return "#%02X%02X%02X" % tuple(min(int(x), 255) for x in m.groups())
    m = HSL.match(s)
    if m:
        h, sat, li = (float(x) for x in m.groups())
        return "#%02X%02X%02X" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h / 360 % 1, min(li, 100) / 100, min(sat, 100) / 100))
    return None


def barevna(c):
    _, l, s = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))  # noqa: E741
    return s >= .25 and .12 <= l <= .85


def _role(name):
    return next((x for x, rx in VARS if re.search(rx, name, re.I)), None)


def schema(css, inline=()):
    """(scheme, background, text colour) of the page itself; a dark scheme needs every background signal dark."""
    rules = [b for m in PAGE.finditer(css) for b in [m.group(1)]] + [s for s in inline if s]
    bgs = [hex_of(m.group(1)) or hex_of((m.group(1).split() or [""])[0]) for r in rules for m in BG.finditer(r)]
    bgs += [hex_of(v) for r in rules for n, v in VAR.findall(r) if _role(n) == "canvas"]
    bgs = [c for c in bgs if c]
    text = next((c for c in (hex_of(m.group(1)) for r in rules for m in INK.finditer(r)) if c), None)
    dark = bool(bgs) and all(znacka.lum(c) < znacka.DARK_CANVAS for c in bgs)
    return ("dark" if dark else "light"), (bgs[0] if bgs else None), text


def _rada(pairs):
    """The middle step of the biggest colourful CSS colour scale (--aqua-50…-900), never an icon's colour."""
    fam = {}
    for name, v in pairs:
        c = hex_of(v)
        if c and barevna(c):
            fam.setdefault(re.sub(r"-?\d+$", "", name), []).append(c)
    best = max(fam.values(), key=len, default=[])
    return min(best, key=lambda c: abs(znacka.lum(c) - .3)) if len(best) >= 3 else None


def _tmave(r, canvas, text, found):
    k = znacka.kontrast
    ink = next((c for c in (r.get("ink"), text) if c and k(c, canvas) >= 4.5), None) or next(
        (c for c in found if k(c, canvas) >= 7), TMAVE["ink"])
    pick = lambda role, ok: r[role] if r.get(role) and ok(r[role]) else TMAVE[role]  # noqa: E731
    return {"canvas": canvas, "surface": pick("surface", lambda c: znacka.lum(c) < znacka.DARK_CANVAS), "ink": ink,
            "muted": pick("muted", lambda c: k(c, canvas) >= 4.5), "line": pick("line", lambda c: znacka.lum(c) < znacka.DARK_CANVAS)}


def roles(theme, pairs, found, logo=None, scheme="light", bg=None, text=None):
    """The 6 colour roles (accent: theme-color, logo, CSS variable, colour scale, most used), or None."""
    lum, k = znacka.lum, znacka.kontrast
    r = {}
    for name, v in pairs:
        role, c = _role(name), hex_of(v)
        if role and c and role not in r:
            r[role] = c
    theme = hex_of(theme)
    accent = (theme if theme and barevna(theme) else znacka.barva_loga(logo) or (r["accent"] if barevna(r.get("accent") or "#000000") else None) or _rada(pairs)
              or next((c for c in found if barevna(c)), None))
    if not accent:
        return None
    if scheme == "dark" and bg:
        return dict(_tmave(r, bg, text, found), accent=accent)
    canvas = r.get("canvas") if r.get("canvas") and lum(r["canvas"]) >= .7 else next((c for c in found if lum(c) >= .85), "#FFFFFF")
    ink = r.get("ink") if r.get("ink") and k(r["ink"], canvas) >= 4.5 else next((c for c in found if k(c, canvas) >= 7), "#1A1A1A")
    return {"canvas": canvas, "surface": r["surface"] if lum(r.get("surface") or "#000000") >= .7 else "#FFFFFF", "ink": ink,
            "muted": r["muted"] if k(r.get("muted") or canvas, canvas) >= 3 else "#5B6270",
            "line": r["line"] if lum(r.get("line") or "#000000") >= .5 else "#E2E5EA", "accent": accent}


def _hue(c):
    return colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360


def druha(accent, found):
    """The most used colourful colour at least ODSTUP hue degrees from the accent, or None."""
    a = _hue(accent)
    return next((c for c in found if barevna(c) and min(abs(_hue(c) - a), 360 - abs(_hue(c) - a)) >= ODSTUP), None)
