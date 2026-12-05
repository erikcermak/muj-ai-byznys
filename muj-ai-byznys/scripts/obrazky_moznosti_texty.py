"""Where a way's photo is set and the words on it. Claude decides, this module only checks (owner 2026-12-04).

m/obrazovky.json holds 1 record per way that Claude fills (`texty(...)` writes it with ✍ DOPLŇ and the way's facts):
uvaha = 4 short answers first (what the person does with AI, what the client gets, where, so which picture), never
drawn; platforma = a real platform as the place, or empty (obrazky_platforma); plocha = the place or real-life moment,
vzor = a preset look id of VZORY (zivot = a real-life scene) or empty, scena = what the picture shows, texty = [{kde,
text}] its words; with a screen vzor (kresleni.vec.VZOR) plocha may stay empty. obrazovka(...) -> (look, areas, misto,
platforma): the record when it passes, else the FALLBACK (obrazky_druh.plocha by the kind); kresba(...) -> {vzor?, texty}
of the free drawing, {} without a passing record; never raise. Numbers only from the plan, no names of people (a reviewer is
1 initial), no brand but the record's platforma in plocha/scena, no contacts or links, ≤ SLOV words on the picture.
"""
import hashlib
import json
import re
from pathlib import Path

from obrazky_druh import VZORY, bez, plocha, plosne, ui, znacka
from obrazky_moznosti_fakta import fakta, kontext, kontext_planu  # noqa: F401  (re-exported)
from obrazky_platforma import over
from obrazky_nabidka import LOOKS
from obrazky_texty import check, cizi_cisla, names, norm, words

SOUBOR, SLOV, DOPLN = "obrazovky.json", 40, "✍ DOPLŇ"
MAX = {"plocha": 12, "scena": 45, "kde": 10, "text": 14, "uvaha": 25}
UVAHA = ("co_delas", "vysledek", "kde", "obrazek")
_OBECNE = {"hotov", "klien", "zakaz", "firma", "firmy", "jeho", "jeji", "ktery", "ktera", "ktere", "nebo", "jsou", "bude"}
_TITUL = re.compile(r"„([^“]+)“")
_KONTAKT = re.compile(r"\S*(?:https?:|www\.|@)\S*")
_RECENZE = re.compile(r"[★⭐]|recenz|hodnocen", re.I)


def _slov(n):
    return "%d %s" % (n, "slovo" if n == 1 else "slova" if 2 <= n <= 4 else "slov")


def chyby(text, slot, ctx, where):
    """Czech problems of 1 written text; [] = it may be shown."""
    from report.bezpecnost import PHONE
    if not isinstance(text, str) or not text.strip() or text.startswith(DOPLN[:1]):
        return [where + ": ještě není doplněno"]
    err = []
    if slot.get("max") and words([text]) > slot["max"]:
        err.append("%s: nejvýš %s" % (where, _slov(slot["max"])))
    if slot.get("znaku") and len(text) > slot["znaku"]:
        err.append("%s: nejvýš %d znaků" % (where, slot["znaku"]))
    check(where, text, ctx["jazyk"], "plocha", err)
    if znacka(text) and not err:
        err.append("%s: značka „%s“ sem nepatří, skutečnou platformu napiš do „platforma“" % (where, znacka(text)))
    err += ["%s: jméno „%s“ sem nepatří, napiš druh firmy nebo iniciálu" % (where, n) for n in names(text, ctx["own"])]
    err += ["%s: číslo %s plán nemá" % (where, c) for c in cizi_cisla(text, ctx["plan"])]
    if PHONE.search(text) or _KONTAKT.search(text):
        err.append(where + ": bez telefonu, e-mailu a odkazu")
    return err


def _titul(r, ctx):
    from kresleni.vec import titul
    m = _TITUL.search(r.get("hotova_vec") or "")
    t = titul(m.group(1) if m else "", ctx["jazyk"])
    return t if t and not names(t, ctx["own"]) else None


def _text(slot, src, r, kind, ctx):
    lang = "sk" if ctx["jazyk"] == "sk" else "cs"
    if src == "ui":
        return slot["ui"][lang]
    if src == "ui:kind":
        return ui(kind, lang) or None
    if src == "plan:titul":
        return r.get("titul") or _titul(r, ctx)
    return ctx.get("znacka") if src == "znacka" else None


def _look(kind, platform):
    s = plocha(kind, platform)
    if not s["look"]:
        from obrazky_nabidka import LOOKS
        s["look"] = LOOKS["products"][kind]["preview"][0]
    return s


