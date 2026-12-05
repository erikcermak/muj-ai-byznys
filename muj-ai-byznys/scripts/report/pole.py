"""The ways card's 2 pictures of the plan's 10 ways (plan 2026-12-02 kratka-verze §4.4): `graf(z)` the 4-field chart
(x výdělek, y náročnost) as an HTML/CSS 2×2 grid, chips in flow, and `tabulka(z, kdy)` the table of the ways (cards
below 900 px, pole.css). No SVG chart and no inline style: the CSP and the number trace read every chip as page text.

`z` is kontrola/zpusoby.py's dict (`cti`): {pole: {zacni|velky|maly|odlozit: [n]}, hlavni: n|None, radky: [{n, nazev, skupina, ai,
hotova_vec, priklad, cena, kdy, …}], stara, varovani}. „tvoje volba“ marks `hlavni`, never position 1. Coverage reads the
plan's Přehled itself (pokryti.pole) through the markup classes below: a field is `.pf.k-<key>`, a way is `.pc` (chart)
or `.zp-r` (table) holding `.zn` (number) and `.zt` (name); the main way adds `pc-on` / `zp-on`.
Fields and rows go in reading order (POLE, owner 2026-12-02): start now first, what can wait last; pole.css places the
fields 2×2 between 2 axes with arrows (harder fields on top), on a phone too, each field header saying what its place on the axes means.
"""
from .html import esc, inl

# The reader's field key -> (name, what its place on the axes means), in reading order (owner ruling 1, 2026-12-02).
POLE = (("zacni", "Začni hned", "Zvládneš hned a vyděláš víc"), ("maly", "Malý přivýdělek", "Zvládneš hned, vyděláš méně"),
        ("velky", "Velký projekt", "Musíš se víc učit, vyděláš víc"), ("odlozit", "Odložit", "Musíš se víc učit a vyděláš méně"))
NAME = {key: name for key, name, _ in POLE}
ORDER = {key: i for i, (key, _, _) in enumerate(POLE)}
SNADNE = ("zacni", "maly")
VIC = ("zacni", "velky")  # the výdělek axis: what a way can earn later (Potenciál), read from its field only
VOLBA = "tvoje volba"
SLOVA = {"Náročnost": ("Snadné", "Náročné"), "Potenciál": ("Nižší", "Vyšší")}  # the full page's meter words (low, high)
# Inline icons of the price and first-money criteria (lucide tag, calendar); path `d` only (kontrakt.json tags).
_SVG = '<svg class="zp-i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="%s"/></svg>'
ICON_CENA = _SVG % "M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4zM7.5 7.5h.01"
ICON_KDY = _SVG % "M8 2v4M16 2v4M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3 10h18"


def cti(text):
    """The ways dict of 1 plan from the one reader (kontrola/zpusoby.py, shared with the step check), or None."""
    from .verze import kontrola
    kontrola()
    import zpusoby  # noqa: E402
    from cteni import _Plan  # noqa: E402
    return zpusoby.zpusoby(_Plan(text.splitlines()))


def mista(text):
    """Where the buyers are per obor (kontrola/mista.py, the Rychlý check's reader too), or None."""
    from .verze import kontrola
    kontrola()
    import mista as m  # noqa: E402
    from cteni import _Plan  # noqa: E402
    return m.mista(_Plan(text.splitlines()))


def _rows(z):
    return {r["n"]: r for r in z.get("radky") or []}


def _chip(n, r, main):
    name = inl((r or {}).get("nazev") or "")
    tag = '<span class="pc-v">%s</span>' % VOLBA if main else ""
    return '<li class="pc%s"><span class="zn">%d</span> <span class="zt">%s</span>%s</li>' % (
        " pc-on" if main else "", n, name, tag)


def uvod(z):
    """The fixed page sentence before the chart (owner ruling 1): how many ways and in which order they are listed."""
    n = sum(len(v or []) for v in (z.get("pole") or {}).values())
    word = "způsob" if n == 1 else "způsoby" if 1 < n < 5 else "způsobů"
    return ('<p class="note pole-u">Tady máš %d %s, jak můžeš s AI vydělávat. Jsou seřazené od těch, se kterými můžeš začít '
            'hned a mít první přivýdělek, po ty, na které bude čas později.</p>' % (n, word))


def graf(z):
    """The intro sentence, then the 4-field chart: every way of `z["pole"]` as a numbered chip with its name inside its field."""
    by, main = _rows(z), z.get("hlavni")
    fields = []
    for key, name, desc in POLE:
        ns = (z.get("pole") or {}).get(key) or []
        chips = "".join(_chip(n, by.get(n), n == main) for n in ns)
        inner = '<ol class="pc-l">%s</ol>' % chips if chips else '<p class="pf-e">Sem nepatří žádný způsob.</p>'
        fields.append('<div class="pf k-%s"><p class="pf-h">%s</p><p class="pf-d">%s</p>%s</div>' % (key, name, desc, inner))
    return ('%s<div class="pole" role="group" aria-label="Kde je tvých %d způsobů">'
            '<p class="pole-ax pole-y1"><span>Musíš se víc učit</span></p><p class="pole-ax pole-y2"><span>Zvládneš hned</span></p>%s'
            '<p class="pole-ax pole-x1">Vyděláš méně</p><p class="pole-ax pole-x2">Vyděláš víc</p></div>'
            % (uvod(z), len(by), "".join(fields)))


