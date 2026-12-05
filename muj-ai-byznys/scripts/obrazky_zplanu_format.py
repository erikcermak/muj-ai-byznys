"""The format rows of 1 offer in „Moje nabídky“: „Hotová věc: <formát> · název“ is the SOLD thing, whose kind
(obrazky_druh, read with the offer name) picks the family of every offer and ad picture (a video offer shows a video,
never a web page); „Dárek: <formát> · název · zdarma“ makes the gift picture; „Barva produktu: #RRGGBB“ is the colour hint,
read from the offer, else from way card 1 where Rychlý writes it (references/rychly.md).
"""
import re
from functools import lru_cache

from obrazky_druh import druh, prefix
from obrazky_nabidka import FREE
from obrazky_obrazovka import PRODUCTS
from obrazky_zplanu import _offer_heads, _shown, mark, plan_language

_ROW = r"^[ \t]*[-*•][ \t]*\**(?:%s)\**:\**[ \t]*(.+)$"
_MADE, _GIFT = re.compile(_ROW % "Hotová věc|Hotová vec", re.M), re.compile(_ROW % "Dárek|Darček", re.M)
_BARVA = re.compile(_ROW % "Barva produktu|Farba produktu", re.M)
_SAMPLE = re.compile(_ROW % "Ukázka hotové věci|Ukážka hotovej veci", re.M)


def _row(rx, body):
    """(kind, name) of a „<formát> · název“ row, or None."""
    m = rx.search(body)
    if not m:
        return None
    cells = [x.strip(" *„“\"") for x in m.group(1).split("·")]
    return druh("", m.group(1)), next((x for x in cells[1:] if x and x.lower() not in FREE.values()), "")


def _unknown(body):
    """The format word of a „Hotová věc: <formát> · …“ row that no kind knows, or None."""
    m = _MADE.search(body)
    word = m.group(1).split("·")[0].strip(" *„“\"") if m and "·" in m.group(1) else ""
    return word if word and prefix(m.group(1))[0] is None else None


def sold_kind(text, letter):
    """Kind of the thing offer `letter` sells (its „Hotová věc“ row read with the offer name), or None without the row
    or with a format word no kind knows (never a silent report)."""
    name, body = _offer_heads(text).get(letter.upper(), (None, ""))
    m = _MADE.search(body)
    return druh(name or "", m.group(1)) if m and not _unknown(body) else None


def offer_kind(text, letter):
    """The sold kind, else the kind read from the offer name with its „Ukázka hotové věci“ row (never None)."""
    name, body = _offer_heads(text).get(letter.upper(), (None, ""))
    m = _SAMPLE.search(body)
    return sold_kind(text, letter) or druh(name or "", m.group(1) if m else "")


@lru_cache(maxsize=4)
def _barva_1(text):
    from report import pole
    return next((r.get("barva") for r in (pole.cti(text) or {}).get("radky") or [] if r.get("n") == 1), None)


def hint(text, letter):
    """The offer's „Barva produktu“ #RRGGBB, else way card 1's (karta_a.pole `barva`), or None."""
    m = _BARVA.search(_offer_heads(text).get(letter.upper(), (None, ""))[1])
    h = re.search(r"#[0-9A-Fa-f]{6}\b", m.group(1)) if m else None
    return h.group(0).upper() if h else _barva_1(text)


def formats_from_plan(text, letter, lang=None):
    """(product, gift) of 1 offer: product = the sold thing's kind (a `products` key) or a ✍ mark() when the row is
    missing; gift = {format, name} or None. An old plan without the rows leaves the choice to the model."""
    lang, body = lang or plan_language(text), _offer_heads(text).get(letter.upper(), (None, ""))[1]
    product, gift = sold_kind(text, letter), _row(_GIFT, body)
    known = ", ".join(PRODUCTS)
    if product is None and _unknown(body):
        product = mark("formát „%s“ neznám, napiš jeden z: %s" % (_unknown(body), known))
    elif product is None:
        product = mark("formát hotové věci, jeden z: %s; vyber podle toho, co kupující dostane (řádek „Ukázka hotové "
                       "věci“ v plánu)" % known)
    if gift:
        gift = {"format": gift[0], "name": _shown(gift[1], lang, "název dárku") if gift[1] else mark("název dárku z plánu")}
    return product, gift
