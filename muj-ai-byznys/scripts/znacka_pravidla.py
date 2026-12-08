"""The rules of the brand record (znacka.py is the door; import from there): colours, names, fonts, the v2 shape check.

_over(b, folder) -> [problems] of a v2 record; _z_v1 reads an old v1 file as web + light; chyby checks a brief's `brand`.
"""
import hashlib, re, unicodedata
from pathlib import Path

from znacka_logo import MAX_LOGO, MAX_SIDE, png_ok as _png_ok, rozbor

ROLES = ("canvas", "surface", "ink", "muted", "line", "accent")
FONTS = ("sans", "serif", "rounded", "mono", "display")
LOGO, ZNAK, SOUBOR, SLOZKA = "znacka-logo.png", "znacka-znak.png", "znacka.json", "muj-ai-byznys-obrazky"
HEX = re.compile(r"#[0-9A-Fa-f]{6}")
SOURCE = re.compile(r"https?://[^\s\"'<>\\{}]{1,300}")
FONT_NAME = re.compile(r"[A-Za-z0-9 ]{1,32}")
# SEC-9: no web, e-mail or phone in a name, as in the ad texts (kratce_vstup_reklam.ADRESA)
NAME_BAD = re.compile(r"[<>\"\\{}]|https?:|www\.|@|(?<![\w.-])(?:[\w-]+\.)+[^\W\d_]{2,24}(?!\w)|\d(?:[ ./-]?\d){6}", re.I)
FONT_WORDS = (("mono", r"mono|code|courier|consol"), ("rounded", r"round|nunito|quicksand|comfortaa|baloo|fredoka|varela"),
              ("serif", r"(?<!sans.)serif|georgia|times|playfair|merriweather|lora|garamond|baskerville|didot|bodoni|slab"),
              ("display", r"display|bebas|oswald|anton|lobster|pacifico|righteous|bangers|abril"))
WEB_KEYS = {"v", "zdroj", "name", "scheme", "source", "colors", "accent2", "font", "font_name", "logo"}
DARK_CANVAS = .2  # relative luminance under which the canvas makes a dark scheme
RODINY = {f.lower(): f for f in (  # font_name reaches a prompt only from here: any [A-Za-z0-9 ] text could be an order
    "Inter", "Roboto", "Open Sans", "Lato", "Montserrat", "Poppins", "Raleway", "Nunito", "Nunito Sans", "Rubik", "Manrope",
    "Work Sans", "DM Sans", "Mulish", "Barlow", "Source Sans Pro", "Source Sans 3", "Noto Sans", "PT Sans", "Fira Sans",
    "IBM Plex Sans", "Space Grotesk", "Plus Jakarta Sans", "Outfit", "Ubuntu", "Quicksand", "Josefin Sans", "Archivo",
    "Arial", "Helvetica", "Verdana", "Playfair Display", "Merriweather", "Lora", "PT Serif", "Noto Serif", "EB Garamond",
    "Cormorant Garamond", "Libre Baskerville", "Georgia", "Times New Roman", "Oswald", "Bebas Neue", "Anton",
    "JetBrains Mono", "Fira Code", "Roboto Mono")}


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def kontrast(a, b):
    x, y = sorted((lum(a), lum(b)))
    return (y + 0.05) / (x + 0.05)


def cisty(s):
    """Text without control, format or bidi characters, NFKC, single spaces."""
    s = unicodedata.normalize("NFKC", s if isinstance(s, str) else "")
    return " ".join("".join(c for c in s if unicodedata.category(c)[0] != "C").split())


def _barvy(c):
    if not (isinstance(c, dict) and set(c) == set(ROLES) and all(isinstance(v, str) and HEX.fullmatch(v) for v in c.values())):
        return ["brand.colors má přesně role %s, každou jako #RRGGBB" % ", ".join(ROLES)]
    if kontrast(c["ink"], c["canvas"]) < 4.5:
        return ["brand.colors: ink a canvas jsou si moc podobné, text by nebyl čitelný (kontrast aspoň 4,5)"]
    return []


def _zdroj(src):
    return [] if isinstance(src, str) and SOURCE.fullmatch(src) else ["brand.source je adresa webu, ze kterého jsou barvy (https://…)"]


def scheme_of(colors):
    """dark when the canvas is dark, else light: the colours and the scheme never disagree."""
    return "dark" if lum(colors["canvas"]) < DARK_CANVAS else "light"


