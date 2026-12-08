"""Rychlý, the last written step (plan 2026-12-02 G4): the model's short `rychly-start` text becomes the chunks `cisla`,
`rychly-start` and `prehled`. The model writes „Plán v 1 větě“, the inputs only it judges (VSTUPY, each with „odhad,
protože …“) and „Týden 1“'s first tasks; goal, hours, price, way and every „Hlavní věta“ come from the saved parts, the
counts from the calculator. A missing part gets no row.
"""
import datetime as dt
import json
import math
import re
from fractions import Fraction
from pathlib import Path

from cast import PREHLED
from cteni import SENTENCE_END, _Plan, _first_step
from pocet import MESICNE, TVARY, _castka, _f, _tvar
from radky import nadpis
from cena_prepis import prepis as _nova_cena
from rychly_cena import hodiny, popis
from rychly_karty import _blok, _tecka, hodnoty
from rychly_nabidky import OBOR, cena
from rychly_zapis import R
import ceny_trhu
import rychly_kapacita
from cena_cteni import _cil, hlavni_pismeno, trh_kupce

START = "rychly-start"
VETA = "Plán v 1 větě"
VSTUPY = ("Hodiny na 1 kus", "Kusy obsahu týdně", "Zobrazení na 1 kus", "Lidé na startu", "Noví lidé za měsíc", "1 platba z",
          "Zůstane průměrně", "Výdaje na start", "Výdaje měsíčně")
CLAUDE = json.loads((Path(__file__).parent / "fakta_stranky.json").read_text(encoding="utf-8"))["kurz_20_usd"]
KROKY = ("Přidám se do komunity AI Tvůrci.", "Naučím se pracovat s Claudem.", "S Claudem vytvořím ukázku „%s“.",
         "Oslovím prvního klienta pomocí AI.", "Začnu vydělávat.")
VNOR = re.compile(r"^[ \t]*(?:[-*•◦][ \t]+)?\*\*(.+?):\*\*[ \t]*(.*)$")
TYDEN = re.compile(r"^[ \t]*(?:[-*•][ \t]+)?\*\*Týden 1\b")
HLAVNI_VETY = (("Můj start", "Čeho chceš s AI do 90 dnů dosáhnout"), ("Jak budu vydělávat", "Konkrétně"),
               ("Moje 3 obory", "Co udělám"), ("Moje nabídky", "Nabídka a garance"), ("Moje ceny", "ceny"),
               ("Čísla mého byznysu", "Klienti do cíle"), ("Prvních 30 dní", "Hlavní obor, nabídka a cesta"))


def kratky(rs):
    """True for the short text (with „Plán v 1 větě“), False for a saved part copied back."""
    return any((VNOR.match(r.line) or [None, ""])[1] == VETA for r in rs)


def _vety(text):
    return SENTENCE_END.split(text.strip())[0]


def hlavni(p, want=None):
    """{letter, obor, name, cena, vec} of the main offer: `want` (the model's letter), else the lead."""
    out = {}
    span = p.part("Moje nabídky")
    for i in range(*span) if span else ():
        h = nadpis(p.lines[i])
        m = OBOR.match(h[1].partition(": „")[0]) if h and h[0] == 4 else None
        if m:
            out[m.group(1)] = {"letter": m.group(1), "obor": m.group(2), "name": h[1].partition(": „")[2].rstrip("“"),
                               "vec": ""}
            cur = out[m.group(1)]
        elif out and "**Hotová věc:**" in p.lines[i]:
            cur["vec"] = p.lines[i].partition("**Hotová věc:**")[2].partition("·")[2].strip(" .")
    lead = hlavni_pismeno(p.lines, {L: [x["name"]] for L, x in out.items()})
    o = out.get(want) or out.get(lead) or out.get("A") or dict(letter="A", obor="", name="", vec="")
    ceny = next((v for _, _, lab, v in p.rows(p.part("Moje ceny")) if re.match(r"%s, .*ceny$" % o["letter"], lab)), "")
    return dict(o, cena=cena(ceny.partition(", za 1. rok")[0]))


def _druh(p, c):
    """The plan's „Druh výdělku“; only its middle word follows the price when the two disagree."""
    _, v = p.row(p.part("Jak budu vydělávat"), "Druh výdělku")
    parts = [x.strip().rstrip(".") for x in (v or "").split("·")]
    if len(parts) != 3 or not c:
        return v
    if (parts[1] in MESICNE) != bool(c["mesicne"]):
        parts[1] = "služba měsíčně" if c["mesicne"] else "zakázka 1×"
    return " · ".join(parts)


