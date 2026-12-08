"""The notes under a way card's 💰 price (plan 2026-12-08): the main card says which offer on the page its price is and how
the other offers are paid (odkud), every other card with its own number that the offers sell the main way (pod_cenou).
`ma_cislo(r)` = the card shows its own number: also the offers lead's test for „Ostatní možnosti mají vlastní cenu“.
"""
from .html import esc
from .verze import kontrola

kontrola()
import rychly_cena  # noqa: E402  the period words of an offer's price


def ma_cislo(r):
    return bool(r.get("plus") and r.get("cislo"))


def odkud(r, obory, t):
    """The main card's note under its price: the offer on the page it comes from, then per other period the offers
    paid so (rychly_cena.rytmus); "" when the price is no offer's on the page."""
    ceny, L, lang = {o["letter"]: o.get("cena") for o in obory or []}, r.get("nabidka"), t["jazyk"]
    if L not in ceny:
        return ""
    ryt = lambda c: rychly_cena.rytmus(c["once"], c["monthly"], lang, c["kus"]) if c else ""  # noqa: E731
    skup = {}
    for x in sorted(ceny):
        if x != L and ryt(ceny[x]) not in ("", ryt(ceny[L])):
            skup.setdefault(ryt(ceny[x]), []).append(x)
    a = " %s " % rychly_cena.SLOVA[lang]["a"]
    vety = [esc(t["z_nabidky"]) % ('<a href="#nabidka-%s">%s</a>' % (L.lower(), esc(t["nabidky_x"] % L)))] + [
        esc(t["plati_se"][len(xs) > 1] % ((", ".join(xs[:-1]) + a if xs[1:] else "") + xs[-1], s)) for s, xs in skup.items()]
    return '<span class="sm">%s</span>' % " ".join(vety)


def pod_cenou(r, hlavni, obory, t):
    """The note under way r's price; "" without offers on the page (section#nabidky stands iff `obory`)."""
    if not obory or hlavni is None:
        return ""
    if r["n"] == hlavni:
        return odkud(r, obory, t)
    return '<span class="sm">%s</span>' % esc(t["nabidky_pro"] % hlavni) if ma_cislo(r) else ""
