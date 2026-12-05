"""The short page's „Nabídka a ceník“ of the page model: per offer the whole offer, its ⭐ price card and why its obor
fits; and the plan's own start steps. A mixin of prehled._Page next to nabidky.Nabidky, whose offer readers (terms,
sheet, package) it calls."""
import re

from .dlazdice import _paid
from .verze import OFFER_HEAD, kontrola
from .zaklad import Chybi

kontrola()
import cena_cteni  # noqa: E402  the door's offer reader („Tvoje cena“ first)
import rychly_cena  # noqa: E402  the 1 place that names a price's parts
from cteni import MONEY, _Plan  # noqa: E402
from pocet import _castka, f  # noqa: E402

PARTS = "Co v něm je"
PAYS = ("Jak ti zaplatí", "Jak mi budou platit")  # the K01-P21 row (Úplný) or the Rychlý price card's row
DEPOSIT = "Záloha"
PART_END = re.compile(r"(?<=\)),\s+")  # „…, hodnota 7 200 Kč (odhad: …), 🎁 bonus …“: a part ends with its value note
OBORY = ("K01-P12+P14", "Moje 3 obory")
PROC = "Proč se hodí"
KONEC_PROBLEMU = re.compile(r"\s*\((?:problém )?\d+ z 10|\s*[^.()]*\břekneš:")  # the score, or the line for the buyer
START = ("rychly-start", "Prvních 30 dní")


def cena_sloupce(sh):
    """{once, monthly, mena, kus} of 1 offer column (sheet), amounts as the plan writes them („1 500“) or None; None
    without a price or with 2 currencies. Text only: the page model is also written to report.json."""
    paid = {}
    for key, cell in (("once", sh["price"]), ("monthly", sh["monthly"])):
        m = MONEY.search(_paid(cell))
        if m:
            paid[key] = _castka(m[0])
    if not paid or len({mena for _, mena in paid.values()}) > 1:
        return None
    kus = bool(sh.get("kus") or re.search(r"\bza (?:1 )?kus\b", sh["price"] or ""))
    return {"once": f(paid["once"][0]) if "once" in paid else None, "monthly": f(paid["monthly"][0]) if "monthly" in paid else None,
            "mena": next(iter(paid.values()))[1], "kus": kus}


def ceny_planu(text):
    """{letter: price in cena_sloupce's shape} of the plan's 💰 offers by the door's reader (cena_cteni.nabidky): the
    short page's 1 offer price, the same its ways show (owner 2026-12-05); an offer without „Tvoje cena“ is missing."""
    num = lambda x: f(x) if x else None  # noqa: E731
    return {o["letter"]: {"once": num(o["cena"]["jednou"]), "monthly": num(o["cena"]["mesicne"]), "mena": o["cena"]["mena"],
                          "kus": o["cena"]["kus"]} for o in cena_cteni.nabidky(_Plan(text.splitlines()))}


def neshoda(plan, sh):
    """[(sheet row, „Tvoje cena“ amount, sheet amount)] where 1 offer's ⭐ sheet column (cena_sloupce, the full page's
    price) and its `plan` price (ceny_planu, the short page's) name other money; [] when they agree or 1 is missing.
    Amounts as both readers parse them, so „1 490 Kč“ and „1490 Kč“ agree; „za kus“ is wording, not money."""
    sheet = cena_sloupce(sh)
    if not plan or not sheet:
        return []
    k = lambda c, key: "%s %s" % (c[key], c["mena"]) if c[key] else "neplatí se"  # noqa: E731
    return [("Měsíčně" if key == "monthly" else "Cena za kus" if sh.get("kus") else "Nastavení jednorázově",
             k(plan, key), k(sheet, key)) for key in ("once", "monthly") if k(plan, key) != k(sheet, key)]


def casti(c, lang="cs"):
    """[(„390 €“, its label)] of cena_sloupce's price in the page's language (rychly_cena.casti), [] without one."""
    return rychly_cena.casti(c["once"], c["monthly"], c["mena"], lang, c["kus"]) if c else []


def popis(c, lang="cs"):
    """The price as 1 line: „2 990 € jednorázově za nastavení a 390 € měsíčně za údržbu“, "" without one."""
    return rychly_cena.popis(c["once"], c["monthly"], c["mena"], lang, c["kus"]) if c else ""


def _first(part, labels):
    """The text of the part's first row named by 1 of the labels, or None."""
    return next((r.text for r in map(part.row, labels) if r is not None), None)


class Cenik:
    def cenik(self):
        """(per offer: the whole offer and its ⭐ price card, recommended first; warnings) for the short page's „Nabídka
        a ceník“. A letter whose part is missing is left out with 1 warning. The full page reads cena_sloupce itself."""
        out, warn, ceny = [], [], ceny_planu(self.text)
        for o in sorted(self.offers, key=lambda o: o["letter"] != self.rec):
            L = o["letter"]
            try:
                t, sh = self.terms(o), self.sheet(L)
                part, table, star = self.package(L)
            except Chybi as e:
                warn.append("kratce: nabídka %s nemá celý ceník, takže v „Nabídka a ceník“ chybí: %s" % (L, e))
                continue
            inside = table.row(PARTS)
            out.append({"letter": L, "rec": L == self.rec, "name": o["name"], "obor": self.obor(o), "proc": self.proc(L),
                        "slib": t["p20"], "problem": self.problem(o), "komu": sh["Pro koho"], "garance": t["guarantee"], "bonus": t["bonus"],
                        "omezeni": sh["Omezení"], "cena": ceny.get(L) or cena_sloupce(sh),  # an older plan: its sheet
                        "casti": PART_END.split(inside[star]) if inside else [],
                        "hodnota": sh["Hodnota celkem"].replace("~~", ""), "usetri": sh["Ušetříš"],
                        "plati": _first(part, PAYS), "zaloha": _first(part, (DEPOSIT,))})
        return out, warn

    def obor(self, o):
        """„Kadeřnictví“ of „Obor A, Kadeřnictví: „název““."""
        rest = OFFER_HEAD.match(o["part"].title).group(3)
        return rest.removesuffix("„%s“" % o["name"]).removesuffix(o["name"]).rstrip(": ")

    def proc(self, L):
        """The „Proč se hodí“ line of obor L in „Moje 3 obory“ (SPEC-6), or None."""
        three = self.p.part(*OBORY)
        row = three.row(L) if three else None
        return next((s.text for s in row.subs if s.label == PROC), None) if row else None

    def problem(self, o):
        """The buyer's problem of the 🔥 row: what stands before its score and the sentence for the buyer, or None."""
        blk = next((b for b in self.p.parts("K01-P20", lambda t: re.match(r"^%s\d+ " % o["letter"], t) is not None) if "„%s“" % o["name"] in b.title), None)
        row = blk.row("Proč to kupující chce") if blk else None
        text = KONEC_PROBLEMU.split(row.text)[0].strip() if row else ""
        return text.rstrip(".") + "." if text else None

    def kroky(self):
        """The Rychlý plan's „Kroky“ items (ARCH-10), [] when the plan has none (the page keeps its fixed 5)."""
        part = self.p.part(*START)
        row = part.row("Kroky") if part else None
        return [x.text for x in row.subs if x.label is None and x.text.strip()] if row else []
