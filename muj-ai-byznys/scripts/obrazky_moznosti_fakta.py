"""The way's facts from the plan that Claude reads in m/obrazovky.json (`z_planu`) before it picks the picture.

fakta(r) -> {Czech label: text} of 1 plan row: its name, what it is, for whom, how it pays, the finished thing, the
customer's problem and gain, and the card's own price and goal example (a table or price screen needs them).
kontext(plan_text, radky, jazyk, brand) -> what every picture text is checked against (obrazky_moznosti_texty.chyby).
"""
import re
from pathlib import Path

from obrazky_druh import znacka

_TITUL = re.compile(r"„([^“]+)“")
_MISTO = re.compile(r"(?<!\w)(?:v|ve|na|z|ze|do|u|po)\s+([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+)")  # places the plan names (v Plzni)

_FAKTA = (("nazev", "Název"), ("co_je", "Co to je"), ("pro_koho", "Pro koho"), ("plati", "Jak ti zaplatí"),
          ("hotova_vec", "Hotová věc"), ("problem", "Problém zákazníka"))


def _cislo(x):
    if isinstance(x, float) and not x.is_integer():
        return str(x).replace(".", ",")
    return "{:,}".format(int(x)).replace(",", " ")


def _cisla(r):
    """The card's own price and goal example: without them a table or price screen gets empty cells (2026-12-04)."""
    out, c, p = {}, r.get("cena") if isinstance(r.get("cena"), dict) else {}, r.get("priklad")
    if c.get("text"):
        out["Cena"] = str(c["text"])
    if isinstance(p, dict) and p.get("n") and p.get("cena") and p.get("jednotka"):
        out["Příklad"] = "%s %s při ceně %s %s%s" % (_cislo(p["n"]), p["jednotka"], _cislo(p["cena"]), p.get("mena") or "",
                                                     " " + p["za"] if p.get("za") else "")
    return out


def fakta(r):
    f = {label: re.sub(r"\s+", " ", str(r[k])) for k, label in _FAKTA if r.get(k)}
    pr = ["%s: %s" % (x.get("titul"), x.get("veta")) for x in r.get("prinos") or [] if isinstance(x, dict)]
    return dict(f, **({"Co z toho má zákazník": " | ".join(pr)} if pr else {}), **_cisla(r))


def kontext(plan_text, radky, jazyk, brand=None):
    """What every slot text is checked against: the plan's numbers, its own capitalised words (places, trades), the brand."""
    own = _TITUL.sub(" ", " ".join(str(r.get(k) or "") for r in radky for k in ("nazev", "pro_koho", "problem", "hotova_vec", "co_je")))  # a „title“ is checked, never a source
    try:
        from report import pole
        own += " " + " ".join(o["obor"] for o in (pole.mista(plan_text) or {}).get("obory") or [])
    except Exception:  # a plan without its places still gets its pictures
        pass
    own += " " + " ".join(w for w in _MISTO.findall(plan_text or "") if not znacka(w))
    name = (brand or {}).get("name")
    return {"jazyk": jazyk, "plan": plan_text, "own": own.split() + (name.split() if name else []), "znacka": name}


def kontext_planu(plan, radky, jazyk, brand=None):
    try:
        text = Path(plan).read_text(encoding="utf-8")
    except OSError:
        text = ""
    return kontext(text, radky, jazyk, brand)