def _otevreny(x):
    return not isinstance(x, str) or not x.strip() or x.strip().startswith(DOPLN[:1])


def _kmeny(s):
    return {w[:5] for w in re.findall(r"[a-z]{4,}", plosne(str(s)))} - _OBECNE


def _uvaha(u, scena, where):
    """The reasoning comes first; the scene then shows the result it names, never generic manual work."""
    if not isinstance(u, dict) or any(_otevreny(u.get(k)) for k in UVAHA):
        return [where + ", uvaha: nejdřív vyplň %s, 4 krátké odpovědi" % ", ".join(UVAHA)]
    err = [where + ", uvaha %s: nejvýš %s" % (k, _slov(MAX["uvaha"])) for k in UVAHA if words([u[k]]) > MAX["uvaha"]]
    if isinstance(scena, str) and not {k[:4] for k in _kmeny(u["vysledek"])} & {k[:4] for k in _kmeny(scena)}:
        err.append("%s, scena: ukaž výsledek z uvaha.vysledek („%s“), ne obecnou ruční práci" % (where, u["vysledek"]))
    return err


def zaznam(w, ctx, where="obrázek"):
    """(errors, record or None): None = Claude left the place open, so the fallback draws it; errors = what to fix."""
    if not isinstance(w, dict) or _otevreny(w.get("scena")) or _otevreny(w.get("plocha")) and not _obrazovka(w.get("vzor")):
        return [], None
    err = _uvaha(w.get("uvaha"), w["scena"], where)
    vzor = "" if _otevreny(w.get("vzor")) else w["vzor"].strip()
    if vzor and vzor not in VZORY:
        err.append("%s, vzor: „%s“ neznám, napiš jeden z: %s, nebo nech prázdné" % (where, vzor, ", ".join(VZORY)))
    areas = []
    for i, t in enumerate(w.get("texty") if isinstance(w.get("texty"), list) else []):
        if not isinstance(t, dict) or _otevreny(t.get("kde")) or _otevreny(t.get("text")):
            continue
        e = chyby(t["kde"], {"max": MAX["kde"]}, ctx, "%s, texty %d kde" % (where, i + 1)) + chyby(
            t["text"], {"max": MAX["text"]}, ctx, "%s, texty %d" % (where, i + 1))
        err += e
        areas.append({"role": norm(t["kde"]).strip(), "text": norm(t["text"]).strip()})
    if words([a["text"] for a in areas]) > SLOV:
        err.append("%s: na obrázku nejvýš %s, zkrať texty" % (where, _slov(SLOV)))
    look = vzor or ("volna-recenze" if any(_RECENZE.search(a["text"] + " " + a["role"]) for a in areas) else "volna")
    pl, e = over(w.get("platforma"), look)
    err += ["%s, %s" % (where, x) for x in e]
    for k in ("plocha", "scena")[_otevreny(w.get("plocha")):]:  # the chosen platform may name the place; any other brand still fails
        err += chyby(bez(w[k], pl), {"max": MAX[k]}, ctx, "%s, %s" % (where, k))
    if err:
        return err, None
    if _otevreny(w.get("plocha")):
        return [], {"look": look, "areas": areas, "misto": "On screen, the finished result: %s." % norm(w["scena"]).strip().rstrip("."), "platforma": pl}
    zivot = (LOOKS["looks"].get(look) or {}).get("zivot")
    misto = "The %s: %s%s. %s, the finished result: %s" % ("moment" if zivot else "place", norm(w["plocha"]).strip().rstrip("."),
                                                      ", on " + pl if pl and bez(w["plocha"], pl) == w["plocha"] else "", "In the scene" if zivot else "On screen",
                                                      norm(w["scena"]).strip())
    return [], {"look": look, "areas": areas, "misto": misto.rstrip(".") + ".", "platforma": pl}


def _obrazovka(vzor):
    from kresleni.vec import VZOR
    return isinstance(vzor, str) and vzor.strip() in VZOR


def kresba(w, ctx):
    """{vzor (a screen preset or absent), texty [{role, text}]} of a passing record for kresleni.vec.nakresli, else {}."""
    z = zaznam(w, ctx)[1]
    return dict({"texty": z["areas"]}, **({"vzor": z["look"]} if _obrazovka(z["look"]) else {})) if z else {}


