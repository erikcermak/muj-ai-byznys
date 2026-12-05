"""Own Rychlý prices rounded by the rule of vlastni_ceny.py (plan 2026-12-03 P-1).

krok(cast_id, rs, p, posledni) -> (R lines of 1 step with its own prices rounded, 1× before any text is copied from
them; [(obor, new price)]). A price with a link, the goal, the buyer's loss and a saved 💰 block stay exact. On the last
round (`posledni`) a setup near its monthly amount is repaired (owner 2026-12-04). `p` = the plan without this step.
"""
import re
from itertools import product

from adresy import URL_RE
from cast import PREHLED
import cena_prepis
from pocet import _castka, _f
from radky import nadpis
import rychly_cena
from rychly_cenik import CAST, TVOJE, V_TABULCE, casti, srovnej
from rychly_karty import CASTKA, ROW, _blok, _cena_text, _useky, hodnoty
from rychly_nabidky import CENIK
from rychly_poctive import meze, meze_karty
from rychly_zapis import R
from rychly_zaver import START, TYDEN, VETA, hlavni
import skupiny
from tvary import KARTA as NABIDKA
from vlastni_ceny import cena, dolu, pod
from cena_cteni import CENY, _cil, kontext
from cena_radek import CENA_KUPCE
from cena_zpusobu import cena_zpusobu
from zpusoby import KARTA, P07

JEN_ODHAD = re.compile(r"\bodhad", re.I)
DUVOD = re.compile(r"\b(?:protože|pretože)\b")
PRESNE = re.compile(r"^(?:Kolik|Koľko) .*probl|^Hlavní problém|^Části$|^Co (?:to přinese|z toho má)|^Příklad$")
LAB = re.compile(r"^[^\w*„]*\*\*([^*]+?):\*\*")
HODIN = re.compile(r"^\(odhad: (?P<h>[\d, ]*\d hod[^\W\d_]*) × [^×]*?(?P<m> × 12)?\)$")


def _volby(skupiny_castek, mena, zle):
    """[{old: new}] per group of amounts that move together: the 1st choice (nearest, below, as written) that breaks no
    limit `zle` the written amounts keep."""
    blizko = lambda x: cena(x, mena)  # noqa: E731
    mozne = [[{x: fn(x) for x in xs} for fn in (blizko, lambda x: pod(x, mena) or x, lambda x: x)] for xs in skupiny_castek]
    puvodne = zle([m[2] for m in mozne])
    for ix in sorted(product(range(3), repeat=len(mozne)), key=sum):
        vyber = [m[i] for m, i in zip(mozne, ix)]
        if zle(vyber) <= puvodne:
            return vyber


def _vymen(line, mapa):
    """The line with each amount of `mapa` {old: new} in its new form; a line with a link stays."""
    if URL_RE.search(line):
        return line

    def jedna(m):
        lo, (hi, kde) = m.group(1), _castka(m.group(2))
        if kde != "Kč":
            return m.group(0)
        a = _castka("%s %s" % (lo, m.group(3)))[0] if lo else None
        x, y = mapa.get(a, a), mapa.get(hi, hi)
        if (x, y) == (a, hi) or (lo and x >= y):
            return m.group(0)
        return "%s%s %s" % (_f(x) + " až " if lo else "", _f(y), m.group(3))
    return CASTKA.sub(jedna, line)


def _odhad(lab, radky):
    """The amounts of a price row that is the model's own estimate: no link, „odhad“ in it. Any other price row: []."""
    text = "\n".join(r.line for r in radky)
    if not lab.startswith(CENY + (CENA_KUPCE,)) or not JEN_ODHAD.search(text) or URL_RE.search(text):
        return []
    return [_castka(x)[0] for m in CASTKA.finditer(DUVOD.split(text)[0]) if m.group(3) == "Kč"
            for x in ("%s Kč" % m.group(1) if m.group(1) else None, m.group(2)) if x]


def _odhady(block):
    return list(dict.fromkeys(x for lab, (i, _) in hodnoty(block).items() for x in _odhad(lab, block[i:_blok(block, i)])))


def _radky(block, mapa):
    """The block with `mapa` in every row but the exact ones (PRESNE and a price of somebody else)."""
    out, i = [], 0
    while i < len(block):
        row = ROW.match(block[i].line)
        end = _blok(block, i) if row else i + 1
        lab, kus = row.group(2) if row else "", block[i:end]
        presne = PRESNE.match(lab) or (lab.startswith(CENY) and not _odhad(lab, kus))
        out += kus if presne else [R(_vymen(r.line, mapa), r.src) for r in kus]
        i = end
    return out


