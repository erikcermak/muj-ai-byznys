"""The plain cards of the page model (rozhrani §3): every section except the offers, prices and the hero. A mixin of
prehled._Page: it reads through the page's `part` / `key` lookups and raises Chybi for a stub."""
import re

from .markdown import Para, Row, sentences
from .obsah import CHAT_SENTENCE, path
from . import pole
from .zaklad import first_sentence, item, joined, listed, need, plural

NEVER = ("Stav",)
WEEK = re.compile(r"^(?:Týden|Týždeň) \d")
DONE = " **Hotovo, když:** "


class Sekce:
    def ai(self):
        part = self.part("ai-a-prace", "Co AI udělá s tvou prací")
        rows = [b for b in part.blocks if isinstance(b, Row)]
        last = [r for r in rows if r.label == "Poslední věta"]
        mine = need(part.row("Co to znamená pro tebe"), "řádek „Co to znamená pro tebe“")
        intro = [" ".join(x for x in sentences(b.text) if not CHAT_SENTENCE.match(x)) for b in part.blocks if isinstance(b, Para)]
        body = [{"kind": "note", "text": t} for t in intro if t]
        body += [listed([r for r in rows if r.label != "Poslední věta"])] + [{"kind": "note", "text": r.text} for r in last]
        return dict(key=first_sentence(mine.text), body=body)

    def zpusoby(self):
        """Always open: the 4-field chart, then the ways table (pole.py), then „Jak budu vydělávat“."""
        ov = self.part("K01-P07", "Přehled")
        how = self.part("K01-P07", "Jak budu vydělávat")
        z = need(pole.cti(self.text), "Přehled způsobů, který jde přečíst")
        self.z, self.varovani = z, z.get("varovani") or []  # z: the AI cards read the same ways (vydelek.bloky)
        kdy = getattr(self, "prvni", None)  # the calculator's first-money month (prehled.tiles)
        body = [{"kind": "pole", "z": z}]
        body += [{"kind": "note", "text": b.text} for b in ov.blocks if isinstance(b, Para)]
        body += [{"kind": "zpusoby", "z": z, "kdy": kdy}]
        body += [{"kind": "grp", "text": how.title}, listed([b for b in how.blocks if isinstance(b, Row)])]
        return dict(kind="open", key=self.key("Jak budu vydělávat"), body=body)

    def kde(self):
        part = self.part("K01-P07", "Moje doporučení")
        rows, first = [], None
        for b in part.blocks:
            if isinstance(b, Row):
                rows.append(item(b))
                first = first or b.text
            elif isinstance(b, Para):
                keep = " ".join(s for s in sentences(b.text) if not CHAT_SENTENCE.match(s))
                if keep:
                    rows.append({"label": None, "text": keep, "subs": []})
        need(first, "položka v části „Moje doporučení“")
        return dict(key=first_sentence(first), body=[{"kind": "rows", "rows": rows}])

    def obory(self):
        three = self.part("K01-P12+P14", "Moje 3 obory")
        cl = self.part("K01-P15", "Moji klienti")
        body = [{"kind": "grp", "text": three.title}, listed([b for b in three.blocks if isinstance(b, Row)]),
                {"kind": "grp", "text": cl.title}]
        rows = []
        for sp in cl.parts():
            m = re.match(r"^(\w): (.+)$", sp.title)
            if m:
                rows.append({"label": m.group(1), "text": m.group(2), "subs": [item(b) for b in sp.blocks if isinstance(b, Row)]})
        body.append({"kind": "rows", "rows": rows})
        return dict(key=self.key("Moje 3 obory"), body=body)

    def klienti(self):
        where = self.part("K01-P22", "Kde najdu klienty")
        firms = self.part("K01-P22", "Firmy, pro které chci pracovat")
        body = []
        for p in (where, firms):
            body += [{"kind": "grp", "text": p.title}, listed([b for b in p.blocks if isinstance(b, Row)])]
        return dict(key=self.key("Kde najdu klienty"), body=body)

    def reklamy(self):
        body, n, letters = [], 0, []
        for o in self.offers:
            pics = self.pictures(self.obrazky, o["letter"].lower())[1:]
            if pics:
                n += len(pics)
                letters.append(o["letter"])
                body += [{"kind": "grp", "text": o["name"]}, {"kind": "pics", "pics": pics}]
        if not n:
            return None
        key = "%d %s k %s %s" % (n, plural(n), "nabídkám" if len(letters) > 1 else "nabídce", joined(letters))
        return dict(key=key, body=body)

    def nastroje(self):
        ov = self.part("K01-P23", "Přehled")
        tools = self.part("K01-P23", "Nástroje na start")
        body = [listed([b for b in ov.blocks if isinstance(b, Row)]), {"kind": "grp", "text": tools.title},
                listed([b for b in tools.blocks if isinstance(b, Row)])]
        return dict(key=self.key("Nástroje na start"), body=body)

    def cisla(self):
        top = self.part("cisla", "Hlavní čísla")
        mine = self.part("cisla", "Čísla mého byznysu")
        t = need(top.table(), "tabulka v části „Hlavní čísla“")
        g = {"kind": "grid", "caption": "Hlavní čísla", "cols": [{"name": h} for h in t.head],
             "rows": [{"label": lab, "cells": [{"md": c} for c in cells]} for lab, cells, _ in t.rows], "hl": None, "price": None}
        rows = [b for b in mine.blocks if isinstance(b, Row)]
        body = [g, {"kind": "grp", "text": mine.title}, listed([r for r in rows if r.label != "Poslední věta"])]
        body += [{"kind": "note", "text": r.text} for r in rows if r.label == "Poslední věta"]
        return dict(key=self.key("Čísla mého byznysu"), body=body)

    def tridni(self):
        part = self.part("prvnich-30-dni", "Prvních 30 dní")
        rows = [b for b in part.blocks if isinstance(b, Row) and b.label not in NEVER]
        i = next((k for k, r in enumerate(rows) if r.label and WEEK.match(r.label)), len(rows))
        body = [listed(rows[:i])]
        weeks = [r for r in rows[i:] if r.label and WEEK.match(r.label)]
        rest = [r for r in rows[i:] if not (r.label and WEEK.match(r.label))]
        for w in weeks:
            days = []
            for d in w.subs:
                v, sep, done = d.text.partition(DONE)
                days.append({"label": d.label, "text": v, "subs": [{"label": "Hotovo, když", "text": done, "subs": []}] if sep else []})
            body += [{"kind": "grp", "text": w.label}] + ([{"kind": "note", "text": w.text}] if w.text else [])
            body.append({"kind": "rows", "rows": days})
        run = []
        for r in rest:
            if not r.text and r.subs:
                if run:
                    body.append(listed(run))
                    run = []
                body += [{"kind": "grp", "text": r.label}, listed(r.subs)]
            else:
                run.append(r)
        if run:
            body.append(listed(run))
        return dict(key=self.key("Prvních 30 dní"), body=body)

    def papiry(self):
        part = self.part("papiry", "Moje firma a papíry")
        return dict(key=self.key("Moje firma a papíry"), body=[listed([b for b in part.blocks if isinstance(b, Row)])])

    def dodani(self):
        how = self.part("dodani", "Jak zakázku dodám")
        nxt = self.part("dodani", "Další kroky")
        steps = [b for b in nxt.blocks if isinstance(b, Row) and b.label is None]
        first = steps[0].line if steps else nxt.end + 1
        chat = path(nxt)
        paras = [b for b in nxt.blocks if isinstance(b, Para) and b.line < first and b not in chat]
        body = [listed([b for b in how.blocks if isinstance(b, Row)]), {"kind": "grp", "text": nxt.title}]
        if paras:  # the Hormozi sentence; the „Cesta“ lines before it are chat-only (vzory-plan.md:13)
            body.append({"kind": "note", "text": paras[-1].text})
        body.append(listed(steps))
        return dict(key=self.key("Jak zakázku dodám"), body=body)

    def band(self):
        nxt = self.part("dodani", "Další kroky")
        r = need(nxt.row("Další krok"), "řádek „Další krok“ v části „Další kroky“")
        return dict(kind="band", title_md="%s: %s" % (r.label, r.text), cta="Přidej se do komunity AI Tvůrci")
