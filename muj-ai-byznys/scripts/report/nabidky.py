"""The offers of the page model: offer letters, the grid word for word through LABELS (rozhrani §4) and the price card.
A mixin of prehled._Page; version choice: verze.py; the short page's „Nabídka a ceník“: cenik.py."""
import re

from .markdown import Row, clean, sentences
from .cenik import cena_sloupce, popis
from .obsah import NO_PRICE
from .verze import OFFER_HEAD, OFFERS, garance, kontrola, netyka, verze
from .zaklad import Chyba, Chybi, digits, listed, need

STAR = "⭐"
COST = re.compile(r"^Kolik .* problém stojí$")
# Label stems, never a buyer noun („Věta na prodejní stránku“, „Věta na hovor“).
PRICE_ROWS = (("Tvoje cena", "^Tvoje cena$"), ("Místo slevy", "^Místo slevy$"), ("Pořadí nabídek", "^Pořadí nabídek$"),
              ("Věta na …", "^Věta na "))
# The client's view, never struck (audit #8).
VALUE = "Hodnota, kterou ukážeš klientovi"
# rozhrani §4: grid label -> P21 table row (⭐ column) or P20 row of the letter's offer block.
LABELS = (("Komu", "table", "Pro koho"), ("Slib", "p20", "Nabídka"), ("Bonus", "bonus", "Bonus zdarma"),
          ("Garance", "guarantee", ("Když to nevyjde", "Podmínka")), ("Omezení", "p21", "Omezení"),
          (VALUE, "table", "Hodnota celkem"), ("Dostane víc", "save", "Ušetříš"), ("Cena", "price", None))
# A letter re-saved by K01-P24 has no P20 rows: Slib, Podmínka, Garance from „Nabídka a garance“ by sentence shape, Bonus from „Služba“.
REVISED = ("Nabídka a garance", "Služba")
BONUS = "Bonus zdarma „"
PODMINKA = re.compile(r"^(?:Počítá se|Počítají se|Platí, když|Počíta sa|Počítajú sa|Platí, keď)")
NOT_SLIB = re.compile(r"^„(?:Přicházíte|Prichádzate) o ")
PRICE_LABELS = ("Cena za kus", "Nastavení jednorázově")
MONTHLY = "Měsíčně"
kontrola()
from rychly_cena import SLOVA  # noqa: E402  the price door: the page says „Měsíčně za údržbu“, the plan „Měsíčně“
from cena_cteni import hlavni_pismeno  # noqa: E402  the 1 lead-offer reader of the door and the page


def offers_of(plan):
    """[{letter, name, names, part, versions}] of the plan's offers, letters in order; a later version of a letter wins."""
    obory = {}  # letter -> its obor names (they may hold „: “)
    for p in plan.parts("K01-P15", "Moji klienti"):
        for m in (re.match(r"^(\w): (.+)$", sp.title) for sp in p.parts()):
            if m:
                obory.setdefault(m.group(1), []).append(m.group(2))
    found = {}
    for part in verze(plan):
        for sp in part.parts():
            m = OFFER_HEAD.match(sp.title)
            if not m:
                continue
            L, rest = m.group(1) or m.group(2), m.group(3)
            q = re.search(r"„(.+)“$", rest)
            known = next((o for o in sorted(obory.get(L, []), key=len, reverse=True) if rest.startswith(o + ": ")), None)
            if q:
                name = q.group(1)
                obory.setdefault(L, []).insert(0, rest[:q.start()].rstrip(": "))
            elif known:
                name = rest[len(known) + 2:]
            else:
                name = rest.partition(": ")[2] or rest
            names = found.get(L, {}).get("names", []) + [name]
            found[L] = {"letter": L, "name": name, "names": names, "part": sp, "versions": len(names)}
    return [found[L] for L in sorted(found)]