def _karta(card, k):
    """(card, {old: new} of its price); the price is the door's (cena_zpusobu.py), never the anchor row."""
    castky, rows, cil = _odhady(card), hodnoty(card), k["cil"]
    c = cena_zpusobu(rows, _cena_text(card), k)
    hlavni_cena, za, b = c["od"] if c["text"] else None, c["za"], skupiny.body(rows.get("Body", (0, ""))[1])
    if hlavni_cena is None or c["mena"] != "Kč" or hlavni_cena not in castky:
        return card, {}
    vydelek = b["vydelek"][0] if b and not za.endswith("zhlédnutí") else 0
    dvere = lambda m: {"dvere"} if cena_zpusobu(hodnoty(_radky(card, m)), _cena_text(card), k)["vady"] else set()  # noqa: E731
    zle = lambda v: dvere(v[0]) | (meze_karty(v[0][hlavni_cena], cil["castka"], vydelek)  # noqa: E731
                                   if cil and cil["mena"] == "Kč" else set())  # rounding never breaks the door's caps
    mapa = _volby([castky], "Kč", zle)[0]
    return _radky(card, mapa), mapa


def _zpusoby(rs, p):
    k, out, prvni = kontext(p), [], {}
    cil = k["cil"]
    for a, b in _useky(rs):
        h = nadpis(rs[a].line)
        m = KARTA.match(h[1]) if h and h[0] == 4 else None
        block = rs[a:b]
        if m:
            block, mapa = _karta(block, k)
            prvni = mapa if m.group(1) == "1" else prvni
        elif prvni and h and h[1].endswith("Jak budu vydělávat"):
            block = _radky(block, {x: y for x, y in prvni.items() if not cil or x != cil["castka"]})
        out += block
    return out


def _poznamka(z):
    """A part's note without the sum its rounded value no longer equals."""
    m = HODIN.match(z)
    if not m:
        return "(odhad)" if "×" in z else z
    cas = "ušetreného času kupca" if "hodín" in m["h"] else "ušetřeného času kupce"
    return "(odhad: %s %s%s)" % (m["h"], cas, " každý měsíc" if m["m"] else "")


def _cenik(block, posledni=False):
    """(block, {old: new} of its price, (old, new) price | None) of 1 💰 block, short or saved; a price the grammar
    refuses stays for the check."""
    rows = hodnoty(block)
    kratky, k = "Cena" in rows, 3 if "Cena" in rows else 1
    at = rows["Cena"][0] if kratky else next((i for i, r in enumerate(block) if TVOJE.match(r.line)), None)
    radek = lambda b: (ROW if kratky else TVOJE).match(b[at].line) if at is not None else None  # noqa: E731
    c = rychly_cena.cena(radek(block).group(k)) if radek(block) else None
    if not c:
        return block, {}, None
    co = next((r.line for r in block if r.line.startswith("| **Co v něm je** |")), "")
    casti_c = [_castka(x[1] if kratky else x[2])[0] for x in (filter(None, casti(block)) if kratky else V_TABULCE.findall(co))]
    loss = next((rychly_cena.ztrata(v) for lab, (_, v) in rows.items() if re.match(r"(?:Kolik|Koľko) .*probl", lab)), None)
    loss = loss[0] if loss and loss[1] == c["mena"] else None
    zle = lambda j, mes, h: meze(j + 12 * mes, sum(h.get(x, x) for x in casti_c), loss, j, mes)  # noqa: E731
    mapa, hodnota = {}, {}
    if c["mena"] == "Kč" and kratky:
        def zle_v(v):
            nova = {x: y for g in v[:-1] for x, y in g.items()}
            return zle(nova.get(c["jednou"], 0), nova.get(c["mesicne"], 0), v[-1])
        *vyber, hodnota = _volby([[x] for x in {c["jednou"]: 1, c["mesicne"]: 1} if x] + [casti_c], "Kč", zle_v)
        mapa = {x: y for g in vyber for x, y in g.items()}
        block = _radky(block, {**{x: cena(x, "Kč") for x in _odhady(block)}, **mapa})
        a, b = (rows["Části"][0] + 1, _blok(block, rows["Části"][0])) if "Části" in rows else (0, 0)
        block = block[:a] + [R(_cast(r.line, hodnota), r.src) for r in block[a:b]] + block[b:]
    m = radek(block)
    old = rychly_cena.cena(m.group(k))
    new = _oprava(old, lambda j, mes: zle(j, mes, hodnota), "\n".join(r.line for r in block)) if posledni and old else None
    if not new:
        return block, mapa, None
    line = block[at].line
    out = _prose(block[:at] + [R(line[:m.start(k)] + new["text"] + line[m.end(k):], block[at].src)] + block[at + 1:],
                 old, new, {at})
    if not kratky and not srovnej(out)[1]:
        return block, mapa, None  # a hand-written table would keep the old amounts
    return out, mapa, (old, new)