def _meter(on, word):
    """A criterion as its word plus 2 marks, `on` of them filled: the word carries the meaning, the marks repeat it."""
    marks = "".join('<span class="zp-m%s"></span>' % (" zp-m1" if i < on else "") for i in range(2))
    return '<span class="zp-v"><span class="zp-mm" aria-hidden="true">%s</span><span class="zp-x">%s</span></span>' % (marks, word)


def _cena(c):
    """The door's price (cena_zpusobu.py) as the page shows it: the same text, a range or an open „od“ price without
    „asi“, its goal count; without a buyer-market number the labelled foreign price „jen pro srovnání“, else
    that the plan has none. A Slovak buyer (door `trh`) reads Slovak words."""
    if not c:
        return ""
    from .kratce_text import SLOVA, po_slovensku
    lang = "sk" if c.get("trh") == "Slovensko" else "cs"
    w = SLOVA[lang]
    if not c.get("text"):
        return esc(w["srovnani"] % po_slovensku(c["srovnani"], lang)) if c.get("srovnani") else esc(w["bez_ceny"])
    out = esc(c["text"]) if " až " in c["text"] or c.get("otevrena") else "asi %s" % esc(c["text"])
    out += " (%s)" % w["odhad"] if c.get("odhad") else ""
    if c.get("n") and c.get("jednotka"):
        out += '<span class="zp-s">%s</span>' % esc(w["na_cil"] % "%s%s %s" % (w["asi"], _cislo(c["n"]), po_slovensku(c["jednotka"], lang)))
    return out


def _cislo(x):
    """A number as the plan writes it (the calculator's formatter); a string stays as the plan wrote it."""
    from .verze import kontrola
    kontrola()
    from penize import f  # noqa: E402
    return esc(x) if isinstance(x, str) else f(x)


def kriteria(r, kdy=None):
    """The 4 criteria of 1 way (owner's word, 2026-12-02) as [(label, value)]: Cena and První peníze as markup, Náročnost
    and Potenciál as True for the hard / bigger end of their axis. A criterion without data is left out (ARCH-9);
    `kdy` (the calculator's first-money month) wins over the way's written band."""
    out = []
    cena = _cena(r.get("cena"))
    when = kdy or (r.get("kdy") or {}).get("pasmo")
    out += [("Cena", cena)] if cena else []
    out += [("První peníze", inl(when))] if when else []
    sk = r.get("skupina")
    if sk in NAME:
        out += [("Náročnost", sk not in SNADNE), ("Potenciál", sk in VIC)]
    return out


def poradi(z):
    """The ways in reading order: field as in POLE, then number (owner ruling 1)."""
    return sorted(z.get("radky") or [], key=lambda r: (ORDER.get(r.get("skupina"), len(POLE)), r["n"]))


def tabulka(z, kdy=None):
    """The ways as a table in reading order (field as in POLE, then number), each with what AI makes and its criteria
    (`kriteria`); a column no way fills (an older plan) is left out, a cell without data stays empty."""
    from .verze import kontrola
    kontrola()
    from karta_a import bez_formatu  # noqa: E402
    main = z.get("hlavni")
    cells = []
    for r in poradi(z):
        c = dict(kriteria(r, kdy if r["n"] == main else None))
        c["Co AI udělá"] = inl(r.get("ai") or bez_formatu(r.get("hotova_vec")) or "")
        c["Cena"] = ICON_CENA + c["Cena"] if c.get("Cena") else ""
        c["První peníze"] = ICON_KDY + c["První peníze"] if c.get("První peníze") else ""
        for k in SLOVA:
            c[k] = _meter(2 if c[k] else 1, SLOVA[k][c[k]]) if k in c else ""
        cells.append((r, c))
    cols = [h for h in ("Co AI udělá", "Cena", "První peníze", "Náročnost", "Potenciál") if any(c[h] for _, c in cells)]
    head = "".join('<th scope="col">%s</th>' % h for h in cols)
    body = ""
    for r, c in cells:
        on = r["n"] == main
        tds = "".join('<td class="zp-%s">%s</td>' % ("a" if h == "Co AI udělá" else "q",
                                                      '<span class="zp-k">%s</span>%s' % (h, c[h]) if c[h] else "")
                      for h in cols)
        body += ('<tr class="zp-r%s"><td class="zp-c"><span class="zn">%d</span></td><th scope="row" class="zp-h">'
                 '<span class="zt">%s</span>%s<span class="zp-g">%s</span></th>%s</tr>\n'
                 % (" zp-on" if on else "", r["n"], inl(r.get("nazev") or ""),
                    '<span class="pc-v">%s</span>' % VOLBA if on else "", NAME.get(r.get("skupina"), ""), tds))
    return ('<div class="zp-w"><table class="zp"><caption class="sr">Tvoje způsoby výdělku</caption><thead><tr>'
            '<th scope="col"><span class="sr">Číslo</span></th><th scope="col">Způsob</th>%s</tr></thead><tbody>\n%s'
            '</tbody></table></div>' % (head, body))
