"""The ways of earning saved by K01-P07 (plan 2026-12-02 §8 row contract): 1 reader for the step check and both pages.

zpusoby(p) -> dict | None (p = cteni._Plan; None = no `<!-- cast: K01-P07 -->` chunk, an unmarked `#### 1.` is also a
P23 card) = {pole: {zacni|velky|maly|odlozit: [n]}, doporucene: [n], hlavni: n | None, cil: {castka, mena} | None,
stara: bool, radky: [{n, nazev, skupina, proc, hotova_vec, cim, ai, ty, druh: {plati, za_co, kudy} | None,
priklad: {n, jednotka, cena, mena, nabidka} | None, kdy: {pasmo, proc} | None}], varovani: [str]}.
A missing row is None, never guessed. stara (starsi.stary: no card has „Druh výdělku“): Přehled + headings only.
hlavni = the card whose heading is the „Jak budu vydělávat › Způsob“ text, never „Moje doporučení“ item 1.
kontrola(p) -> [(kod, line index, oprava)]: F-ZPUSOB-SKUPINA (also a „nižší“ way priced
above all „vyšší“ ones)/-DRUH/-PRIKLAD/-KDY/-NAZEV, [] for old-shape plans.
Share-only = „platforma“ in „Druh výdělku“ while the card's price rows hold no amount (only a share in %).
"""
import math
import re
from fractions import Fraction

from cteni import CISLA, MENA, MONEY, NUM, _money
from pocet import KUDY, PLATI, ZA_CO, _castka, _cislo, _f, _json
from radky import nadpis
from starsi import stary

P07 = "K01-P07"
SKUPINY = {"zacni": "Začni hned", "velky": "Velký projekt", "maly": "Malý přivýdělek", "odlozit": "Odložit"}
PASMA = ("do 1 měsíce", "za 1 až 3 měsíce", "za 3 až 6 měsíců", "za víc než 6 měsíců")
CENY = ("Za kolik to prodávají jiní", "Kolik za to platí platforma")
G5 = "Je to příklad tržeb před náklady a daněmi, ne garance."
_M = r"(?:%s) ?(?:%s)(?!\w)" % (NUM, MENA)
_KONEC = r" z nabídky „(?P<nab>[^“]+)“ výš\. %s$" % re.escape(G5)
PRIKLAD = re.compile(r"^Na cíl (?P<cil>%s) měsíčně potřebuješ asi (?P<n>[\d ]+) (?P<j>.+?) při ceně asi (?P<cena>%s) "
                     r"(?P<za>za měsíc|za kus|za zakázku|za 1 000 zhlédnutí)%s" % (_M, _M, _KONEC))
PRVNI = re.compile(r"^Na 1\. placenou zakázku nebo prodej stačí 1 (?P<j>.+?) za asi (?P<cena>%s)%s" % (_M, _KONEC))
KDY = re.compile(r"^(%s) \(odhad\), protože (.+)$" % "|".join(PASMA))
SKUP = re.compile(r"^(%s)(?:, protože (.+)|[.,].*)?$" % "|".join(SKUPINY.values()))
KARTA = re.compile(r"^(\d+)\.[ \t]+(.+)$")
VZOR_P = ("Na cíl <částka> <měna> měsíčně potřebuješ asi <N> <jednotka> při ceně asi <částka> <měna> <za měsíc|za kus|"
          "za zakázku|za 1 000 zhlédnutí> z nabídky „<název>“ výš. " + G5)


def _klic(s):
    return re.sub(r"[„“\"]", "", s).strip().rstrip(".").strip().casefold()


def _slov(s):
    return len((s or "").split())


def _karty(p, a, b):
    """[(n, nazev, heading index, {label: (line index, value)}, price text)] of the `#### N.` cards in a..b."""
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
            if ind == 0:
                rows.setdefault(lab, (k, v))
            if ind == 0 and lab.startswith(CENY):
                e = k + 1
                while e < j and (p.lines[e].startswith((" ", "\t")) or not p.lines[e].strip()):
                    e += 1
                ceny += p.lines[k:e]
        out.append((int(m.group(1)), m.group(2).strip(), i, rows, "\n".join(ceny)))
    return out