def _oprava(c, zle, text):
    """A setup near monthly at the largest kept amount ≤ PRACE × monthly (0 under DOLU), if no new limit breaks."""
    if not rychly_cena.blizko(c["jednou"], c["mesicne"]):
        return None
    y = pod(c["mesicne"] * rychly_cena.PRACE, c["mena"])
    y = y if y >= c["mesicne"] * rychly_cena.DOLU else 0
    if not zle(y, c["mesicne"]) - {"blizko"} <= zle(c["jednou"], c["mesicne"]):
        return None
    t = rychly_cena.popis(y, c["mesicne"], c["mena"], "sk" if re.search(r"nastavenie|jednorazovo|mesačn|mesiac", text) else "cs")
    return dict(rychly_cena.cena(t), text=t)


def _prose(block, old, new, skip=()):
    """The block with the new price but in a link, a table, PRESNE, 🔥 and a price of somebody else."""
    out, i = [], 0
    while i < len(block):
        end = _blok(block, i) if ROW.match(block[i].line) else i + 1
        lab = (LAB.match(block[i].line) or [None, ""])[1]
        presne = i in skip or PRESNE.match(lab) or lab.startswith(CENY) or "🔥" in block[i].line
        out += block[i:end] if presne else [R(r.line if URL_RE.search(r.line) or r.line.startswith("|") else
                                              cena_prepis.prepis(r.line, old, new), r.src) for r in block[i:end]]
        i = end
    return out


def _cast(line, hodnota):
    """1 „Části“ line with its rounded value."""
    m = CAST.match(line)
    x, mena = _castka(m["c"]) if m else (None, None)
    if not m or mena != "Kč" or hodnota.get(x, x) == x:
        return line
    z = " " + _poznamka(m["z"]) if m["z"] else ""
    return "%s%s Kč%s" % (line[:m.start("c")], _f(hodnota[x]), z)


def _nabidky(rs, posledni):
    """The step of the 3 offers: each short block, and its price again in the 🏆 card; the buyer's loss (🔥) stays."""
    mapy, opravy, useky = {}, {}, []
    for a, b in _useky(rs):
        h, block = nadpis(rs[a].line), rs[a:b]
        m, k = CENIK.match(h[1]) if h else None, NABIDKA.match(rs[a].line)
        if m:
            block, mapy[m.group(1)], opravy[m.group(1)] = _cenik(block, posledni)
        useky.append((k["pismeno"] if k else None, block))
    out = []
    for L, block in useky:
        block = [r if not mapy.get(L) or "🔥" in r.line else R(_vymen(r.line, mapy[L]), r.src) for r in block]
        out += _prose(block, *opravy[L]) if opravy.get(L) else block
    return out, [(L, x[1]["text"]) for L, x in sorted(opravy.items()) if x]


def _start(rs, p):
    """„Plán v 1 větě“ and „Týden 1“: an amount that rounds to the saved price of the main offer."""
    rows = hodnoty(rs)
    c, cil = hlavni(p, rows.get("Hlavní obor", (0, ""))[1][:1] or None)["cena"], _cil(p)
    if not c or c["mena"] != "Kč":
        return rs
    ceny = {c["jednou"], c["mesicne"]} - {0}
    castky = {_castka(m.group(2))[0] for r in rs for m in CASTKA.finditer(r.line)} - ceny - {cil and cil["castka"]}
    mapa = {x: y for x in castky if cena(x, "Kč") != x for y in (cena(x, "Kč"), dolu(x, "Kč")) if y in ceny}
    out = list(rs)
    for i, r in enumerate(rs):
        if r.line.startswith("- **%s:**" % VETA) or TYDEN.match(r.line):
            for j in range(i, _blok(rs, i)):
                out[j] = R(_vymen(rs[j].line, mapa), rs[j].src)
    return out


def krok(cast_id, rs, p, posledni=False):
    if cast_id == "rychly-nabidky":
        return _nabidky(rs, posledni)
    return _zpusoby(rs, p) if cast_id == P07 else _start(rs, p) if cast_id in (START, PREHLED) else rs, []
