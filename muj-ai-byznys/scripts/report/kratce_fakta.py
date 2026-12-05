"""The short page's fixed facts and texts (kontrola/fakta_stranky.json, plan B-7): what Claude and the community cost, the
FAQ, the tools and the closing lines, Czech and Slovak, each number filled from 1 fact.

jazyk(text) · fakta(lang, mena) · faq(model, lang) · nastroje(model, lang) · zaver(lang) · texty(lang).
A personal sentence comes only from the plan: the first-money answer from the main way, a tool's from a row that names it.
"""
import json
import re
from pathlib import Path

from .dlazdice import v_mesici
from .kratce_text import po_slovensku
from .precti import shown_text

DATA = json.loads((Path(__file__).resolve().parent.parent / "kontrola" / "fakta_stranky.json").read_text(encoding="utf-8"))
MENY = tuple(DATA["kurz_20_usd"])
JMENA = {"canva": r"\bCanv\w+", "forms": r"\b(?:Google Formul\w+|Formul\w+ Google|Google Forms)", "fakt": r"\bFakturoid\w*",
         "code": r"\bClaude Code\b", "claude": r"\bClaud\w+(?! Code)"}
SLOV = 24  # a longer plan sentence does not fit a tool card
VETA = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁČĎÉĚÍĽŇÓŘŠŤÚŮÝŽ„\"])")


def jazyk(text):
    """„cs“ or „sk“ by the plan's letters (Rychlý labels stay Czech): the pictures' own rule."""
    from obrazky_rychle import jazyk as rychle  # noqa: E402
    return rychle(text)


def fakta(lang, mena=None):
    """{name: value} for the texts: every fact, the start total in USD and, in `mena`, a domain's price."""
    x = dict(DATA["fakta"])
    x["start"] = x["pro"] + x["komunita"]
    mena = mena if mena in MENY else "€" if lang == "sk" else "Kč"
    return {**x, "mena": mena, "domena": DATA[lang]["domena"][mena]}


def _mena(model):
    b = next((x for x in model.get("penize") or [] if x["kind"] == "vydelek"), None)
    z = model.get("zpusoby") or {}
    return (b and b["d"].get("mena")) or (z.get("cil") or {}).get("mena")


def _cista(text):
    return re.sub(r"\s+", " ", shown_text(text or "")).strip()


def _prvni_penize(way, model, t, lang):
    b = next((x for x in model.get("penize") or [] if x["kind"] == "vydelek"), None)
    first = b and b["d"].get("prvni_penize")
    kdy = way.get("kdy") or {}
    when = v_mesici(first["n"]) if first else kdy.get("pasmo")
    if not when:
        return ""
    when = po_slovensku(when, lang)
    proc = _cista(kdy.get("proc")).rstrip(".")
    return t["prvni_proc"].format(n=way["n"], kdy=when, proc=proc) if proc and not first else \
        t["prvni"].format(n=way["n"], kdy=when)


def faq(model, lang, way=None):
    """The 9 approved questions [{otazka, odpoved}]; `way` = the plan's main way for the first-money answer. „Musím umět
    programovat?“ stays the fixed answer: the way card already says what the person does (ARCH-10)."""
    t, x = DATA[lang], fakta(lang, _mena(model))
    out = [{"otazka": q.format(**x), "odpoved": a.format(**x)} for q, a in t["dotazy"]]
    if way:
        out[-1]["odpoved"] = _prvni_penize(way, model, t, lang) + out[-1]["odpoved"]
    return out


def _osobni(key, way):
    """The main way's own sentence naming the tool, or None: short and whole, never cut."""
    rx = JMENA.get(key)
    for text in (way.get("cim"), way.get("ai")) if way and rx else ():
        for v in VETA.split(_cista(text)):
            own = re.match(r"([A-Z][\w ]{2,20}):\s*(.+)$", v)
            named = re.search(rx, v)
            v = own[2][:1].upper() + own[2][1:] if own else v
            if named and len(v.split()) <= SLOV and "http" not in v:
                return v.rstrip(".") + "."
    return None


def _facebook(model, lang):
    """The Facebook place the plan gives the recommended obor, or None."""
    for o in (model.get("mista") or {}).get("obory") or []:
        if o["letter"] == model.get("rec"):
            for m in o["mista"]:
                if m["typ"] in ("facebook", "skupina") and "facebook" in m["nazev"].lower() and "http" not in m["nazev"]:
                    return DATA[lang]["fb"].format(misto=_cista(m["nazev"]).rstrip("."))
    return None


def nastroje(model, lang, way=None):
    """[{logo, nazev, k_cemu, kdy_cena}], Claude first, HypeLead always."""
    x = fakta(lang)
    return [{"logo": key, "nazev": name, "k_cemu": (_facebook(model, lang) if key == "fb" else _osobni(key, way)) or k_cemu, "kdy_cena": kdy.format(**x)}
            for key, name, k_cemu, kdy in DATA[lang]["nastroje"]]


def zaver(lang):
    return {k: s.format(**fakta(lang)) for k, s in DATA[lang]["zaver"].items()}


def texty(lang):
    """Every fixed text with its numbers in, for the number trace (kratce_cisla.zobrazene)."""
    x = fakta(lang)
    return ([s.format(**x) for q in DATA[lang]["dotazy"] for s in q] + [n[3].format(**x) for n in DATA[lang]["nastroje"]]
            + list(zaver(lang).values()))