def _druh(v):
    parts = [x.strip().rstrip(".") for x in (v or "").split("·")]
    if len(parts) == 3 and parts[0] in PLATI and parts[1] in ZA_CO and parts[2] in KUDY:
        return dict(zip(("plati", "za_co", "kudy"), parts))
    return None


def _priklad(v):
    m = PRIKLAD.match(v or "") or PRVNI.match(v or "")
    if not m:
        return None
    cena, mena = _castka(m.group("cena"))
    n = _cislo(m.group("n")) if "n" in m.groupdict() else 1
    return {"n": _json(n), "jednotka": m.group("j"), "cena": _json(cena), "mena": mena, "nabidka": m.group("nab")}


def _prodej(v):
    m = PRIKLAD.match(v or "") or PRVNI.match(v or "")
    return _castka(m.group("cena")) if m and m.groupdict().get("za") != "za 1 000 zhlédnutí" else None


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


def _cil(p):
    gi, gv = p.row(p.part(CISLA), "Cíl měsíčně")
    if not _money(gv or "")[0]:
        gv = next((l for l in p.lines if "**Kolik chceš měsíčně vydělávat?**" in l), "")
    castka, mena = _castka(gv)
    return {"castka": _json(castka), "mena": mena} if castka else None


def _cteni(p):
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
    _, zpusob = p.row(jak, "Způsob") if jak else (None, None)
    hlavni = None
    if zpusob:
        want = _klic(zpusob)
        hit = [n for n, nazev, _, _, _ in karty if _klic(nazev) == want] or \
              [n for n, nazev, _, _, _ in karty if _klic(nazev) in want or want in _klic(nazev)]
        hlavni = hit[0] if len(hit) == 1 else None
        if hlavni is None:
            varovani.append("Způsob „%s“ z části „Jak budu vydělávat“ nemá kartu se stejným nadpisem." % zpusob)
    radky = []
    for n, nazev, _, rows, _ in karty:
        val = {lab: v for lab, (_, v) in rows.items()}
        s = SKUP.match(val.get("Skupina") or "")
        k = KDY.match(val.get("První peníze") or "")
        skupina = next((key for key, ns in pole.items() if n in ns), None) or \
            next((key for key, name in SKUPINY.items() if s and s.group(1) == name), None)
        radky.append({"n": n, "nazev": nazev, "skupina": skupina, "proc": s.group(2) if s else None,
                      "hotova_vec": val.get("Ukázka hotové věci"), "cim": val.get("Čím to uděláš nejsnáz"),
                      "ai": val.get("Co udělá AI"), "ty": val.get("Co uděláš ty"),
                      "druh": _druh(val.get("Druh výdělku")), "priklad": _priklad(val.get("Příklad")),
                      "kdy": {"pasmo": k.group(1), "proc": k.group(2)} if k else None})
    d = {"pole": pole, "doporucene": doporucene, "hlavni": hlavni, "cil": _cil(p), "stara": stara, "radky": radky,
         "varovani": varovani}
    return d, karty


def zpusoby(p):
    """The dict above, or None without a K01-P07 chunk."""
    found = _cteni(p)
    return found[0] if found else None


def _rozsah(goal, price, za, jednotka):
    """(lo, hi): N = goal ÷ price up, hi = lo up to 2 significant digits."""
    x = Fraction(goal) / Fraction(price) * (1000 if za == "za 1 000 zhlédnutí" and not jednotka.startswith("tisíc")
                                            else 1)
    lo = math.ceil(x)
    q = 10 ** max(0, len(str(lo)) - 2)
    return lo, math.ceil(Fraction(lo, q)) * q


