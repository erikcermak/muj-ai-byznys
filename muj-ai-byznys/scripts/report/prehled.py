"""plan.md -> the page model: hero, 4 tiles and 14 sections in menu order (rozhrani §3), the offer grid word for word
through LABELS (rozhrani §4).

build(text, obrazky) -> dict(hero, tiles, sections, letters, rec, warnings, fallbacks). A card whose source part is
missing becomes a short „Doplníš“ stub and 1 warning; a card whose parts are there but whose builder cannot read them, or
would leave out a plan text coverage asks for, shows the plan's own text instead (prosa.py, 1 fallback warning). A score
„(8 z 10)“ anywhere in the model is cut with 1 fallback warning per card. The hero rows and the recommended offer are
hard: Chyba. Parts are found by heading and label, never by line number; card key lines come from the `prehled` chunk.
The tiles and the block under them (chart, community bridge, AI cards: vydelek.py) come from 1 money calculator
dict (dlazdice.py); a plan without its input block keeps its written „… na 1 pohled“ rows with 1 warning. Card
summaries read as sentences (souhrn.py).
„Moje nabídky“: per letter the latest version in chain order (verze.py). The sections live in sekce.py, the offers in
nabidky.py and cenik.py; this door only binds them.
"""
import copy
import re
from html import unescape

from . import pole, prosa, souhrn, vydelek
from .html import RATING, blocks, inl, unrated
from .markdown import Plan, sentences
from .cenik import Cenik, cena_sloupce, popis
from .nabidky import Nabidky, offers_of
from .dlazdice import STARA_RADA, _blok, _paid, _penize, money, stara, v_mesici  # noqa: F401  _penize: tests inject the calculator here
from .obsah import STUB_KEY, STUB_NOTE, Krok
from .pokryti import included, missing
from .precti import squash
from .sekce import Sekce
from .verze import OFFER_HEAD, _chain, kontrola  # noqa: F401  _chain re-exported: tests read the chain through prehled
from .zaklad import Chyba, Chybi, joined, need, plural  # noqa: F401  Chyba/Chybi/joined/plural are prehled's doors

PREHLED = ("prehled", "Můj plán na 1 pohled")
KEY = "Hlavní věta · "
TILES = ("Cíl", "Čas", "Cena", "K cíli")
OLD_TILES = "dlaždice: plán nemá blok „Z čeho počítám“, takže dlaždice opisují řádky „… na 1 pohled“"
BAD_TILES = "dlaždice: blok „Z čeho počítám“ nejde spočítat, takže dlaždice jsou prázdné"
# THE card list in menu order (kontrakt.json sections): id, menu label, builder.
CARDS = (("ai-a-prace", "AI a tvoje práce", "ai"), ("zpusoby", "Způsoby výdělku", "zpusoby"),
         ("kde-zacit", "Kde začít", "kde"), ("obory", "Tvoje obory", "obory"), ("nabidky", "Nabídky", "nabidky"),
         ("cena", "Jak nacenit", "cena"), ("klienti", "Kde najdeš klienty", "klienti"),
         ("reklamy", "Příklady vizualizací", "reklamy"), ("nastroje", "Nástroje", "nastroje"), ("cisla", "Čísla", "cisla"),
         ("prvnich-30-dni", "Prvních 30 dní", "tridni"), ("papiry", "Papíry", "papiry"), ("dodani", "Dodání", "dodani"),
         ("komunita", "Komunita", "band"))