def chyby(br, base):
    """Problems of the brief's `brand`; [] = usable. `base` = the brief's folder (None skips the logo file)."""
    if not isinstance(br, dict) or set(br) - {"source", "colors", "logo", "font"} or (
            "font" in br and (not br["font"] or font_prompt({"font": br["font"]}) != br["font"])):
        return ["„brand“ je objekt jen se „source“, „colors“, „logo“ a „font“ (známé písmo nebo sans, serif, rounded, mono, display)"]
    err = _zdroj(br.get("source")) + _barvy(br.get("colors"))
    lg = br.get("logo")
    if lg is not None and base is not None:
        f = Path(base) / LOGO
        if lg != LOGO or not f.is_file() or not _png_ok(f.read_bytes()[:MAX_LOGO + 1]):
            err.append("brand.logo je soubor %s (PNG do %d px a 100 KB) vedle briefu" % (LOGO, MAX_SIDE))
    return err


def _soubor_ok(d, meta, name, want=None):
    f = d / name
    data = f.read_bytes()[:MAX_LOGO + 1] if isinstance(meta, dict) and meta.get("file") == name and f.is_file() else b""
    return bool(data) and _png_ok(data, meta.get("w"), meta.get("h")) and hashlib.sha256(data).hexdigest() == meta.get("sha256") \
        and (want is None or data == want)


def _logo_chyby(lg, d):
    if not (isinstance(lg, dict) and set(lg) <= {"file", "w", "h", "sha256", "shape", "ink", "mark"} and _soubor_ok(d, lg, LOGO)):
        return ["logo"]
    r = rozbor((d / LOGO).read_bytes())
    if (lg.get("shape"), lg.get("ink")) != (r["shape"], r["ink"]) or (lg.get("mark") and not _soubor_ok(d, lg["mark"], ZNAK, r["mark"])):
        return ["logo"]
    return []


def _over(b, folder):
    """Problems of a stored v2 record; [] = valid."""
    if not isinstance(b, dict) or b.get("v") != 2 or b.get("zdroj") not in ("web", "nazev", "nic") or set(b) - WEB_KEYS:
        return ["neznámý tvar"]
    n, err = b.get("name"), []
    if not isinstance(n, str) or len(n) > 40 or n != cisty(n) or NAME_BAD.search(n) or (b["zdroj"] != "web" and bool(n) == (b["zdroj"] == "nic")):
        err.append("name")
    if b["zdroj"] != "web":
        return err + (["neznámý tvar"] if set(b) - {"v", "zdroj", "name", "scheme"} or b.get("scheme") != "light" else [])
    err += _zdroj(b.get("source")) + _barvy(b.get("colors"))
    if not err and b.get("scheme") != scheme_of(b["colors"]):
        err.append("scheme")
    if "accent2" in b and not (isinstance(b["accent2"], str) and HEX.fullmatch(b["accent2"])):
        err.append("accent2")
    if b.get("font") not in FONTS or ("font_name" in b and not (isinstance(b["font_name"], str) and FONT_NAME.fullmatch(b["font_name"]))):
        err.append("font")
    return err + (_logo_chyby(b["logo"], slozka(folder)) if b.get("logo") is not None else [])


def _z_v1(b, folder):
    """A v1 file as a v2 record (web, light); None when it is no valid v1 file."""
    if not isinstance(b, dict) or b.get("v") != 1 or set(b) - {"v", "source", "name", "colors", "font", "font_name", "logo"}:
        return None
    lg = b.get("logo")
    if lg is not None and not (isinstance(lg, dict) and set(lg) == {"file", "w", "h", "sha256"} and _soubor_ok(slozka(folder), lg, LOGO)):
        return None
    out = dict(b, v=2, zdroj="web", scheme="light", logo=None)
    if lg:
        r = rozbor((slozka(folder) / LOGO).read_bytes())
        out["logo"] = dict(lg, shape=r["shape"], ink=r["ink"]) if r and r["ink"] else None
    return out if isinstance(b.get("colors"), dict) and not _over(dict(out, logo=None), folder) else None


def _font(f):
    f = f if isinstance(f, str) else ""
    token = next((t for t, rx in FONT_WORDS if re.search(rx, f, re.I)), "sans")
    return token, (f.strip() if FONT_NAME.fullmatch(f.strip()) and f.strip().lower() not in FONTS else None)


def nazev(n):
    n = cisty(n)[:200]
    if NAME_BAD.search(n):
        return ""
    return n if len(n) <= 40 else n[:41].rsplit(" ", 1)[0][:40].rstrip(" ,.-")


def slozka(folder):
    """The pictures folder of a work folder, of itself or of its a/b/c/m subfolder."""
    p = Path(folder)
    return p if p.name == SLOZKA else p.parent if p.parent.name == SLOZKA else p / SLOZKA


def font_prompt(brand):
    """Font words safe in an image prompt: a known family (RODINY), else the type word (sans, serif…), else ""."""
    if not isinstance(brand, dict):
        return ""
    for f in (brand.get("font_name"), brand.get("font")):
        if isinstance(f, str) and f.strip().lower() in RODINY:
            return RODINY[f.strip().lower()]
    return brand["font"] if brand.get("font") in FONTS else ""
