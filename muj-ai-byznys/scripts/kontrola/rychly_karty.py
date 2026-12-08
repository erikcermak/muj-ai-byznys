"""Rychlý K01-P07: the repeats of the 10 ways written by code (plan 2026-12-02 G1, G2). The model writes the compact
card of rychly.md; `rozvin(rs, p)` (rs = rychly_zapis.R lines, p = cteni._Plan with „Můj start“) adds what the readers
need: the `Skupina` row and „### Přehled“ from Body, „Jak získáš zákazníky a peníze“ around its sub-rows, the „Příklad“
sentence from the goal and the card's price, „### Moje doporučení“ (ways 1–3) and the rows „### Jak budu vydělávat“
repeats from the main card. Cards 2–10 go in group order first (skupiny.serad). A row the model wrote stays, except
Skupina, Přehled and Příklad, which are always counted again, so the saved text goes through unchanged (idempotent).
An amount is only ever copied, never made up.
"""
import re

import ceny_trhu
from cteni import MENA, NUM, _Plan
from karta_a import POD
from pocet import _castka, _cislo, _f
from radky import nadpis
from rychly_zapis import R, spoj
import skupiny
from cena_cteni import CENY, G5, PRIKLAD, TRH_KUPCE, _druh, _rozsah, kontext, prvni_veta
from cena_radek import CENA_KUPCE, s_datem
from cena_zpusobu import cena_zpusobu
from zpusoby import KARTA

JAK = "Jak získáš zákazníky a peníze"
ROW = re.compile(r"^([-*•])[ \t]+\*\*(.+?):\*\*[ \t]*(.*)$")
CASTKA = re.compile(r"(?:(%s) až )?((?:%s) ?(%s))(?!\w)" % (NUM, NUM, MENA))


def _tvar(n, t):
    return t[0] if n == 1 else t[1] if 2 <= n <= 4 else t[2]


def _useky(rs, level=4):
    """[(start, end)] of the text between headings of `level` or higher."""
    heads = [i for i, r in enumerate(rs) if nadpis(r.line) and nadpis(r.line)[0] <= level]
    return [(a, b) for a, b in zip([0] + heads, heads + [len(rs)]) if b > a]


def sekce(rs, name):
    """(start, end) of `### name` in rs, else None."""
    for a, b in _useky(rs, 3):
        h = nadpis(rs[a].line)
        if h and h[0] == 3 and h[1].endswith(name):
            return a, b
    return None


def hodnoty(rs):
    """{label: (index, value)} of the top rows of a block."""
    out = {}
    for i, r in enumerate(rs):
        m = ROW.match(r.line)
        if m:
            out.setdefault(m.group(2), (i, m.group(3)))
    return out


def _blok(rs, i):
    """Index after row i and the more indented lines under it."""
    j = i + 1
    while j < len(rs) and rs[j].line.startswith((" ", "\t")):
        j += 1
    return j


def _cena_text(card):
    out = []
    for lab, (i, _) in hodnoty(card).items():
        if lab.startswith(CENY):
            out += [r.line for r in card[i:_blok(card, i)]]
    return "\n".join(out)


def tabulka(card, k, dukazy=()):
    """The card with every CENA_KUPCE row written out: a short „<služba> · <trh>“ row from the price table (ceny_trhu)
    as price, market, service, links and date, an accepted page row with its evidence date (cena_radek.s_datem); any
    other row stays as written, so a saved card goes through unchanged."""
    druh = _druh(hodnoty(card).get("Druh výdělku", (0, None))[1])
    for i in reversed([i for i, r in enumerate(card) if (m := ROW.match(r.line)) and m.group(2) == CENA_KUPCE]):
        v = ROW.match(card[i].line).group(3)
        kusy = [x.strip() for x in v.split(" · ")]
        r = ceny_trhu.najdi(kusy[0], k["trh"]) if len(kusy) == 2 and kusy[1] == k["trh"] else None
        new = s_datem(v, k, druh and druh["kudy"], dukazy) if not r else "%s · %s · tabulka „%s“ %s, viděno %s" % (
            r["text"], k["trh"], r["sluzba"], " ".join(r["odkazy"]), ceny_trhu.videno(r))
        if new != v:
            card = card[:i] + [R("- **%s:** %s" % (CENA_KUPCE, new), card[i].src)] + card[_blok(card, i):]
    return card


def _sedi(veta, raw, za, nab, cil):
    """True when the written sentence already holds this goal, price, count and source."""
    m = PRIKLAD.match(veta) if cil else None
    if not m or (m["cena"], m["za"], m["nab"]) != (raw, za, nab):
        return False
    lo, hi = _rozsah(cil["castka"], _castka(raw)[0], za, m["j"])
    return _castka(m["cil"]) == (cil["castka"], cil["mena"]) and lo <= _cislo(m["n"]) <= hi


