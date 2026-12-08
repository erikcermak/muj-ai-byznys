"""The 3 🏆 offers against each other and against the main way (plan 2026-12-03 item 8), both modes, via fakta.

kontrola(p) -> [(kod, line index, oprava)]: F-NABIDKA-NAZEV on a 🏆 heading whose first 3 words repeat an earlier 🏆 name;
F-NABIDKA-VEC on an offer's „Hotová věc“ (part „Moje nabídky“) whose kind (obrazky_druh) is none of the main way's kinds
(its name, „Ukázka hotové věci“ and the sold thing in „Jak ti zaplatí“), nor in the same old format family as one of
them (a PDF of games may be „tisk“). [] until the ways (not the old shape) and the offers are both in the plan.
F-NAZEV-CIZI (any plan) on a heading or „Příklad“ that reuses a seller's English product name (2+ words without
Czech letters, 1 of them English-looking, quoted in „Za kolik to prodávají jiní“): names in the plan are Czech or Slovak.
"""
import re

import karta_a  # noqa: F401  (puts scripts/ on the path for obrazky_druh)
import obrazky_druh
import zpusoby
from cast import PREHLED
from karty import karta
from radky import nadpis
from rychly_nabidky import OBOR


def _slova(nazev):
    return tuple(re.findall(r"\w+", nazev.lower())[:3])


CIZI = re.compile(r"„([A-Za-z0-9&'.+-]+(?: [A-Za-z0-9&'.+-]+)+)“")


ANGLICKY = re.compile(r"(?:ing|ness|ed|tion|tions|ship|ies|ful|less)$|^(?:services?|pack|sprint|starter|bundle|kit|growth|"
                      r"basic|premium|package|the|and|for|of|your|with|care|support|setup|plan|custom|done)$")


def _cizi(p):
    jmena = {m.casefold() for line in p.lines if "**Za kolik to prodávají jiní:**" in line for m in CIZI.findall(line)
             if any(ANGLICKY.search(w) for w in m.casefold().split())}
    out = []
    for i, line in enumerate(p.lines):
        if p.at.get(i) == PREHLED or not (nadpis(line) or "**Příklad:**" in line):
            continue
        jm = next((j for j in jmena if re.search(r"(?<!\w)%s(?!\w)" % re.escape(j), line.casefold())), None)
        if jm:
            out.append(("F-NAZEV-CIZI", i, "Řádek přebírá anglický název prodejce „%s“: dej český název podle výsledku, "
                        "který kupec dostane, nebo věc popiš česky." % jm))
    return out


def _hlavni(p):
    d = zpusoby.zpusoby(p)
    if not d or d["stara"] or not d["radky"]:
        return None
    n = d["hlavni"] or 1
    return next((r for r in d["radky"] if r["n"] == n), d["radky"][0])


def _veci(p):
    """{letter: (line index, „Hotová věc“ value)} from the „#### Obor X, …“ blocks of „Moje nabídky“."""
    out, cur, span = {}, None, p.part("Moje nabídky")
    for i in range(*span) if span else ():
        h = nadpis(p.lines[i])
        m = OBOR.match(h[1].partition(": „")[0]) if h and h[0] == 4 else None
        if m:
            cur = m.group(1)
        elif cur and cur not in out and "**Hotová věc:**" in p.lines[i]:
            out[cur] = (i, p.lines[i].partition("**Hotová věc:**")[2].strip())
    return out


def kontrola(p):
    way, karty = _hlavni(p), {}
    for i, line in enumerate(p.lines):
        m = karta(line) if nadpis(line) and p.at.get(i) != PREHLED else None
        if m and m["medaile"] == "🏆":
            karty.setdefault(m["pismeno"], (i, m["id"], m["nazev"]))
    if way is None or not karty:
        return _cizi(p)
    out, prvni = _cizi(p), {}
    for _, (i, cid, nazev) in sorted(karty.items()):
        drive = prvni.setdefault(_slova(nazev), cid)
        if drive != cid:
            out.append(("F-NABIDKA-NAZEV", i, "Název %s začíná stejnými 3 slovy jako %s: přepiš ho na výsledek, který "
                        "dostane jeho skupina, ne na druh věci." % (cid, drive)))
    prodej = (way["penize"] or {}).get("co") or way["plati"]
    platit = obrazky_druh.druh("", prodej) if prodej else way["kind"]
    smi = obrazky_druh.rodina({way["kind"], obrazky_druh.druh("", way["hotova_vec"] or ""), platit})
    for pismeno, (i, vec) in sorted(_veci(p).items()):
        cid, nazev = karty.get(pismeno, (None, pismeno, ""))[1:]
        kind = obrazky_druh.druh(nazev, vec)
        if kind not in smi:
            out.append(("F-NABIDKA-VEC", i, "Nabídka %s prodává „%s“, ale u možnosti %d „%s“ se platí takto: „%s“. "
                        "Druh „%s“ čtu z %s." % (cid, obrazky_druh.label(kind), way["n"], way["nazev"],
                                                (prodej or way["hotova_vec"] or "").rstrip("."), obrazky_druh.label(kind),
                                                _odkud(kind, cid, nazev, vec))))
    return out


def _odkud(kind, cid, nazev, vec):
    """Which text decided `kind` and its fix: a title-only kind keeps the title's result (F-NABIDKA-NAZEV)."""
    titul, radek = "názvu %s „%s“" % (cid, nazev), "řádku „**Hotová věc:** %s“" % vec
    slovo = "slovo, které zní jako jiná věc než ta placená"
    z_nazvu, z_radku = bool(nazev) and obrazky_druh.druh(nazev) == kind, obrazky_druh.druh("", vec) == kind
    if z_nazvu and not z_radku:
        return titul + ": v názvu nech výsledek pro skupinu a vyndej z něj " + slovo
    if z_radku and not z_nazvu or not nazev:
        return radek + ": přepiš ho na tu placenou věc, jen pro skupinu té nabídky"
    return "%s i %s: řádek přepiš na tu placenou věc, jen pro skupinu té nabídky, a z názvu vyndej %s" % (
        titul, radek, slovo)
