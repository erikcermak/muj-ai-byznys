"""The brief's brand, its colour style and where the seller's logo goes.

brand(work, dest) -> the brief's `brand` {source, colors, logo, font?} from the brand door (znacka.nacti), its logo copied
beside the brief, font = znacka.font_prompt; None without a stored brand.
styl(hint, seed, pole, brand) -> {style, barva?}: a brand gets the NEUTRAL look; else the styles whose `sedi` (who the
style suits, obrazky-styly-*.json) fits the field `pole` best, the one nearest to the colour (hint, else a hue from
seed); none fits or all have a report colour → NEUTRAL recoloured with `barva`. No style or barva is a report colour.
plan(b, a, s): the logo slot of the shot's kind (obrazky-druhy `logo`); an ad or post of a brand says its scheme in words
(slovy: „near-black (#050505)“); the logo goes as a reference image on web mockups and on Úplný ads and posts (LOOKS
logo_rule_ad: only where a real screen or sign carries it). Rychlý ads get none: 9 × (0.22 + 0.05 reference) USD would
pass its 2 USD ceiling, and their frame shows the logo anyway.
"""
import colorsys
import re
import shutil
import unicodedata
from functools import lru_cache
from pathlib import Path

import obrazky_druh
import znacka
from kresleni.barvy import nearest_style, ok_style, paleta_pro
from obrazky_nabidka import LOOKS, STYLES

WEB_LOOKS = ("web-notebook", "web-mobil")
KINDS = {"ad": "reklama", "post": "posts"}
NEUTRAL = "zvyraznovac"  # plain grotesk, near monochrome: nothing in it says one trade
HUES = ((15, "red"), (40, "orange"), (65, "yellow"), (150, "green"), (190, "teal"), (250, "blue"), (290, "purple"),
        (335, "pink"), (361, "red"))


def brand(work, dest):
    br = znacka.nacti(work)
    if not br:
        return None
    logo = None
    if br.get("logo"):
        shutil.copyfile(znacka.slozka(work) / znacka.LOGO, Path(dest) / znacka.LOGO)
        logo = znacka.LOGO
    out = {"source": br["source"], "colors": dict(br["colors"]), "logo": logo}
    return dict(out, font=znacka.font_prompt(br)) if znacka.font_prompt(br) else out


def _kmeny(text):
    t = "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))
    return {w for w in re.findall(r"[a-z]+", t) if len(w) >= 4}


def _shoda(a, b):
    """Weight of 2 words with the same start (Slovak „realitné“ = Czech „reality“): 1 for 5 letters, 0.8 for 4."""
    n = min(len(a), len(b), 5)
    return n / 5 if a[:n] == b[:n] else 0


@lru_cache(maxsize=1)
def _sedi():
    k = {s: _kmeny(STYLES[s].get("sedi") or "") for s in sorted(STYLES)}
    return {s: {w: 1 / sum(any(_shoda(w, x) for x in v) for v in k.values()) for w in ws} for s, ws in k.items()}


def sedi(pole):
    """The styles whose `sedi` shares the rarest words with `pole` (each word weighs 1 / how many styles name it); [] when
    the best share is under 0.5, i.e. only words 3+ styles name („služby“, „lidi“)."""
    mine = _kmeny(pole or "")
    score = {s: sum(wt * max((_shoda(w, x) for x in mine), default=0) for w, wt in ws.items()) for s, ws in _sedi().items()}
    top = max(score.values(), default=0)
    return [s for s in score if score[s] == top] if top >= 0.5 else []


def styl(hint=None, seed="", pole="", brand=None):
    if brand:
        return {"style": NEUTRAL}
    acc = paleta_pro(None, hint, seed)["accent"]
    fit = [s for s in sedi(pole) if ok_style(s)]
    return {"style": nearest_style(acc, fit)} if fit else {"style": NEUTRAL, "barva": acc}


def kind_of(b, a):
    """The deliverable kind a shot shows: ads and posts their platform, a customer sample the offer's product."""
    k = KINDS.get(a.get("kind")) or (b.get("product") if a.get("viewer") == "zakaznik" else None)
    return k if k in obrazky_druh.DRUHY else None


def slovy(hexc):
    """A colour in words with its hex, so the image model reads the scheme: „near-black (#050505)“, „teal (#00A39A)“."""
    h, li, sat = colorsys.rgb_to_hls(*(int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    if li < .1 or li > .95 or sat < .15:
        name = "near-black" if li < .1 else "white" if li > .95 else "dark grey" if li < .35 else \
            "light grey" if li > .7 else "grey"
    else:
        name = ("dark " if li < .25 else "light " if li > .75 else "") + next(n for top, n in HUES if h * 360 < top)
    return "%s (%s)" % (name, hexc.upper())


def _bez_zakazu(prompt):
    """The prompt without its logo ban (the logo rule is the exception); a reworded ban fails here, never silently."""
    out = prompt.replace(", emoji or logos", " or emoji")
    assert "or logos" not in out, "logo ban reworded: update obrazky_logo._bez_zakazu"
    return out


def plan(b, a, s):
    br = b.get("brand") or {}
    if br and a.get("kind") in KINDS:
        c, a2 = br["colors"], br.get("accent2")
        s["prompt"] += " " + LOOKS["brand_look"].format(scheme=znacka.scheme_of(c), canvas=slovy(c["canvas"]), accent=slovy(
            c["accent"]), accent2=" and a %s second accent" % slovy(a2) if a2 else "")
    logo = br.get("logo")
    if not logo:
        return
    k = kind_of(b, a)
    slot = obrazky_druh.spec(k).get("logo") if k else None
    if slot:
        s["logo"] = {"file": logo, "slot": slot}
    rychly = a.get("motiv") or b.get("product") is None  # Rychlý ads carry a motiv; jen_reklamy drops the product
    rule = LOOKS["logo_rule"] if a.get("look") in WEB_LOOKS else LOOKS["logo_rule_ad"] if (
        slot == "ad_avatar" and not rychly) else None
    if rule and not a.get("inspiration"):
        s["inspiration"] = logo
        s["insp_prompt"] = rule + " " + _bez_zakazu(s["prompt"])