class _Page(Sekce, Nabidky, Cenik):
    def __init__(self, text, obrazky, pictures):
        self.text = text
        self.p = Plan(text)
        self.pictures = pictures
        self.obrazky = obrazky
        self.pre = self.p.part(*PREHLED)
        if self.pre is None:
            raise Chyba("V plánu chybí část „prehled“ (### 📋 Můj plán na 1 pohled).")

    # ---- lookups
    def part(self, chunk, title, what=None):
        return need(self.p.part(chunk, title), what or "část „%s“" % (title if isinstance(title, str) else chunk))

    def pre_val(self, label):
        r = self.pre.row(label)
        return need(r, "řádek „%s“ v části prehled" % label).text

    def key(self, part):
        return self.pre_val(KEY + part)

    def build(self):
        plan = self.pre_val("Plán v 1 větě")
        step = self.pre_val("První krok")
        self.offers = offers_of(self.p)
        self.rec = self.recommended() if self.offers else None
        tiles, warnings = self.tiles()
        cover = self.pictures(self.obrazky, self.rec.lower()) if self.rec else []
        sections, fallbacks, plain = [], [], set()
        for sid, label, fn in CARDS:
            try:
                card = getattr(self, fn)()
            except Chybi as e:
                card = self.prose(sid)
                if card is None:
                    card = dict(key=STUB_KEY, body=[{"kind": "note", "text": STUB_NOTE}])
                    warnings.append("karta „%s“ je jen „Doplníš“: %s" % (label, e))
                else:
                    plain.add(sid)
                    fallbacks.append("karta „%s“ je jen text plánu: %s" % (label, e))
            if card is not None:
                sections.append({"id": sid, "label": label, **card})
        warnings += getattr(self, "varovani", [])  # the ways reader (kontrola/zpusoby.py)
        hero = {"plan": plan, "offers": self.hero_offers(), "step": step, "pic": cover[0] if cover else None}
        while True:  # a card that would drop a plan text shows the plan text; each pass only adds text
            whole = squash(_said(hero, tiles, sections))
            lost = [(i, s, missing(self.p, s["id"], whole)) for i, s in enumerate(sections)
                    if s["id"] not in plain and s.get("key") != STUB_KEY]
            lost = [x for x in lost if x[2]]
            if not lost:
                break
            for i, s, gone in lost:
                plain.add(s["id"])
                sections[i] = {"id": s["id"], "label": s["label"], **(self.prose(s["id"]) or s)}
                fallbacks.append("karta „%s“ je jen text plánu: stránka by vynechala „%s…“" % (s["label"], gone[0][:60]))
        fallbacks += [w for s in sections for w in _unscored(s)]
        for s in sections:
            s.update({k: souhrn.bez_vzorce(s[k]) for k in ("key", "title") if s.get(k)})
            if s["id"] == "cisla" and self.d and self.m["veta"] and s.get("key") != STUB_KEY:
                s["key"] = self.m["veta"]
        top, w = vydelek.bloky(self.text, self.d, getattr(self, "z", None))
        cenik, wc = self.cenik()
        z = copy.deepcopy(getattr(self, "z", None))  # G6: the short page keeps the ways when their card shows plain text
        _unscored({"label": "zpusoby", "z": z})
        return {"hero": hero, "tiles": tiles, "penize": top, "sections": sections, "letters": [o["letter"] for o in self.offers],
                "rec": self.rec, "cenik": [_unscored_offer(c) for c in cenik], "mista": pole.mista(self.text), "kroky": self.kroky(),
                "zpusoby": z,
                "warnings": warnings + w + wc,
                "fallbacks": fallbacks}

    def tiles(self):
        """(4 tiles, warnings): Kolik · Kdy · Hodiny · Náklady from the 1 calculator dict (dlazdice.money)."""
        self.d = d = _penize(self.text)
        self.prvni = v_mesici(d["prvni_penize"]["n"]) if d and d.get("prvni_penize") else None  # ways card
        if d is None:
            return [self.written(k) for k in TILES], [BAD_TILES if _blok(self.text) is not None else OLD_TILES]
        self.m = money(self.text, d)
        return self.m["tiles"], list(self.m["warnings"])

    def written(self, k):
        v, _, s = self.pre_val("%s na 1 pohled" % k).partition(" · ")
        if k == "K cíli":  # an older plan's goal amount was never computed: count only + how to get it (ARCH-8)
            left = stara(" · ".join(x for x in (v, s) if x))
            return (k, left or "Zatím nespočítáno", STARA_RADA)
        return (k, v, s)

    def hero_offers(self):
        """The 3 narrowed offers side by side under the plan sentence, the recommended one first; a missing cell stays empty."""
        out = []
        for o in sorted(self.offers, key=lambda o: o["letter"] != self.rec):
            L, card = o["letter"], {"letter": o["letter"], "rec": o["letter"] == self.rec, "name": o["name"]}
            card["obor"] = self.obor(o)
            try:
                card["slib"] = self.terms(o)["p20"].replace("**", "").strip("„“ ")
            except Chybi:
                card["slib"] = ""
            try:
                card["cena"] = cena_sloupce(self.sheet(L))
            except Chybi:
                card["cena"] = None
            card["price"] = popis(card["cena"])  # the full page speaks Czech
            out.append(card)
        return out

    def prose(self, sid):
        """1 card as the plan's own text (prosa.py). A missing part ends it with the „Doplníš“ note while a saved part
        carries the card's key line in prehled; else None, so the card stays a stub."""
        try:
            found = [(t, parts) for _, t, mode, c, parts in included(self.p) if c == sid and isinstance(t, str)]
        except Chyba:
            return None
        whole = all(parts for _, parts in found)
        if not found or not (whole or any(parts and self.pre.row(KEY + t) for t, parts in found)):
            return None
        body = prosa.body(self.p, sid) + ([] if whole else [{"kind": "note", "text": STUB_NOTE}])
        key = next((self.pre.row(KEY + t).text for t in prosa.titles(sid) if self.pre.row(KEY + t)), None)
        key = key or next((sentences(x)[0] for x in _texts(body[1:]) if sentences(x)), "")
        return dict(kind="offers", title=key, body=body) if sid == "nabidky" else dict(key=key, body=body)


