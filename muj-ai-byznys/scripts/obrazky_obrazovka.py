"""Screen lines: the words on the device an ad, post or offer part shows, kept apart from the text over the picture.

Invariant: an `overlay` look whose scene shows a device lists at least 2 screen lines, from its own `screen`,
from `screen_from`, or from this offer's product preview; the look's word cap counts only the overlay text.
Every other scene with a device lists at least 2 lines in `areas`. `product` names the preview's looks; an asset with its
own `format` (a gift in another format than the offer) shows that format with its own `screen`. A video product is
drawn as a video frame, never as a page on a device.
"""
import re

from obrazky_nabidka import LOOKS, SCENES, package_areas
from obrazky_platforma import over as platforma
from obrazky_texty import DEVICE, SCREEN, shown

PRODUCTS = LOOKS["products"]
MIN_LINES = 2


def look_of(a):
    return LOOKS["looks"].get(a.get("look")) or {}


def shows_device(a):
    return isinstance(a.get("scene"), str) and bool(DEVICE.search(shown(a["scene"])))


def _pictured(look):
    """A product look drawn as the thing itself (a video frame), not as a page on a device."""
    return bool((LOOKS["looks"].get(look) or {}).get("video"))


def format_look(a):
    """First preview look of the asset's own `format`, or None."""
    p = PRODUCTS.get(a.get("format")) if isinstance(a.get("format"), str) else None
    return p["preview"][0] if p else None


def takes_screen(b, a):
    """An overlay asset shows product lines when its scene names a device, it is a gift in its own `format`, or the
    product is a video."""
    return shows_device(a) or bool(a.get("format")) or _pictured((preview(b) or {}).get("look"))


def visual_look(b, a):
    """The look whose picture overlay asset a shows: its `format`'s, else the product screen it borrows."""
    fl = format_look(a)
    if fl or a.get("screen"):
        return fl
    src = screen_source(b, a)
    return src.get("look") if src and src is not a else None


def surface(a, b=None):
    """Where a's picture shows lines: "video" (a video frame), "device" (a lit screen), "print" (printed pages) or
    None (a photo). With b, an overlay asset takes the surface of the product it shows."""
    lk = look_of(a)
    if lk.get("zivot"):  # a real-life scene: a laptop in the room is a prop, not the picture's screen
        return None
    if b is not None and lk.get("overlay") and takes_screen(b, a):
        shown = LOOKS["looks"].get(visual_look(b, a)) or {}
        if shown.get("video") or shown.get("print") and not shows_device(a):  # the product itself, not a screen
            return "video" if shown.get("video") else "print"
    if lk.get("video"):
        return "video"
    if shows_device(a) or lk.get("device") or a.get("screen") or a.get("screen_from"):
        return "device"
    return "print" if lk.get("print") else None


def check_scene(a, w, err):
    """A scene says what is in the picture, never what is not; a screen or page the scene itself describes is never empty.
    An overlay look's scene is the photo around the device (an empty room is fine), its screen lines come from elsewhere."""
    rule, s, on = SCENES["blank_scene"], a["scene"], surface(a)
    m = re.search(rule["neg"], s, re.I) or (on and not look_of(a).get("overlay") and re.search(rule["empty"], s, re.I))
    if m:
        err.append(w + rule["error"] % m.group(0))
        if rule["screen" if on else "photo"] not in err:  # the hint once per brief
            err.append(rule["screen" if on else "photo"])


def _rows_ok(rows):
    return isinstance(rows, list) and all(isinstance(r, dict) and isinstance(r.get("role"), str) and r["role"].strip()
                                          and isinstance(r.get("text"), (str, list)) and r["text"] for r in rows)


def _by(b, slug):
    return next((x for x in b.get("assets") or [] if isinstance(x, dict) and x.get("slug") == slug), None) if slug else None


def _drawn(b, a):
    """Areas a non-overlay asset draws: its own and those of the screen it takes over."""
    src = _by(b, a.get("screen_from"))
    return (a.get("areas") or []) + ((src.get("areas") or []) if src and src is not a else [])


def previews(b):
    """This offer's product previews: customer screens with their own lines, those in a look of its `product` first."""
    looks = (PRODUCTS.get(b.get("product")) or {}).get("preview") or ()
    own = [a for a in b.get("assets") or [] if isinstance(a, dict) and a.get("viewer") == "zakaznik"
           and not look_of(a).get("overlay") and _rows_ok(a.get("areas") or []) and a.get("areas")]
    return [a for a in own if a.get("look") in looks] + [a for a in own if a.get("look") not in looks]


