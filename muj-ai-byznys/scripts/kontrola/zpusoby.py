"""The ways of earning saved by K01-P07: 1 reader for the step check and both pages.

zpusoby(p) -> dict | None (p = cteni._Plan; None = no `<!-- cast: K01-P07 -->` chunk, an unmarked `#### 1.` is also a
P23 card) = {pole: {zacni|velky|maly|odlozit: [n]}, doporucene: [n], hlavni: n | None, cil: {castka, mena} | None,
stara: bool, radky: [{n, nazev, skupina, proc, druh: {plati, za_co, kudy} | None, priklad: cena_cteni._priklad,
kdy: {pasmo, proc} | None, + the text rows of karta_a.pole}], varovani: [str]}.
Missing row: None. stara (starsi.stary: no card has „Druh výdělku“): Přehled + headings only.
hlavni = the card titled as in „Jak budu vydělávat › Způsob“, volba = its „Proč“.
kontrola(p, rychly) -> [(kod, line index, oprava)]: F-ZPUSOB-SKUPINA (Úplný also a „nižší“ way priced over
all „vyšší“)/-DRUH/-PRIKLAD/-KDY/-NAZEV/-UKAZKA (karta_a)/-RADEK (karta_a)/-CENA (the door's), [] for old plans.
Share-only = „platforma“ in „Druh výdělku“, no amount in the price rows. Each row's `cena` = cena_zpusobu(), the door.
"""
import re
from fractions import Fraction

import karta_a
from cteni import MONEY
from pocet import KUDY, PLATI, ZA_CO, _castka, _cislo, _f
from radky import nadpis
from starsi import stary
from cena_cteni import CENY, PRIKLAD, PRVNI, G5, _druh, _klic, _priklad, _rozsah, castka_vety, kontext, prvni_veta
from cena_radek import CENA_KUPCE, VZOR_K
from cena_zpusobu import cena_zpusobu

P07 = "K01-P07"
SKUPINY = {"zacni": "Začni hned", "velky": "Velký projekt", "maly": "Malý přivýdělek", "odlozit": "Odložit"}
PASMA = ("do 1 měsíce", "za 1 až 3 měsíce", "za 3 až 6 měsíců", "za víc než 6 měsíců")
KDY = re.compile(r"^(%s) \(odhad\), protože (.+)$" % "|".join(PASMA))
SKUP = re.compile(r"^(%s)(?:, protože (.+)|[.,].*)?$" % "|".join(SKUPINY.values()))
KARTA = re.compile(r"^(\d+)\.[ \t]+(.+)$")
VZOR_P = ("Na cíl <částka> <měna> měsíčně potřebuješ asi <N> <jednotka> při ceně asi <částka> <měna> <za měsíc|za kus|"
          "za zakázku|za 1 000 zhlédnutí> z nabídky „<název>“ výš. " + G5)


def _slov(s):
    return len((s or "").split())


def _karty(p, a, b):
    """[(n, nazev, heading, {label: (line, value)}, price text)] of `#### N.` cards (rows: karta_a.pridej)."""
    out = []
    for i in range(a, b):
        h = nadpis(p.lines[i])
        m = KARTA.match(h[1]) if h and h[0] == 4 else None
        if not m:
            continue
        j = i + 1
        while j < b and not (nadpis(p.lines[j]) and nadpis(p.lines[j])[0] <= 4):
            j += 1
        rows, ceny = {}, []
        for k, ind, lab, v in p.rows((i + 1, j)):
            karta_a.pridej(p, rows, k, ind, lab, v, j)
            if ind == 0 and lab.startswith(CENY):
                e = k + 1
                while e < j and (p.lines[e].startswith((" ", "\t")) or not p.lines[e].strip()):
                    e += 1
                ceny += p.lines[k:e]
        out.append((int(m.group(1)), m.group(2).strip(), i, rows, "\n".join(ceny)))
    return out


def _prodej(v):
    p = _priklad(v)
    return (Fraction(str(p["cena"])), p["mena"]) if p and p["za"] != "za 1 000 zhlédnutí" else None


def _sekce(p, a, b, name):
    """(start, end) of `### name` in a..b, else None."""
    for i in range(a, b):
        h = nadpis(p.lines[i])
        if h and h[0] == 3 and re.sub(r"^[^\w]+", "", h[1]) == name:
            j = i + 1
            while j < b and not (nadpis(p.lines[j]) and nadpis(p.lines[j])[0] <= 3):
                j += 1
            return i, j
    return None


