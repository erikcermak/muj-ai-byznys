"""The format rows of 1 offer in „Moje nabídky“: „Hotová věc: <formát> · název“ picks the family of every picture
(a video offer shows a video, never a web page); „Dárek: <formát> · název · zdarma“ makes the gift picture.
"""
import re

from obrazky_nabidka import FREE
from obrazky_obrazovka import PRODUCTS
from obrazky_zplanu import _offer_heads, _shown, mark, plan_language

_ROW = r"^[ \t]*[-*•][ \t]*\**(?:%s)\**:\**[ \t]*(.+)$"
_MADE, _GIFT = re.compile(_ROW % "Hotová věc|Hotová vec", re.M), re.compile(_ROW % "Dárek|Darček", re.M)


def _row(rx, body):
    """(format word, name) of a „<formát> · název“ row, or None; the format is checked against `products`."""
    m = rx.search(body)
    if not m:
        return None
    cells = [x.strip(" *„“\"") for x in m.group(1).split("·")]
    return cells[0].lower(), next((x for x in cells[1:] if x and x.lower() not in FREE.values()), "")


def formats_from_plan(text, letter):
    """(product, gift) of 1 offer from its „Moje nabídky“ rows „Hotová věc: <formát> · název“ and „Dárek: <formát> ·
    název · zdarma“: product = a `products` key or a ✍ mark() (row missing or format unknown); gift = {format, name}
    or None. An old plan without the rows leaves the choice to the model."""
    lang, body = plan_language(text), _offer_heads(text).get(letter.upper(), (None, ""))[1]
    made, gift = _row(_MADE, body), _row(_GIFT, body)
    known = ", ".join(PRODUCTS)
    if made is None:
        product = mark("formát hotové věci, jeden z: %s; vyber podle toho, co kupující dostane (řádek „Ukázka hotové "
                       "věci“ v plánu)" % known)
    else:
        product = made[0] if made[0] in PRODUCTS else mark("formát „%s“ z řádku „Hotová věc“ neznám, vyber z: %s" % (made[0], known))
    if gift:
        fmt = gift[0] if gift[0] in PRODUCTS else mark("formát dárku „%s“ neznám, vyber z: %s" % (gift[0], known))
        gift = {"format": fmt, "name": _shown(gift[1], lang, "název dárku") if gift[1] else mark("název dárku z plánu")}
    return product, gift