class Nabidky:
    # ---- offers
    def need_offers(self):
        if not self.offers:
            raise Chybi("V části „Moje nabídky“ chybí nadpisy „#### Obor A, …: „název““.")
        return self.offers

    def recommended(self):
        """The letter whose offer name stands in „…“ in the „Hlavní obor, nabídka a cesta“ row; it drives the hero."""
        r = self.p.part("prvnich-30-dni", "Prvních 30 dní")
        row = r.row("Hlavní obor, nabídka a cesta") if r else None
        if row is None:
            raise Chyba("V plánu chybí řádek „Hlavní obor, nabídka a cesta“ v části „Prvních 30 dní“.")
        hit = hlavni_pismeno([self.p.lines[row.line - 1]], {o["letter"]: o["names"] for o in self.offers})
        if hit:
            return hit
        raise Chyba("Řádek „Hlavní obor, nabídka a cesta“ nemá v „…“ název žádné nabídky z části „Moje nabídky“.")

    def p21(self, L):
        return self.part("K01-P21", lambda t: re.match(r"^%s, " % L, t) is not None, "část „💰 %s, …“ (K01-P21)" % L)

    def p20(self, o):
        """The K01-P20 offer block named like the letter's only version; never a 🏆 or 🥈 block by rank (CR-1)."""
        L = o["letter"]
        blocks = self.p.parts("K01-P20", lambda t: re.match(r"^%s\d+ " % L, t) is not None)
        hit = next((b for b in blocks if "„%s“" % o["name"] in b.title), None)
        return need(hit, "blok nabídky „%s“ (K01-P20)" % o["name"])

    def terms(self, o):
        """{p20: Slib, bonus: Bonus, guarantee: Garance cell} of the letter's latest version (verze.py)."""
        L = o["letter"]
        if o["versions"] == 1:
            blk = self.p20(o)
            r = need(blk.row(lambda x: x.startswith(LABELS[2][2])), "řádek „🎁 Bonus zdarma …“ u nabídky %s" % L)
            return {"p20": need(blk.row(LABELS[1][2]), "řádek „%s“ u nabídky %s" % (LABELS[1][2], L)).text,
                    "bonus": "**%s:** %s" % (r.label, r.text), "guarantee": self.guarantee(blk, L)}
        part, (ng, sl) = o["part"], REVISED
        s = sentences(need(part.row(ng), "řádek „%s“ u nabídky %s (%s)" % (ng, L, part.chunk)).text)
        g = next((x for x in s if garance().match(x)), None)
        slib = next((x for x in s if x.startswith("„") and x != g and not NOT_SLIB.match(x)), None)
        if g is None or slib is None:
            raise Chybi("Řádek „%s“ u nabídky %s (%s) nemá slib v „…“ a větu „Garance „…““ (nebo „Netýká se, platí …“)."
                        % (ng, L, part.chunk))
        bonus = [x for x in sentences(need(part.row(sl), "řádek „%s“ u nabídky %s (%s)" % (sl, L, part.chunk)).text) if BONUS in x]
        return {"p20": slib, "bonus": need(bonus[0] if bonus else None, "věta „%s…“ v řádku „%s“ u nabídky %s" % (BONUS, sl, L)),
                "guarantee": " ".join([g] + ([] if netyka(g) else [x for x in s if PODMINKA.match(x)]))}

    def package(self, L):
        part = self.p21(L)
        t = need(part.table(), "tabulka balíčků v části „%s“" % part.title)
        star = next((i for i, h in enumerate(t.head) if STAR in h), 0)
        return part, t, star

    def guarantee(self, blk, L):
        """The 🧯 sentence in a form kontrola accepts (verze.garance) plus 📌 Podmínka; „Netýká se, platí …“ stands alone, as
        written. A 🧯 row without such a sentence leaves the card to the plan's text (prosa.py)."""
        a = need(blk.row(LABELS[3][2][0]), "řádek „🧯 Když to nevyjde“ u nabídky %s" % L).text
        g = next((s for s in sentences(a) if garance().match(s)), None)
        if g is None:
            raise Chybi("Řádek „🧯 Když to nevyjde“ u nabídky %s nemá větu „Garance „…““ (nebo „Netýká se, platí …“)." % L)
        if netyka(g):
            return g
        return "%s %s" % (g, need(blk.row(LABELS[3][2][1]), "řádek „📌 Podmínka“ u nabídky %s" % L).text)

    def sheet(self, L):
        """The K01-P21 cells of 1 offer column: the ⭐ cell per table row, the Omezení row, price and monthly fee."""
        part, t, star = self.package(L)

        def cell(label, what=None):
            return need(t.row(label), what or "řádek „%s“ v tabulce balíčků %s" % (label, L))[star]
        price_lab = next((lab for lab in PRICE_LABELS if t.row(lab) is not None), None)
        out = {"price": cell(need(price_lab, "řádek „Cena za kus“ nebo „Nastavení jednorázově“ v tabulce balíčků %s" % L)),
               "kus": price_lab == "Cena za kus"}
        for _, kind, src in LABELS:
            if kind in ("table", "save"):
                out[src] = cell(src)
            elif kind == "p21":
                out[src] = need(part.row(src), "řádek „⏳ Omezení“ v části „%s“" % part.title).text
        m = t.row(MONTHLY)
        out["monthly"] = m[star] if m is not None and m[star].strip() not in NO_PRICE else None
        return out

    def offer_grid(self, offers, rec):
        cols, cells = [], {lab: [] for lab, _, _ in LABELS}
        for o in offers:
            L = o["letter"]
            terms = self.terms(o)  # P20 first
            sh = self.sheet(L)
            pics = self.pictures(self.obrazky, L.lower())
            cols.append({"badge": "%s · DOPORUČUJI" % L if L == rec else L, "name": o["name"], "pic": pics[0] if pics else None})
            cena = popis(cena_sloupce(sh))  # 1 row, both parts labelled by the door (owner 2026-12-04)
            for lab, kind, src in LABELS:
                c = {"md": terms[kind] if kind in terms else sh[src] if src in sh else cena or sh["price"]}
                if kind == "save":  # QA-3
                    c["bar"] = (digits(sh["price"]) + 12 * digits(sh["monthly"]), digits(sh["Hodnota celkem"]))
                if lab == VALUE:
                    c["md"] = c["md"].replace("~~", "")
                cells[lab].append(c)
        rows = [dict(label=lab, cells=cells[lab], **({"cls": "val"} if lab == VALUE else {})) for lab, _, _ in LABELS]
        hl = next(i for i, o in enumerate(offers) if o["letter"] == rec)
        return {"kind": "grid", "caption": "Srovnání %d nabídek" % len(offers), "cols": cols, "rows": rows,
                "hl": hl, "price": "Cena"}

    def nabidky(self):
        offers = self.need_offers()
        body = [self.offer_grid(offers, self.rec)]
        for o in offers:
            body += [{"kind": "grp", "text": o["part"].title}, listed([b for b in o["part"].blocks if isinstance(b, Row)])]
        return dict(kind="offers", title=self.key(OFFERS), body=body)

    def package_grid(self, L):
        _, t, star = self.package(L)
        price_lab = next((lab for lab in PRICE_LABELS if t.row(lab) is not None), None)
        keep, seen = [], []
        for lab, cells, _ in t.rows:
            if all(c.strip() in NO_PRICE for c in cells) or cells in seen:
                continue
            seen.append(cells)
            v, lab = clean(lab) == LABELS[5][2], clean(lab)  # the value stack as in the offer grid: the client's view, unstruck
            lab = SLOVA["cs"]["udrzba"].capitalize() if lab == MONTHLY and price_lab == PRICE_LABELS[1] else lab
            keep.append((VALUE if v else lab, [c.replace("~~", "") for c in cells] if v else cells))
        keep = [k for k in keep if k[0] != price_lab] + [k for k in keep if k[0] == price_lab]
        return {"kind": "grid", "caption": "Balíčky pro obor %s" % L, "cols": [{"name": h} for h in t.head],
                "rows": [dict(label=lab, cells=[{"md": c} for c in cells], **({"cls": "val"} if lab == VALUE else {}))
                         for lab, cells in keep], "hl": star, "price": price_lab}

    def cena(self):
        mc = self.part("K01-P21", "Moje ceny")
        per = []
        shown = set()
        for o in self.need_offers():
            L = o["letter"]
            part = self.p21(L)
            cost = part.row(lambda x: COST.match(x) is not None)
            per += [{"kind": "grp", "text": part.title}]
            if cost is not None:
                per.append(listed([cost]))
            per.append(self.package_grid(L))
            rows = [need(part.row(lambda x, p=pat: re.match(p, x) is not None), "řádek „%s“ v části „%s“" % (lab, part.title))
                    for lab, pat in PRICE_ROWS]
            shown.update(r.text for r in rows)
            per.append(listed(rows))
            obj = next((sp for sp in part.parts() if sp.title == "Námitky k ceně"), None)
            if obj is not None:
                per += [{"kind": "grp", "text": obj.title}, listed([b for b in obj.blocks if isinstance(b, Row)])]
        top = [r for r in mc.blocks if isinstance(r, Row) and r.text not in shown]
        return dict(key=self.key("Moje ceny"), body=[listed(top)] + per)