def _cteni(p, dukazy=None):
    span = p.chunk(P07)
    if not span:
        return None
    a, b = span
    pole = {k: [] for k in SKUPINY}
    for _, ind, lab, v in p.rows(span):
        key = next((k for k, name in SKUPINY.items() if lab.startswith(name)), None)
        if key and ind == 0:
            pole[key] = [int(x) for x in re.findall(r"\d+", v)]
    karty = _karty(p, a, b)
    rec = _sekce(p, a, b, "Moje doporučení")
    doporucene = [int(m.group(1)) for m in (re.match(r"^\d+\.\s+(?:\*\*)?Číslo (\d+)\b", p.lines[i])
                                            for i in range(*rec) if rec) if m] if rec else []
    stara = stary(P07, "#### 1.", [rows for _, _, _, rows, _ in karty])
    varovani = ["Starší tvar plánu: karty nemají řádky „Druh výdělku“, „Příklad“ a „První peníze“, tabulka ukáže "
                "jen skupiny a názvy."] if stara else []
    jak = _sekce(p, a, b, "Jak budu vydělávat")
    zpusob, volba = (p.row(jak, x)[1] if jak else None for x in ("Způsob", "Proč"))
    hlavni = None
    if zpusob:
        want = _klic(zpusob)
        hit = [n for n, nazev, _, _, _ in karty if _klic(nazev) == want] or \
              [n for n, nazev, _, _, _ in karty if _klic(nazev) in want or want in _klic(nazev)]
        hlavni = hit[0] if len(hit) == 1 else None
        if hlavni is None:
            varovani.append("Způsob „%s“ z části „Jak budu vydělávat“ nemá kartu se stejným nadpisem." % zpusob)
    radky, kx = [], kontext(p, dukazy)
    cil = kx["cil"]
    for n, nazev, _, rows, ceny in karty:
        val = {lab: v for lab, (_, v) in rows.items()}
        s = SKUP.match(val.get("Skupina") or "")
        k = KDY.match(val.get("První peníze") or "")
        skupina = next((key for key, ns in pole.items() if n in ns), None) or \
            next((key for key, name in SKUPINY.items() if s and s.group(1) == name), None)
        radky.append({"n": n, "nazev": nazev, "skupina": skupina, "proc": s.group(2) if s else None,
                      "druh": _druh(val.get("Druh výdělku")), "priklad": _priklad(val.get("Příklad")),
                      "kdy": {"pasmo": k.group(1), "proc": k.group(2)} if k else None, **karta_a.pole(rows, nazev),
                      "cena": None if stara else cena_zpusobu(rows, ceny, kx, nazev, n == hlavni)})  # pre-release-2: no price
    d = {"pole": pole, "doporucene": doporucene, "hlavni": hlavni, "volba": volba, "cil": cil, "stara": stara, "radky": radky,
         "varovani": varovani, "nova": kx["nova"], "trh": kx["trh"], "nabidky": [o["name"] for o in kx["nabidky"] if o["name"]]}
    return d, karty


def zpusoby(p, dukazy=None):
    found = _cteni(p, dukazy)
    return found[0] if found else None


def _priklad_kontrola(n, i, v, ceny, cil, out, rychly=False, cena=None, nabidky=()):
    def bad(oprava):
        out.append(("F-ZPUSOB-PRIKLAD", i, oprava))
    if "÷" in v or "=" in v:
        return bad("Příklad piš bez ÷ a =, jen větou: „%s“" % VZOR_P)
    m, w = PRIKLAD.match(v) or (None if cil else PRVNI.match(v)), None if cil else prvni_veta(cena)
    if not m or not (m.group("nab") or rychly or cena) or (w and castka_vety(v) != castka_vety(w)):  # code's, the door's
        return bad("Příklad čísla %d piš přesně takto: „%s“" % (n, w or VZOR_P))
    if m.group("nab") and m.group("nab") not in ceny and m.group("nab") not in nabidky:
        bad("Nabídka „%s“ v řádcích „%s“ ani „%s“ této karty není: opiš název odtud." % ((m.group("nab"),) + CENY))
    if not cil or "cil" not in m.groupdict():
        return
    goal, gm = _castka(m.group("cil"))
    price, pm = _castka(m.group("cena"))
    if (goal, gm) != (Fraction(cil["castka"]), cil["mena"]):
        return bad("Cíl je %s %s: piš „Na cíl %s %s měsíčně …“." % ((_f(cil["castka"]), cil["mena"]) * 2))
    if pm != gm:
        return bad("Cenu v příkladu piš v měně cíle (%s) z řádku „%s“, nikdy přepočtenou." % (gm, CENA_KUPCE))
    od = cena and (cena.get("k_cili") or cena.get("od"))
    if od and (price, m.group("za")) != (Fraction(od), cena["za"]):
        return bad("Příklad čísla %d počítej z ceny %s %s %s: kód ho při uložení napíše sám." % (n, _f(od), gm, cena["za"]))
    got = _cislo(m.group("n"))
    lo, hi = _rozsah(goal, price, m.group("za"), m.group("j"))
    if not lo <= got <= hi:
        bad("Na cíl %s %s při ceně %s %s potřebuješ asi %s %s (%s ÷ %s, nahoru%s)." % (
            _f(goal), gm, _f(price), pm, _f(lo), m.group("j"), _f(goal), _f(price),
            "" if hi == lo else ", nejvýš %s" % _f(hi)))