def otisk(w, ctx):
    """12 hex of a passing record (its photo re-buys when it changes), "" for the fallback."""
    z = zaznam(w, ctx)[1]
    return hashlib.sha256(json.dumps(z, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12] if z else ""


def obrazovka(r, kind, platform, ctx, w=None):
    """(look, areas, misto, platforma) of 1 way photo: Claude's record when it passes, else the kind's fallback screenshot."""
    z = zaznam(w, ctx)[1]
    if z:
        return z["look"], z["areas"], z["misto"], z["platforma"]
    s, got = _look(kind, platform), []
    for slot in s["slots"]:
        t = next((x for x in (_text(slot, src, r, kind, ctx) for src in slot["zdroj"]) if x), None)
        if t:
            got.append((slot, t))
    while words([t for sl, t in got if "ui" not in sl["zdroj"][0]]) > SLOV:
        got.remove(next(x for x in reversed(got) if "ui" not in x[0]["zdroj"][0]))
    return s["look"], [{"role": sl["role"], "text": t} for sl, t in got], "", None


def nacti(m):
    """The ways' records {n: record} from m/obrazovky.json; {} without it or when it is broken."""
    try:
        d = json.loads((Path(m) / SOUBOR).read_text(encoding="utf-8"))
        return {int(n): w for n, w in (d.get("zpusoby") or {}).items() if isinstance(w, dict)}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _prazdny():
    q = ("co děláš a s jakým AI nástrojem", "co klient dostane", "kde to klient vidí nebo používá", "jaký obrázek to tedy ukáže")
    return {"uvaha": {k: "%s: %s" % (DOPLN, t) for k, t in zip(UVAHA, q)},
            "platforma": "%s: skutečná platforma, kde výsledek žije (Airbnb, Sreality, Facebook…), nebo nech prázdné" % DOPLN,
            "plocha": "%s: místo nebo chvíle ze života, kde výsledek uvidí (např. „detail inzerátu bytu“, „workshop ve firmě“). "
                      "Nejvýš %s." % (DOPLN, _slov(MAX["plocha"])),
            "vzor": "%s: jeden z %s, nebo nech prázdné (= obrazovka). U obrazovky (např. telefon-hovor, agent-tok, chat-web-klient) "
                    "smí plocha zůstat prázdná." % (DOPLN, ", ".join(VZORY)),
            "scena": "%s: 1 až 2 věty, co je na obrázku, HOTOVÝ výsledek z uvahy. Nejvýš %s." % (DOPLN, _slov(MAX["scena"])),
            "texty": [{"kde": "%s: kde na obrazovce (např. „nadpis inzerátu“)" % DOPLN, "text": "%s: text, nejvýš %s" % (DOPLN, _slov(MAX["text"]))}
                      for _ in range(5)]}


def texty(m, zp, radky, ctx):
    """Writes m/obrazovky.json: every way's record with its facts, ✍ DOPLŇ where Claude has not decided yet, a filled one
    kept and checked. zp = [{n, nazev, druh, platforma}] in plan order; -> (0 = passed or only ✍ left, 1 = errors, Czech)."""
    m = Path(m)
    old, out, err, open_ = nacti(m), {}, [], 0
    for z, r in zip(zp, radky):
        was = old.get(z["n"]) or {}
        rec = {**_prazdny(), **was} if was.get("nazev") == z["nazev"] and isinstance(was.get("texty"), list) else _prazdny()
        e, ok = zaznam(rec, ctx, "možnost %d" % z["n"])
        err += e
        open_ += not ok and not e
        fallback = _look(z["druh"], z["platforma"])["look"]
        out[str(z["n"])] = dict({k: rec[k] for k in ("uvaha", "platforma", "plocha", "vzor", "scena", "texty") if k in rec}, nazev=z["nazev"],
                                z_planu=fakta(r), kdyz_nechas_prazdne=VZORY.get(fallback, fallback))
    m.mkdir(parents=True, exist_ok=True)
    from obrazky_moznosti import _zapis
    _zapis(m / SOUBOR, {"v": 2, "zpusoby": out})
    if err:
        return 1, "Obrázky možností takhle neprojdou, oprav je v %s:\n%s" % (m / SOUBOR, "\n".join(err))
    if open_:
        return 0, ("U %d možností chybí místo ✍ v %s: doplň podle references/texty-obrazku.md (fakta jsou v „z_planu“), pak "
                   "spusť --texty znovu. Co nedoplníš, nakreslí se podle druhu možnosti." % (open_, m / SOUBOR))
    return 0, "Obrázky možností prošly kontrolou."