def priklad(card, k, hlavni=False):
    """The „Příklad“ sentence of 1 card from the door's price (cena_zpusobu.py; a goal: its low end), or None when
    the door has no number. The anchor row CENY[0] never gives it. k = cena_cteni.kontext(plan)."""
    rows, text = hodnoty(card), _cena_text(card)
    h = nadpis(card[0].line) if card else None
    nazev = KARTA.match(h[1]).group(2).strip() if h and KARTA.match(h[1]) else None
    c = cena_zpusobu(rows, text, k, nazev, hlavni)
    if not c["text"] or not c["od"] or c["za"] == "za 1 000 zhlédnutí" or (k["cil"] and not c["n"]):
        return None
    cil, za = k["cil"], c["za"]
    raw = "%s %s" % (_f(c["k_cili"]), cil["mena"]) if c.get("k_cili") and cil else "%s %s" % (_f(c["od"]), c["mena"])
    nab = c.get("nazev_nabidky") if c["zdroj"] == "nabidka" else None
    stary = rows.get("Příklad", (0, ""))[1]
    zdroj = "z nabídky „%s“ níž" % nab if nab else "z odhadu výš" if c["odhad"] else "z ceny výš"
    if _sedi(stary, raw, za, nab, cil) and zdroj + ". " in stary:
        return stary
    if not cil:  # what 1 client pays, as the slider's 1st row
        return prvni_veta(c)
    return "Na cíl %s %s měsíčně potřebuješ asi %s %s při ceně asi %s %s %s. %s" % (
        _f(cil["castka"]), cil["mena"], _f(c["n"]), c["jednotka"], raw, za, zdroj, G5)


def _obal(card):
    """The card with its top „Jak ti zaplatí“ / „Pro koho“ / „Hlavní problém“ rows under JAK."""
    rows = hodnoty(card)
    pod = [rows[x][0] for x in POD if x in rows]
    if not pod or any(lab.startswith(JAK) for lab in rows):
        return card
    first = min(pod)
    inner = [R("  - ◦ " + re.sub(r"^[ \t]*[-*•][ \t]+", "", card[i].line), card[i].src) for i in sorted(pod)]
    return card[:first] + [R("- **%s:**" % JAK, card[first].src)] + inner + [
        r for i, r in enumerate(card[first:], first) if i not in pod]


def _karta(card, k, hlavni=False, obal=True, dukazy=()):
    card = tabulka(_obal(card) if obal else card, k, dukazy)
    veta = priklad(card, k, hlavni)
    rows = hodnoty(card)
    src = next((card[i].src for lab, (i, _) in rows.items() if lab.startswith(CENY + (CENA_KUPCE,))), card[0].src)
    if "Příklad" in rows:  # always counted again: a sentence without a door price goes
        a = rows["Příklad"][0]
        card = card[:a] + card[_blok(card, a):]
        rows = hodnoty(card)
    if veta:
        last = max((_blok(card, i) for i, _ in rows.values()), default=len(card))
        at = rows["První peníze"][0] if "První peníze" in rows else last
        card = card[:at] + [R("- **Příklad:** " + veta, src)] + card[at:]
    return card


def _karty(rs):
    """{n: (title, card lines)}."""
    out = {}
    for a, b in _useky(rs):
        h = nadpis(rs[a].line)
        m = KARTA.match(h[1]) if h and h[0] == 4 else None
        if m:
            out[int(m.group(1))] = (m.group(2).strip(), rs[a:b])
    return out


def _velke(s):
    return s[:1].upper() + s[1:]


def _tecka(s):
    return s if s.endswith((".", "!", "?")) else s + "."


def _doporuceni(karty):
    out = [R("### Moje doporučení", karty[1][1][0].src)]
    for k, n in enumerate(x for x in (1, 2, 3) if x in karty):
        title, card = karty[n]
        rows = hodnoty(card)
        b = skupiny.body(rows.get("Body", (0, ""))[1])
        co = rows.get("Co to je", (0, ""))[1]
        src = card[rows["Body"][0]].src if b else card[0].src
        out.append(R("%d. Číslo %d, %s. %s" % (k + 1, n, title.rstrip("."), _tecka(co)) if co else
                     "%d. Číslo %d, %s." % (k + 1, n, title.rstrip(".")), card[0].src))
        out += [R("  ◦ " + _tecka(_velke(b[x][1])), src) for x in ("vyhoda", "poptavka")] if b else []
    return out + [R("", out[0].src)]


def _hlavni(rows, karty):
    want = rows.get("Způsob", (0, ""))[1].strip("„“. ").casefold()
    return next((n for n, (t, _) in karty.items() if t.strip("„“. ").casefold() == want), 1)