def kontrola(p, rychly=False, dukazy=None):
    """F-ZPUSOB findings; `dukazy` = the run's evidence rows, so a typed buyer-market price needs its saved page."""
    found = _cteni(p, dukazy)
    if not found or found[0]["stara"]:
        return []
    d, karty = found
    out = []
    prodej = {n: _prodej(r.get("Příklad", (0, ""))[1]) for n, _, _, r, _ in karty}
    vic = [prodej[n] for k in ("zacni", "velky") for n in d["pole"][k] if prodej.get(n)]
    for r, (n, nazev, hi, rows, ceny) in zip(d["radky"], karty):
        at = rows.get(CENA_KUPCE, rows.get(CENY[0], (hi,)))[0]
        out += [("F-ZPUSOB-CENA", at, "Číslo %d: %s" % (n, x)) for x in r["cena"]["vady"]]
        out += [("F-ZPUSOB-PASMO", at, "Číslo %d: %s" % (n, x)) for x in r["cena"]["varovani"]]
        if d["nova"] and CENA_KUPCE not in rows:  # TRH_KUPCE: written by code at save, so every card needs the row
            out.append(("F-ZPUSOB-CENA", at, "Číslo %d nemá cenu z trhu svého kupce: přidej %s" % (n, VZOR_K)))
        if _slov(nazev) > 9:
            out.append(("F-ZPUSOB-NAZEV", hi, "Nadpis čísla %d má %d slov: zkrať ho na nejvýš 9." % (n, _slov(nazev))))
        want = next((SKUPINY[k] for k, ns in d["pole"].items() if n in ns), None)
        i, v = rows.get("Skupina", (hi, None))
        s = re.match(r"^(%s), protože (.+)$" % "|".join(SKUPINY.values()), v or "")
        if want is None:
            out.append(("F-ZPUSOB-SKUPINA", hi, "Číslo %d chybí v přehledu: dej ho do 1 ze 4 skupin." % n))
        elif not s or s.group(1) != want or _slov(s.group(2)) > 14:
            out.append(("F-ZPUSOB-SKUPINA", i, "Číslo %d je v přehledu ve skupině „%s“: piš „- **Skupina:** %s, "
                        "protože <důvod do 14 slov>“." % (n, want, want)))
        elif not rychly and n in d["pole"]["maly"] + d["pole"]["odlozit"] and (c := prodej[n]) and \
                c[0] > max([x for x, m in vic if m == c[1]], default=c[0]):
            out.append(("F-ZPUSOB-SKUPINA", i, "Číslo %d stojí asi %s %s, víc než každý způsob ve skupinách s vyšším "
                        "výdělkem: dej ho v přehledu i v řádku „Skupina“ do skupiny „%s“." % (
                            n, _f(c[0]), c[1], SKUPINY["zacni" if n in d["pole"]["maly"] else "velky"])))
        out += karta_a.ukazka(rows) + karta_a.dvakrat(rows, n)
        i, v = rows.get("Druh výdělku", (hi, None))
        druh = _druh(v)
        if not druh and (v is not None or not rychly):  # Rychlý: main way only (skupiny.py)
            out.append(("F-ZPUSOB-DRUH", i, "Piš „- **Druh výdělku:** <kdo> · <za co> · <kudy>“: kdo z %s, za co z %s, "
                        "kudy z %s." % tuple(" | ".join(x) for x in (PLATI, ZA_CO, KUDY))))
        elif druh and druh["plati"] == "platforma" and not MONEY.search(ceny):
            out.append(("F-ZPUSOB-DRUH", i, "Platforma tu platí jen podílem bez částky za kus, ten cíl nenese: do "
                        "„Druh výdělku“ dej placenou část s cenou, podíl nech v „Jak mi budou platit“ jako „navíc, do "
                        "cíle nepočítám“."))
        i, v = rows.get("Příklad", (hi, None))
        if v is None and not rychly:  # Rychlý: rychly_kontrola.py
            out.append(("F-ZPUSOB-PRIKLAD", hi, "Přidej „- **Příklad:** %s“" % VZOR_P))
        elif v is not None:
            _priklad_kontrola(n, i, v, ceny, d["cil"], out, rychly, r["cena"] if d["nova"] else None, d["nabidky"])
        i, v = rows.get("První peníze", (hi, None))
        k = KDY.match(v or "")
        if not k or _slov(k.group(2)) > 10:
            out.append(("F-ZPUSOB-KDY", i, "Piš „- **První peníze:** <%s> (odhad), protože <důvod do 10 slov>“."
                        % "|".join(PASMA)))
    return out