def _cisla(p, o, vstupy, src):
    cil, c, druh = _cil(p), o["cena"], _druh(p, o["cena"])
    _, hod = p.row(p.part("Můj start"), "Kolik hodin týdně budeš svému byznysu věnovat")
    h = hodiny(hod)
    out = [R(x, src) for x in ("### Čísla mého byznysu", "- **Cíl měsíčně:** " + (
        "%s %s měsíčně" % (_f(cil["castka"]), cil["mena"]) if cil else "Nejdřív 1. placená zakázka, částku doplním potom"),
        "- **Z čeho počítám:** Ceny jsou z nabídky %s, hodiny z části „Můj start“." % o["letter"])]
    add = lambda lab, v, q=src: out.append(R("  - **%s:** %s" % (lab, v), q)) if v else None  # noqa: E731
    add("Druh výdělku", druh)
    mena = c["mena"] if c else cil["mena"] if cil else "Kč"
    if c:
        add("Cena po poplatcích", "%s %s %s (nabídka %s)" % (_f(c["mesicne"] or c["jednou"]), mena, "za měsíc"
                                                             if c["mesicne"] else "za kus", o["letter"]))
        add("Nastavení", "%s %s" % (_f(c["jednou"]), mena) if c["mesicne"] and c["jednou"] else "")
    add("Hodiny týdně", "%s, měsíčně %s" % (_f(h), _f(4 * h)) if h else "")
    for lab in VSTUPY:
        if lab in vstupy:
            add(lab, *vstupy[lab])
    if "Výdaje měsíčně" not in vstupy and mena in CLAUDE:
        add("Výdaje měsíčně", "%d %s (odhad, protože Claude Pro stojí od 20 USD měsíčně)" % (CLAUDE[mena], mena))
    if not c:
        return out
    jedna, tv = c["mesicne"] or c["jednou"], TVARY.get((druh or "").partition(" · ")[2].partition(" · ")[0],
                                                       TVARY["zakázka 1×"])
    veta = "Začínám 1 %s za %s %s." % ("klientem" if c["mesicne"] else "prodejem", _f(jedna), mena)
    if cil and cil["mena"] == mena:
        n = math.ceil(Fraction(cil["castka"]) / jedna)
        x = Fraction(cil["castka"]) / jedna
        veta = "%s %s ÷ %s %s = %s%s, tedy %d %s." % (_f(cil["castka"]), mena, _f(jedna), mena, "" if x.denominator == 1
                                                      else "asi ", _f(x), n, _tvar(n, tv))
    out.append(R("- **Klienti do cíle:** " + veta, src))
    veta = realny(cil, h, trh_kupce(p, cil))
    return out + ([R("- **Je cíl reálný:** " + veta, src)] if veta else [])


def realny(cil, h, trh):
    """The „not at the start“ sentence when the goal per hour (4 × weekly hours a month) tops the buyer market's
    „Hodina práce“; None when it fits or nothing compares."""
    pasmo = ceny_trhu.hodina(trh)
    if not (cil and h and pasmo and cil["mena"] == ceny_trhu.TRHY[trh][1]):
        return None
    hodina = Fraction(cil["castka"]) / (4 * h)
    return None if hodina <= pasmo[1] else (
        "Na začátek ne: za %s %s měsíčně potřebuješ asi %s %s za hodinu, běžná hodina práce je %s až %s %s, tak začni "
        "1. klientem a cíl zvedej s ním." % (_f(4 * h), "hodiny" if 4 * h < 5 else "hodin", _f(round(hodina)), cil["mena"],
                                              _f(pasmo[0]), _f(pasmo[1]), cil["mena"]))


def _krok1(ukoly):
    for r in ukoly:
        m = VNOR.match(r.line)
        text = (m.group(2) if m else re.sub(r"^[ \t]*(?:[-*•◦][ \t]+)?", "", r.line)).split("**Hotovo")[0]
        text = text.partition("Hotovo, když")[0].strip()
        if text:
            return _vety(text), r.src
    return "", None


def _start(p, o, tyden, src, dnes):
    krok, ksrc = _krok1(tyden[1:])
    druh = (_druh(p, o["cena"]) or "").split(" · ")
    cesta = druh[2].rstrip(".") if len(druh) == 3 else ""
    stav = "**Stav:** hotové části: všechny. Hlavní obor: %s, %s.%s Upraveno %d. %d. %d." % (
        o["letter"], o["obor"], " Můj 1. krok: %s" % _tecka(krok) if krok else "", dnes.day, dnes.month, dnes.year)
    hl = "- **Hlavní obor, nabídka a cesta:** Hlavní obor je %s, %s, nabídka „%s“%s." % (
        o["letter"], o["obor"], o["name"], " a cesta k zákazníkům: %s" % cesta if cesta else "")
    out = [R(stav, src if ksrc is None else ksrc), R("", src), R("### Prvních 30 dní", src), R(hl, src)] + tyden
    out.append(R("- **Kroky:**", src))
    return out + [R("  %d. %s" % (n, k % (o["vec"] or "hotová věc z nabídky") if "%s" in k else k), src)
                  for n, k in enumerate(KROKY, 1)]