def preview(b):
    """This offer's main product preview, or None."""
    return next(iter(previews(b)), None)


def screen_source(b, a):
    """The asset whose lines overlay asset a shows on its device: `screen_from`, else the product previews taken in
    turn by the overlay assets that borrow one, so 2 ads never show the same screen while there is another."""
    if a.get("screen_from"):
        return _by(b, a["screen_from"])
    pool = [p for p in previews(b) if p is not a and not p.get("screen_from")] or [p for p in previews(b) if p is not a]
    if not pool:
        return None
    return pool[borrow_index(b, a) % len(pool)]


def borrow_index(b, a):
    """Place of overlay asset a among the overlay assets that borrow a product screen (0 when it borrows none)."""
    borrow = [x for x in b.get("assets") or [] if isinstance(x, dict) and look_of(x).get("overlay") and takes_screen(b, x)
              and not x.get("screen") and not x.get("screen_from") and not x.get("format")]
    return borrow.index(a) if a in borrow else 0


def split_areas(b, a):
    """(overlay text, screen lines) drawn on asset a."""
    if a.get("kind") == "package":
        return package_areas(b["offer"], b["language"]), []
    if not look_of(a).get("overlay"):
        return _drawn(b, a), []
    own = a.get("areas") or []
    if not takes_screen(b, a):
        return own, []
    if a.get("screen") or a.get("format"):
        return own, a.get("screen") or []
    src = screen_source(b, a)
    return own, _drawn(b, src) if src and src is not a else []


def asset_areas(b, a):
    """Every text drawn on asset a: overlay first, then the screen lines."""
    over, screen = split_areas(b, a)
    return over + screen


def check_screen(b, a, w, err):
    """Problems of a's screen and its `platforma`; -> (overlay, screen lines) for the word caps and text checks."""
    lk, own = look_of(a), a.get("areas") or []
    src, scr = a.get("screen_from"), a.get("screen")
    err += [w + ": " + e for e in platforma(a.get("platforma"), a.get("look"))[1]]
    if scr is not None and not (lk.get("overlay") and scr and _rows_ok(scr)):
        err.append(w + ": „screen“ je seznam {role, text} s řádky obrazovky, jen u looku reklamy, příspěvku nebo části")
        return own, []
    if src is not None:
        t = _by(b, src)
        if not (t and t is not a and t.get("kind") != "package" and t.get("areas") and t.get("screen_from") is None
                and not look_of(t).get("overlay")):
            err.append(w + ": „screen_from“ je slug jiné ukázky s „areas“ (ne package, reklama ani další screen_from)")
            return own, []
    if lk.get("overlay") and (scr or src) and not takes_screen(b, a):
        err.append(w + ": „screen“ a „screen_from“ patří jen ke scéně, která ukazuje zařízení (phone, laptop, screen…)")
    over, screen = split_areas(b, a)
    lines = screen if lk.get("overlay") else over
    device = (shows_device(a) or lk.get("device")) and surface(a, b) == "device"
    printed = isinstance(a.get("scene"), str) and SCREEN.search(shown(a["scene"]))
    if (lk.get("screen") or printed) and not lk.get("overlay") and not lines:
        err.append(w + ": scéna ukazuje obrazovku nebo stránky, tak potřebuje „areas“ se všemi texty na nich, nebo „screen_from“")
    elif device and len(lines) < MIN_LINES:
        err.append(w + ": scéna ukazuje zařízení, tak potřebuje aspoň %d řádky obrazovky: vlastní „areas“, u reklamy, "
                       "příspěvku nebo části „screen“, „screen_from“, nebo ukázku produktu, ze které je převezme" % MIN_LINES)
    return over, screen


def check_product(b, err):
    """`product` = the offer's product type; its preview (viewer zakaznik) has one of the type's looks. An asset's
    own `format` is a product type too."""
    for a in b.get("assets") or []:
        if isinstance(a, dict) and "format" in a and a["format"] not in PRODUCTS:
            err.append("%s: „format“ je jeden z: %s" % (a.get("slug"), ", ".join(PRODUCTS)))
    p = b.get("product")
    if p is None:
        return
    if p not in PRODUCTS:
        return err.append("„product“ je jeden z: " + ", ".join(PRODUCTS))
    looks = PRODUCTS[p]["preview"]
    if not any(isinstance(a, dict) and a.get("viewer") == "zakaznik" and a.get("look") in looks for a in b.get("assets") or []):
        err.append("„product“ %s potřebuje ukázku produktu s lookem %s" % (p, " nebo ".join(looks)))
