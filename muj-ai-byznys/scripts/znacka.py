#!/usr/bin/env python3
"""The brand door: the person's answer to question 0 as 1 file, `muj-ai-byznys-obrazky/znacka.json` (+ logo files).

uloz(raw, folder) -> record|None     the web writer (obrazky_znacka.py): cleans, re-encodes the logo, validates, writes.
uloz_odpoved(folder, name) -> record  „mám jen název“ (name) or „nemám nic“ (no name); CLI: obrazky_znacka.py --nazev|--nic.
zaznam(folder) -> record|None         every answer; nacti(folder) -> the web record only (callers need its colours).
inzerent(folder, jazyk) -> {name, logo, initial}  who runs the ads: never an offer name.
chyby(br, base) -> [Czech lines]      the brief's `brand` {source, colors, logo, font?}; font_prompt, bez_loga, cisty, nazev.
Contract v2: {v:2, zdroj: web|nazev|nic, name, scheme: light|dark, source?, colors?{6 roles}, accent2?, font?, font_name?,
logo?{file, w, h, sha256, shape: wordmark|mark, ink: light|dark, mark?{file, w, h, sha256}}}. A v1 file reads as web, light.
Never site texts, descriptions or CSS: everything here may reach a prompt or an SVG attribute.
"""
import base64, hashlib, json, os

from znacka_logo import barva_loga, logo_png, rozbor  # noqa: F401  (re-exported)
from znacka_pravidla import (DARK_CANVAS, FONTS, HEX, LOGO, ROLES, SOUBOR, SLOZKA, ZNAK, _barvy, _font, _over, _z_v1, _zdroj, chyby,  # noqa: F401
                             cisty, font_prompt, kontrast, lum, nazev, scheme_of, slozka)

ZADNA = {"cs": "Tvoje firma", "sk": "Tvoja firma"}  # Rychlý with no name: never an invented one


def _write(f, data):
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, f)


def _zapis(b, folder, files=()):
    d = slozka(folder)
    d.mkdir(parents=True, exist_ok=True)
    for name in (LOGO, ZNAK):
        (d / name).unlink(missing_ok=True)
    for name, data in files:
        _write(d / name, data)
    _write(d / SOUBOR, json.dumps(b, ensure_ascii=False, indent=1).encode("utf-8"))
    return b


def _meta(name, data, w, h):
    return {"file": name, "w": w, "h": h, "sha256": hashlib.sha256(data).hexdigest()}


def uloz(raw, folder, varuj=None):
    """Write the web record from `raw` = {source, name, colors{6 roles}, font (family name), logo: bytes|None, accent2?};
    -> the record, or None when the colours or the address fail (nothing live stays). A bad logo is dropped."""
    raw = raw if isinstance(raw, dict) else {}
    colors = raw.get("colors")
    if isinstance(colors, dict):
        colors = {k: v.upper() if isinstance(v, str) else v for k, v in colors.items()}
    font, font_name = _font(raw.get("font"))
    b = {"v": 2, "zdroj": "web", "name": nazev(raw.get("name")), "scheme": "light", "source": raw.get("source"),
         "colors": colors, "font": font}
    if not _barvy(colors):
        b["scheme"] = scheme_of(colors)
    if isinstance(raw.get("accent2"), str) and HEX.fullmatch(raw["accent2"]):
        b["accent2"] = raw["accent2"].upper()
    if font_name:
        b["font_name"] = font_name
    if _over(dict(b, logo=None), folder):
        for f in (SOUBOR, LOGO, ZNAK):  # an older brand must not stay live behind a refused one
            (slozka(folder) / f).unlink(missing_ok=True)
        varuj and varuj("Značka se neuložila: " + "; ".join(_zdroj(b["source"]) + _barvy(colors) or ["neplatná data"]))
        return None
    logo = logo_png(raw.get("logo")) if raw.get("logo") is not None else None
    r = rozbor(logo[0]) if logo else None
    if raw.get("logo") is not None and not (r and r["ink"]):
        varuj and varuj("Logo z webu se nepoužilo (není to PNG, JPEG ani WEBP do 4096 px).")
    b["logo"], files = None, []
    if r and r["ink"]:
        b["logo"] = dict(_meta(LOGO, *logo), shape=r["shape"], ink=r["ink"])
        files.append((LOGO, logo[0]))
        if r["mark"]:
            side = rozbor(r["mark"])["w"]
            b["logo"]["mark"] = _meta(ZNAK, r["mark"], side, side)
            files.append((ZNAK, r["mark"]))
    return _zapis(b, folder, files)