def _hlavni_veta(p, name, label, main):
    span = p.part(name)
    pis = dict(p.lettered(span)) if span else {}
    for i, _, lab, v in p.rows(span):
        mine = pis.get(i) in (None, main) or name not in ("Moje 3 obory", "Moje nabídky", "Moje ceny")
        if v and mine and (lab == label or (label == "ceny" and re.match(r"%s, .*ceny$" % main, lab))):
            return _vety(v)
    return None


def prehled(veta, src, p, krok=None):
    """Chunk `prehled`: the model's sentence, the first step and each saved part's „Hlavní věta“."""
    main = p.main_letter() or "A"
    krok = _first_step(p)[1] or krok or next((m.group(1) for m in (re.search(
        r"Můj 1\. krok: (.+?)(?: Upraveno .*)?$", x) for x in p.lines if x.startswith("**Stav:**")) if m), "")
    out = [R("### 📋 Můj plán na 1 pohled", src)] + ([R("- **%s:** %s" % (VETA, veta), src)] if veta else [])
    out += [R("- **První krok:** " + krok, src)] if krok else []
    jak = [("Jak budu vydělávat", "Způsob")]
    for name, label in HLAVNI_VETY:
        v = _hlavni_veta(p, name, label, main) or (_hlavni_veta(p, *jak[0], main) if name == jak[0][0] else None)
        out += [R("- **Hlavní věta · %s:** %s" % (name, v), src)] if v else []
    return out


def rozdel(rs, lines, dnes=None):
    """[(chunk id, R lines)] of the 3 last chunks from the short text; `lines`: the plan without them."""
    p, rows = _Plan(lines), {}
    for r in rs:
        m = VNOR.match(r.line)
        if m:
            rows.setdefault(m.group(1), (m.group(2).strip(), r.src))
    at = next((i for i, r in enumerate(rs) if TYDEN.match(r.line)), None)
    veta, src = rows.get(VETA, ("", rs[0].src if rs else 0))
    tyden = []
    if at is not None:
        end = _blok(rs, at)
        tyden = [R("- **" + rs[at].line.partition("**")[2], rs[at].src)] + [r for r in rs[at + 1:end] if r.line.strip()]
    o = hlavni(p, rows.get("Hlavní obor", ("", 0))[0][:1])
    if h := rychly_kapacita.hodiny(p, o["letter"]):  # the main offer's 💰 „Hodiny na 1 klienta“ wins
        rows["Hodiny na 1 kus"] = (h, src)
    cisla = _cisla(p, o, rows, src)
    start = _start(p, o, tyden, src, dnes or dt.date.today())
    full = lines + [""] + ["<!-- cast: cisla -->"] + [r.line for r in cisla] + ["<!-- cast: %s -->" % START] + [
        r.line for r in start]
    return [("cisla", cisla), (START, start), (PREHLED, prehled(veta, src, _Plan(full), _krok1(tyden[1:])[0]))]


def znovu(lines, casti):
    """rozdel() again from the saved chunks `casti` = {id: lines} (`lines` = the plan without them), inputs and tasks
    kept: a new goal, hours, offer or price reaches every number; a hand-written „Prvních 30 dní“ stays."""
    start, cisla = casti[START], casti["cisla"]
    main = next((m.group(1) for m in (re.search(r"Hlavní obor: ([A-Z])\b", x) for x in start) if m), "A")
    rows = {m.group(1): m.group(2) for m in map(VNOR.match, cisla) if m}
    new, amount = hlavni(_Plan(lines), main)["cena"], lambda lab: _castka(rows.get(lab))[0] or 0
    mes = "za měsíc" in rows.get("Cena po poplatcích", "")
    raw = re.match(r"[^(]*?(?= za (?:měsíc|kus))", rows.get("Cena po poplatcích", ""))
    x, mena = _castka(raw.group(0)) if raw else (None, None)
    old = cena(popis(amount("Nastavení") if mes else x, x if mes else 0, mena, kus=not mes)) if x else None
    at = next((i for i, x in enumerate(start) if TYDEN.match(x)), None)
    rucni = at is None or any(re.match(r"^- \*\*(?!Hlavní obor, |Týden 1|Kroky:)", x) for x in start)
    tyden = [] if at is None else [start[at]] + [x for x in start[at + 1:_blok([R(x, 0) for x in start], at)] if x.strip()]
    text = ["- **%s:** %s" % (VETA, veta([R(x, 0) for x in casti[PREHLED]])[0]), "- **Hlavní obor:** " + main]
    text += ["- **%s:** %s" % (k, rows[k]) for k in VSTUPY if k in rows] + tyden
    out = rozdel([R(_nova_cena(x, old, new), i) for i, x in enumerate(text)], lines)
    return [x for x in out if not (rucni and x[0] == START)]


def veta(rs):
    """(sentence, src) of „Plán v 1 větě“ in a prehled text."""
    return next(((v, rs[i].src) for lab, (i, v) in hodnoty(rs).items() if lab == VETA), ("", 0))
