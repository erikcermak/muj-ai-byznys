"""The photo prompts of the plan's ways (obrazky_moznosti re-exports them): prompty(plan) -> [{n, slozka, file, caption,
prompt, ratio}], poradi(plan) = the paid order. A way's passing record (obrazky_moznosti_texty) sets its place, preset
and words. A dark brand or one with a 2nd accent adds its scheme in words (slova), e.g. „dark interface, near-black
background, teal and orange highlights“; a light brand or none keeps its prompt as it was (PROMPT_VERSION stays).
"""
import colorsys
import re
from pathlib import Path

import znacka
from obrazky_druh import prefix
from obrazky_texty import norm
import obrazky_moznosti_texty as ot

ODSTINY = ((15, "red"), (40, "orange"), (65, "yellow"), (150, "green"), (195, "teal"), (255, "blue"), (290, "purple"),
           (335, "pink"), (360, "red"))


def ton(hexc):
    """The colour's English name for a prompt: a hue word, or grey/white/black when it has no hue."""
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < .18 or l < .08 or l > .94:
        return "white" if l > .9 else "black" if l < .12 else "grey"
    return next(w for top, w in ODSTINY if h * 360 < top)


def slova(brand):
    """The brand's scheme in prompt words, "" for a light brand without a 2nd accent or no brand."""
    if not brand or not (brand.get("scheme") == "dark" or brand.get("accent2")):
        return ""
    barvy = [ton(brand["colors"]["accent"])] + ([ton(brand["accent2"])] if brand.get("accent2") else [])
    barvy = " and ".join(dict.fromkeys(barvy))
    if brand.get("scheme") == "dark":
        return "dark interface, near-black background, %s highlights" % barvy
    return "light interface, %s highlights" % barvy


def _popis(s, kolik=300):
    """Plan text for a prompt: platform names stay; links, e-mails, phones, **, scores and dashes go; cut at a word."""
    from report.bezpecnost import PHONE
    s = PHONE.sub(" ", re.sub(r"\S*(?:https?:|www\.|@)\S*", " ", norm(s or "").replace("**", "")))
    s = re.sub(r"\s+", " ", re.sub(r"\s*[–—]\s*", ", ", re.sub(r"\s*\(\d+ z 10\)", "", s)).replace('"', ""))
    s = re.sub(r"\s+([,.?!])", r"\1", s).strip(" *").rstrip(".")
    return s if len(s) <= kolik else s[:kolik].rsplit(" ", 1)[0]


def _barvy(brand, nazvy):
    """1 colour per name for its mini brief: the brand's, else the hue its drawing got (spaced apart, never a report colour)."""
    if brand:
        br = {"source": brand["source"], "colors": dict(brand["colors"]), "logo": None}
        f = znacka.font_prompt(brand)
        return [{"brand": dict(br, font=f) if f else br}] * len(nazvy)
    from kresleni.moznost import _barvy as odstin  # the drawing's own pick, so photo k = drawing k
    hues = []
    return [{"barva": odstin(n, hues)["fill"]} for n in nazvy]


def _prompt(nazev, scene, kind, look, areas, industry, jazyk, barvy, platforma=None):
    """The photo prompt of 1 way or product: a 1-asset brief through the ads' assembler (one colour, text and logo rule)."""
    from obrazky_logo import NEUTRAL
    from obrazky_prompty import shots
    a = {"slug": "zpusob", "kind": kind, "viewer": "zakaznik", "look": look, "ratio": "1:1", "caption": nazev,
         "scene": scene, "areas": areas, "plocha": True, "platforma": platforma}
    b = dict({"language": jazyk, "style": NEUTRAL, "industry": industry, "audience": industry, "offer": {"name": nazev},
              "assets": [a]}, **barvy)
    return shots(b)[0]["prompt"]


def prompty(plan):
    """[{n, slozka, file, caption, prompt, ratio}] of the plan's ways for the photos."""
    import obrazky_moznosti as om
    from report.uplnost import ZPUSOBU
    radky, jazyk = om._radky(plan)
    radky = radky[:ZPUSOBU]  # SEC-7: a plan with more ways never buys more photos than the page has ways
    brand, zp = znacka.nacti(Path(plan).parent), om._zpusoby(radky)
    ctx, texty = ot.kontext_planu(plan, radky, jazyk, brand), ot.nacti(Path(plan).parent / om.OBRAZKY / om.SLOZKA)
    out, tony = [], slova(brand)
    for r, z, b in zip(radky, zp, _barvy(brand, [z["nazev"] for z in zp])):
        look, areas, misto, pl = ot.obrazovka(r, z["druh"], z["platforma"], ctx, texty.get(z["n"]))
        co = _popis(r.get("co_je") or r.get("co_delas"))
        if misto:  # Claude's record replaces the old sample line
            scene = misto + (" The service: %s." % co if co else "")
        else:
            scene = " ".join(y + "." for y in (_popis(prefix(z["ukazka"])[1]), co) if y)
        scene += tony and " Colours: %s." % tony
        out.append({"n": z["n"], "slozka": om.SLOZKA, "file": om.jmeno(z["n"]), "ratio": "1:1", "caption": om.POPISEK[jazyk] % z["nazev"],
                    "prompt": _prompt(z["nazev"], scene, z["druh"], look, areas, _popis(r.get("pro_koho"), 120) or z["nazev"],
                                      jazyk, b, pl)})
    return out


def poradi(plan):
    """The paid order: way 1, the offers' products, the other ways."""
    w = prompty(plan)
    from obrazky_produkt import prompty as produkty
    return w[:1] + produkty(plan) + w[1:]