def uloz_odpoved(folder, name=None):
    """Question 0 without a web: the name as typed („nazev“), or nothing („nic“); -> the record, None for a name that
    looks like a web or an e-mail (that answer goes to obrazky_znacka.py)."""
    n = nazev(name) if name is not None else ""
    if name is not None and not n:
        return None
    return _zapis({"v": 2, "zdroj": "nazev" if n else "nic", "name": n, "scheme": "light"}, folder)


def zaznam(folder, varuj=None):
    """The stored record of question 0, re-validated; None when there is none or it fails (1 Czech line to `varuj`)."""
    f = slozka(folder) / SOUBOR
    if not f.is_file():
        return None
    try:
        b = json.loads(f.read_bytes()[:20_000].decode("utf-8"))
        b = _z_v1(b, folder) or b
        err = _over(b, folder)
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as x:
        err = [type(x).__name__]
    if err:
        varuj and varuj("Značka z %s se nepoužila (%s), obrázky jsou bez značky." % (SOUBOR, ", ".join(err)))
        return None
    return b


def nacti(folder, varuj=None):
    """The web record (with colours) or None: a name-only or empty answer colours nothing."""
    b = zaznam(folder, varuj)
    return b if b and b["zdroj"] == "web" else None


def _firma(d):
    """The firm name the person approved („ano“, Úplný): the brief's business_name, else ""."""
    for letter in "abc":
        try:
            n = json.loads((d / letter / "brief.json").read_text(encoding="utf-8")).get("business_name")
        except (OSError, ValueError, AttributeError):
            continue
        n = nazev(n) if isinstance(n, str) and "✍" not in n else ""
        if n:
            return n
    return ""


def _uri(data):
    return "data:image/png;base64," + base64.b64encode(data).decode()


def inzerent(folder, jazyk="cs"):
    """Who runs the ads: {name, logo: {src, ink}|None, initial}. The record's name, else the approved firm name, else
    „Tvoje firma“ (SK „Tvoja firma“) with a plain avatar. logo = the sign for a round avatar, never a wide wordmark."""
    b, d = (zaznam(folder), slozka(folder)) if folder else (None, None)  # no work folder: nobody named yet
    name = (b or {}).get("name") or (_firma(d) if d else "")
    logo = None
    lg = (b or {}).get("logo")
    if lg:
        r = rozbor((d / LOGO).read_bytes())
        sign = r["mark"] or ((d / LOGO).read_bytes() if lg["shape"] == "mark" else None)
        logo = {"src": _uri(sign), "ink": lg["ink"]} if sign else None
    if not name:
        return {"name": ZADNA["sk" if jazyk == "sk" else "cs"], "logo": None, "initial": ""}
    return {"name": name, "logo": logo, "initial": next((c for c in name if c.isalpha()), "").upper()}


def bez_loga(folder, varuj=None):
    """The stored web record saved again without its logo (no site text is retyped); None without a valid one."""
    b = nacti(folder, varuj)
    if b is None:
        return None
    return uloz({"source": b["source"], "name": b["name"], "colors": b["colors"], "accent2": b.get("accent2"),
                 "font": b.get("font_name") or b["font"]}, folder, varuj)