SKIP = ("kind", "id", "pic", "pics", "hl", "price")


class _NoPics:
    def img(self, pic):
        return ""


def _said(hero, tiles, sections):
    """The page text the model gives (the cards' markup without tags), as coverage reads the page."""
    out = [inl(hero["plan"]), inl(" ".join(Krok(hero["step"])))] + [inl(c[k]) for c in hero.get("offers", []) for k in ("obor", "name", "slib", "price")] + [inl(x) for t in tiles for x in t]
    for s in sections:
        out += [inl(s["title_md"])] if s.get("kind") == "band" else [inl(s.get("key") or s.get("title") or ""),
                                                                     blocks(s["body"], _NoPics())]
    return unescape(re.sub(r"<[^>]+>", " ", " ".join(out)))


def _texts(x):
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [t for k, v in x.items() if k not in SKIP for t in _texts(v)]
    return [t for v in x for t in _texts(v)] if isinstance(x, (list, tuple)) else []


def _unscored(sec):
    """Cuts every star and score from 1 card in place (owner drop list); 1 warning naming the ones it held."""
    found = []

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(v, str) and k not in SKIP and RATING.search(v):
                    found.extend(m.group(0).strip() for m in RATING.finditer(v))
                    x[k] = unrated(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(sec)
    found = list(dict.fromkeys(found))
    return ["karta „%s“: stránka neukáže skóre %s" % (sec["label"], ", ".join("„%s“" % f for f in found))] if found else []


def _unscored_offer(c):
    """1 „Nabídka a ceník“ offer without stars or scores (owner drop list), like every card."""
    return {k: [unrated(x) for x in v] if isinstance(v, list) else unrated(v) if isinstance(v, str) and RATING.search(v) else v
            for k, v in c.items()}


def offers(text):
    """[{letter, name}] of the plan's latest „Moje nabídky“ headings, [] when the plan has none yet."""
    return [{"letter": o["letter"], "name": o["name"]} for o in offers_of(Plan(text))]


def build(text, obrazky=None, pictures=None):
    """The page model of 1 plan; `pictures(obrazky, letter)` lists an offer's pictures (html.pictures)."""
    if pictures is None:
        from .html import pictures
    return _Page(text, obrazky, pictures).build()
