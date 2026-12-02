"""The page content table (rozhrani §3): which plan parts the page shows and which lines inside them stay chat-only.

One home for the renderer (prehled.py) and the checker (over.py). Imports only `re` and the plan tree, so either side
can load it.
"""
import re

from .markdown import Para, Row

# Chat-only lines inside a shown part (owner rulings).
CHAT_SENTENCE = re.compile(r"^(?:Když chceš jiný|Keď chceš iný)")
NO_PRICE = ("neplatí se", "neplatí", "—", "-", "")

# (chunk, part title or test, what to cover, card id). Everything else in the plan is chat-only. A card whose part is
# missing shows the „Doplníš“ stub; coverage then excuses all parts of that card with 1 warning (only the hero is hard).
# Mode „pole“: the Přehled rows are the ways chart, checked by structure (pokryti.pole), its paragraphs as text.
# chunk None = the part as revised: per offer letter the sub-part of its latest version in chain order (verze.py).
LETTER = re.compile(r"^[A-Z], ")
INCLUDE = (
    ("ai-a-prace", "Co AI udělá s tvou prací", "all", "ai-a-prace"),
    ("K01-P07", "Přehled", "pole", "zpusoby"), ("K01-P07", "Jak budu vydělávat", "all", "zpusoby"),
    ("K01-P07", "Moje doporučení", "all", "kde-zacit"),
    ("K01-P12+P14", "Moje 3 obory", "all", "obory"), ("K01-P15", "Moji klienti", "all", "obory"),
    (None, "Moje nabídky", "all", "nabidky"),
    ("K01-P21", "Moje ceny", "all", "cena"), ("K01-P21", lambda t: LETTER.match(t) is not None, "price", "cena"),
    ("K01-P22", "Kde najdu klienty", "all", "klienti"), ("K01-P22", "Firmy, pro které chci pracovat", "all", "klienti"),
    ("K01-P23", "Přehled", "own", "nastroje"), ("K01-P23", "Nástroje na start", "all", "nastroje"),
    ("cisla", "Hlavní čísla", "table", "cisla"), ("cisla", "Čísla mého byznysu", "all", "cisla"),
    ("prvnich-30-dni", "Prvních 30 dní", "all", "prvnich-30-dni"), ("papiry", "Moje firma a papíry", "all", "papiry"),
    ("dodani", "Jak zakázku dodám", "all", "dodani"), ("dodani", "Další kroky", "all", "dodani"),
    ("prehled", "Můj plán na 1 pohled", "hero", "plan"),
)
STUB_KEY = "Doplníš v chatu"
STUB_NOTE = "Tahle část v plánu zatím chybí. Doplníš ji v chatu a stránka ji pak ukáže."
PRICE_ROWS = re.compile(r"^(?:Kolik .* problém stojí|Tvoje cena|Místo slevy|Pořadí nabídek|Věta na .+|Omezení)$")  # stems: payer or firm wording
# Lines inside an included part that are still chat-only, each with its reason.
DROP = (
    ("sentence", CHAT_SENTENCE, "zpravy.md chat sentence: switching the way happens in chat"),
    ("path", "Další kroky", "the Cesta lines before the Hormozi sentence point at a chat picture (vzory-plan.md:13)"),
    ("cells", NO_PRICE, "a package row with no price in any column (e.g. Měsíčně for a product)"),
    ("label", ("Stav", "Poslední věta"), "Stav is runner state; Poslední věta shows as the closing note, its value is covered"),
)


def path(part):
    """The „Cesta“ lines of „Další kroky“, rows or paragraphs: every block before the Hormozi sentence, which is the last
    paragraph before the numbered steps (DROP „path“)."""
    steps = [b.line for b in part.blocks if isinstance(b, Row) and b.label is None]
    first = steps[0] if steps else part.end + 1
    paras = [b for b in part.blocks if isinstance(b, Para) and b.line < first]
    return [b for b in part.blocks if paras and isinstance(b, (Para, Row)) and b.line < paras[-1].line]


# The first step's day and time (prvnich-30-dni.md:22): „Ve čtvrtek 3. 12. 2026 v 19:00 …“ first, or last before the dot.
DAYS = {"pondělí": "Pondělí", "úterý": "Úterý", "středu": "Středa", "čtvrtek": "Čtvrtek", "pátek": "Pátek",
        "sobotu": "Sobota", "neděli": "Neděle"}
_SP = "[ \u00a0]"
WHEN = (r"(?<!\w)[Vv]e?%s+(?P<day>%s)%s+(?P<d>\d{1,2})\.%s*(?P<m>\d{1,2})\.(?:%s*\d{4})?(?!%s*\d)(?:,?%s+ve?%s+(?P<t>\d{1,2}:\d{2}))?(?!,?%s+ve?%s+\d)"
        % (_SP, "|".join(DAYS), _SP, _SP, _SP, _SP, _SP, _SP, _SP, _SP))
WHEN_FIRST = re.compile(WHEN + r",?%s+(?=[^\W\d_])(?:(?P<cl>si|se)%s+(?P<verb>\w+(?:š|u))(?!\w))?" % (_SP, _SP))
WHEN_LAST = re.compile(r",?%s+%s(?P<end>[.!]?)$" % (_SP, WHEN))
DATE = re.compile(r"(?<!\d)\d{1,2}\.%s*\d{1,2}\.(?!\d)" % _SP)
# A rest that starts or ends on one of these reads as half a sentence („Nebo v pátek…“, „Ti zavolá…“, „… nejpozději“).
LOOSE_START = re.compile(r"(?:a|nebo|až|i|či|si|se|ti|mu|ho|jí|jim|je|mi)(?!\w)", re.I)
LOOSE_END = re.compile(r"(?<!\w)(?:a|nebo|nejpozději|nejdřív|už|hned|do|od)[.!]?$", re.I)


class Krok(tuple):
    """(text, day, when): the step sentence without its date, the chip's day („Čtvrtek“) and date line („3. 12. · 19:00“);
    day and when are "" unless the sentence names exactly 1 date, as „v <den> D. M.“ at its start or end, and the rest
    reads as a whole sentence (a date is never made up)."""

    def __new__(cls, step):
        s = (step or "").strip()
        one = len(DATE.findall(s)) == 1
        m = WHEN_FIRST.match(s) if one else None
        if m:
            rest = (m.group("verb") + " " + m.group("cl") if m.group("cl") else "") + s[m.end():]
        else:
            m = WHEN_LAST.search(s) if one else None
            rest = s[:m.start()] + (m.group("end") or ("." if s.endswith(".") else "")) if m else ""
        if not m or len(rest.strip(" .!\u00a0")) < 2 or LOOSE_START.match(rest) or LOOSE_END.search(rest):
            return super().__new__(cls, (s, "", ""))
        when = "%s. %s." % (m.group("d"), m.group("m")) + (" · " + m.group("t") if m.group("t") else "")
        return super().__new__(cls, (rest[:1].upper() + rest[1:], DAYS[m.group("day")], when))