def _jak(rs, karty, p):
    """rs with the missing rows of „### Jak budu vydělávat“ copied from the main card."""
    span = sekce(rs, "Jak budu vydělávat")
    if span is None or 1 not in karty:
        return rs
    a, b = span
    rows = hodnoty(rs[a:b])
    n = _hlavni(rows, karty)
    title, card = karty[n]
    cr = hodnoty(card)
    sub = dict(re.findall(r"\*\*(%s):\*\*[ \t]*(.*)" % "|".join(POD), spoj(card)))
    _, hod = p.row(p.part("Můj start"), "Kolik hodin týdně budeš svému byznysu věnovat")
    ceny = next((v for lab, (_, v) in cr.items() if lab.startswith(CENY) and v), None)
    dalsi = [karty[x][0] for x in (1, 2, 3) if x in karty and x != n]
    new = [("Způsob", title), ("Jak mi budou platit", sub.get("Jak ti zaplatí")),
           ("Druh výdělku", cr.get("Druh výdělku", (0, None))[1]), (CENY[0], ceny), ("Hodiny týdně", hod),
           ("Na později", _tecka(" · ".join(dalsi)) if dalsi else None)]
    end = b
    while end > a + 1 and not rs[end - 1].line.strip():
        end -= 1
    add = [R("- **%s:** %s" % (lab, v), card[cr[lab][0]].src if lab in cr else rs[a].src)
           for lab, v in new if v and lab not in rows and not any(x.startswith(lab) for x in rows)]
    first = [r for r in add if r.line.startswith("- **Způsob:**")]
    rest = [r for r in add if r not in first]
    return rs[:a + 1] + first + rs[a + 1:end] + rest + rs[end:]


def _oznac(rs, k):
    """rs with the TRH_KUPCE row last in „### Jak budu vydělávat“: the buyer's market, and the mark of a priced plan."""
    span = sekce(rs, "Jak budu vydělávat")
    if span is None or TRH_KUPCE in hodnoty(rs[span[0]:span[1]]):
        return rs
    end = span[1]
    while end > span[0] + 1 and not rs[end - 1].line.strip():
        end -= 1
    return rs[:end] + [R("- **%s:** %s" % (TRH_KUPCE, k["trh"]), rs[end - 1].src)] + rs[end:]


def uplny(rs, p, dukazy=()):
    """Úplný K01-P07 as it is saved: the model's text, only the price rows code owns (the CENA_KUPCE table row written
    out, „Příklad“ from the door on a card with that row) and TRH_KUPCE. dukazy = the run's evidence rows (tabulka)."""
    k = kontext(p if isinstance(p, _Plan) else _Plan([]))
    out = []
    for a, b in _useky(rs):
        h = nadpis(rs[a].line)
        m = KARTA.match(h[1]) if h and h[0] == 4 else None
        out += _karta(rs[a:b], k, False, False, dukazy) if m and CENA_KUPCE in hodnoty(rs[a:b]) else rs[a:b]
    return _oznac(out, k)


def _serad(rs):
    """rs with the cards in group order (skupiny.serad); a moved card's number follows it outside the cards, and
    „Moje doporučení“ is written again from the new ways 1–3."""
    rs, mapa = skupiny.serad(rs)
    if not mapa:
        return rs
    karty = {i for a, b in _useky(rs) if (h := nadpis(rs[a].line)) and h[0] == 4 and KARTA.match(h[1])
             for i in range(a, b)}
    rec = sekce(rs, "Moje doporučení")
    pryc = set(range(*rec)) - karty if rec else set()  # sekce() runs past #### cards
    return [r if i in karty else R(skupiny.precisluj(r.line, mapa), r.src) for i, r in enumerate(rs) if i not in pryc]


def rozvin(rs, p, dukazy=()):
    """The R lines of K01-P07 as it is saved; see the module docblock. p = the plan without K01-P07; dukazy: uplny."""
    rs = skupiny.prepis_radky(_serad(rs))
    k = kontext(p if isinstance(p, _Plan) else _Plan([]))
    karty = _karty(rs)
    jak = sekce(rs, "Jak budu vydělávat")
    n_hlavni = _hlavni(hodnoty(rs[jak[0]:jak[1]]), karty) if jak and karty else 1
    out = []
    for a, b in _useky(rs):
        h = nadpis(rs[a].line)
        m = KARTA.match(h[1]) if h and h[0] == 4 else None
        out += _karta(rs[a:b], k, int(m.group(1)) == n_hlavni, True, dukazy) if m else rs[a:b]
    karty = _karty(out)
    jak = sekce(out, "Jak budu vydělávat")
    if 1 in karty and sekce(out, "Moje doporučení") is None:
        at = jak[0] if jak else len(out)
        out = out[:at] + _doporuceni(karty) + out[at:]
    return _oznac(_jak(out, karty, p), k)