def _priklad_kontrola(n, i, v, ceny, cil, out):
    def bad(oprava):
        out.append(("F-ZPUSOB-PRIKLAD", i, oprava))
    if "÷" in v or "=" in v:
        return bad("Příklad piš bez ÷ a =, jen větou: „%s“" % VZOR_P)
    m = PRIKLAD.match(v) or (None if cil else PRVNI.match(v))
    if not m:
        return bad("Příklad čísla %d piš přesně takto: „%s“" % (n, VZOR_P))
    if m.group("nab") not in ceny:
        bad("Nabídka „%s“ v řádcích „%s“ ani „%s“ této karty není: opiš název odtud." % ((m.group("nab"),) + CENY))
    if not cil or "cil" not in m.groupdict():
        return
    goal, gm = _castka(m.group("cil"))
    price, pm = _castka(m.group("cena"))
    if (goal, gm) != (Fraction(cil["castka"]), cil["mena"]):
        return bad("Cíl je %s %s: piš „Na cíl %s %s měsíčně …“." % ((_f(cil["castka"]), cil["mena"]) * 2))
    if pm != gm:
        return bad("Cenu v příkladu piš v měně cíle (%s), zhruba přepočtenou." % gm)
    got = _cislo(m.group("n"))
    lo, hi = _rozsah(goal, price, m.group("za"), m.group("j"))
    if not lo <= got <= hi:
        bad("Na cíl %s %s při ceně %s %s potřebuješ asi %s %s (%s ÷ %s, nahoru%s)." % (
            _f(goal), gm, _f(price), pm, _f(lo), m.group("j"), _f(goal), _f(price),
            "" if hi == lo else ", nejvýš %s" % _f(hi)))


def kontrola(p):
    """F-ZPUSOB findings with the expected value."""
    found = _cteni(p)
    if not found or found[0]["stara"]:
        return []
    d, karty = found
    out = []
    prodej = {n: _prodej(r.get("Příklad", (0, ""))[1]) for n, _, _, r, _ in karty}
    vic = [prodej[n] for k in ("zacni", "velky") for n in d["pole"][k] if prodej.get(n)]
    for n, nazev, hi, rows, ceny in karty:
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
        elif n in d["pole"]["maly"] + d["pole"]["odlozit"] and (c := prodej[n]) and \
                c[0] > max([x for x, m in vic if m == c[1]], default=c[0]):
            out.append(("F-ZPUSOB-SKUPINA", i, "Číslo %d stojí asi %s %s, víc než každý způsob ve skupinách s vyšším "
                        "výdělkem: dej ho v přehledu i v řádku „Skupina“ do skupiny „%s“." % (
                            n, _f(c[0]), c[1], SKUPINY["zacni" if n in d["pole"]["maly"] else "velky"])))
        i, v = rows.get("Druh výdělku", (hi, None))
        druh = _druh(v)
        if not druh:
            out.append(("F-ZPUSOB-DRUH", i, "Piš „- **Druh výdělku:** <kdo> · <za co> · <kudy>“: kdo z %s, za co z %s, "
                        "kudy z %s." % tuple(" | ".join(x) for x in (PLATI, ZA_CO, KUDY))))
        elif druh["plati"] == "platforma" and not MONEY.search(ceny):
            out.append(("F-ZPUSOB-DRUH", i, "Platforma tu platí jen podílem bez částky za kus, ten cíl nenese: do "
                        "„Druh výdělku“ dej placenou část s cenou, podíl nech v „Jak mi budou platit“ jako „navíc, do "
                        "cíle nepočítám“."))
        i, v = rows.get("Příklad", (hi, None))
        if v is None:
            out.append(("F-ZPUSOB-PRIKLAD", hi, "Přidej řádek „- **Příklad:** %s“" % VZOR_P))
        else:
            _priklad_kontrola(n, i, v, ceny, d["cil"], out)
        i, v = rows.get("První peníze", (hi, None))
        k = KDY.match(v or "")
        if not k or _slov(k.group(2)) > 10:
            out.append(("F-ZPUSOB-KDY", i, "Piš „- **První peníze:** <%s> (odhad), protože <důvod do 10 slov>“."
                        % "|".join(PASMA)))
    return out
