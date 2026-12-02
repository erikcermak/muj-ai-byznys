"""The offer of brief v2: its arithmetic check and the package image composed from it.

Invariant: the offer adds up (parts = total, price < total; the multiplier shown only when it is
true and ≥ 2×), and the package shows exactly these lines, never the value sum itself.
"""
import json, math, re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from obrazky_texty import TIMES, MONEY, amount, image_type, norm

SCENES = json.loads(Path(__file__).with_name("obrazky-sceny.json").read_text(encoding="utf-8"))
LOOKS = json.loads(Path(__file__).with_name("obrazky-looky.json").read_text(encoding="utf-8"))
for _p in sorted(Path(__file__).parent.glob("obrazky-looky-*.json")):
    _x = json.loads(_p.read_text(encoding="utf-8"))
    LOOKS["looks"].update(_x.pop("looks"))
    LOOKS.update(_x)
STYLES = {k: v for p in sorted(Path(__file__).parent.glob("obrazky-styly-*.json"))
          for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
ROLES = ("canvas", "surface", "ink", "muted", "line", "accent")
HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def style_of(b, viewer="kupujici"):
    """The brief's design system; the seller's own web colours (`brand`) replace its colours on every image."""
    st, br = STYLES[b["style"]], b.get("brand")
    if not isinstance(br, dict) or _brand(br, None):
        return st
    return dict(st, colors=dict(st["colors"], **br["colors"]))


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def check_brand(b, base):
    """Colours come only from `style`, or from `brand` = the seller's own web colours and logo file."""
    return ["„%s“ v briefu není, barvy jsou ze „style“ nebo „brand“" % f for f in ("colors", "mood") if f in b] + (
        _brand(b["brand"], base) if "brand" in b else [])


def _brand(br, base):
    if not isinstance(br, dict) or set(br) - {"source", "colors", "logo"}:
        return ["„brand“ je objekt jen se „source“, „colors“ a „logo“"]
    err, c, src = [], br.get("colors"), br.get("source")
    if not (isinstance(src, str) and re.fullmatch(r"https?://[^\s\"'<>]+", src)):
        err.append("brand.source je adresa webu, ze kterého jsou barvy (https://…)")
    if not (isinstance(c, dict) and set(c) == set(ROLES) and all(isinstance(v, str) and HEX.fullmatch(v) for v in c.values())):
        err.append("brand.colors má přesně role %s, každou jako #RRGGBB" % ", ".join(ROLES))
    else:
        a, z = sorted((_lum(c["ink"]), _lum(c["canvas"])))
        if (z + 0.05) / (a + 0.05) < 4.5:
            err.append("brand.colors: ink a canvas jsou si moc podobné, text by nebyl čitelný (kontrast aspoň 4,5)")
    lg = br.get("logo")
    if lg is not None and base is not None:
        f = base / lg if isinstance(lg, str) and re.fullmatch(r"[\w.-]+\.(png|jpe?g|webp)", lg) else None
        if not f or not f.is_file() or f.stat().st_size > 5_000_000 or not image_type(f.read_bytes()[:16]):
            err.append("brand.logo je obrázek PNG, JPEG nebo WEBP do 5 MB vedle briefu (jen jméno souboru)")
    return err
TEXT_FIELDS = ("name", "total", "price", "price_monthly", "first_year", "multiplier", "guarantee", "scarcity")
LINES = ("price", "price_monthly", "first_year", "multiplier", "guarantee", "scarcity")


def _str(v):
    return isinstance(v, str) and v.strip() != ""


def _money(s):
    return MONEY.findall(norm(s))


MONTHLY = re.compile(r"měsíčn|mesačn", re.I)


REASON = re.compile(r",\s*(?:protože|jelikož|neboť|poněvadž|pretože|lebo|keďže)\b.*$", re.I | re.S)


def limit_only(text):
    """The note as a picture shows it: the limit, never the seller's reason for it (that stays in the plan)."""
    cut = REASON.sub("", text).rstrip(" ,")
    return cut + "." if cut != text.rstrip(" ,") and not cut.endswith((".", "!", "?")) else cut


def package_areas(offer, lang):
    """Value-stack areas for the package image, in reading order, straight from `offer`. Without a `total` every
    value is „v ceně“, so the rows carry their labels only; the note keeps the limit, not its reason. The total
    itself is never shown: a beginner reads a crossed-out „Celková hodnota“ as their own money (owner audit 12-02)."""
    p, w = SCENES["package"], SCENES["package"]["words"][lang]
    valued = _str(offer.get("total"))
    row = lambda label, value: [label, value] if valued else label
    areas = [{"role": p["title"], "text": offer["name"]}]
    areas += [{"role": p["item"], "text": row(i["label"], i["value"])} for i in offer["items"]]
    areas += [{"role": p["bonus"], "text": row(w["bonus"] + ": " + i["label"], i["value"])}
              for i in offer.get("bonuses") or []]
    areas +=[{"role": p[f], "text": limit_only(offer[f]) if f == "scarcity" else offer[f]} for f in LINES if _str(offer.get(f))]
    return areas


def _rows(o, err):
    total, curs = Decimal(0), set()
    rows = [("items", i) for i in o.get("items") or []] + [("bonuses", i) for i in o.get("bonuses") or []]
    for where, i in rows:
        if not (isinstance(i, dict) and _str(i.get("label")) and _str(i.get("value"))):
            err.append("offer.%s: každá položka má „label“ a „value“" % where)
            continue
        if len(i["label"].split()) > 7:
            err.append("offer.%s: „%s“ má víc než 7 slov" % (where, i["label"]))
        toks = _money(i["value"])
        if len(toks) > 1:
            err.append("offer.%s: „%s“ smí mít jen 1 částku" % (where, i["value"]))
        elif toks:
            amt, cur = amount(toks[0])
            # a monthly part value counts 12× in the total, as the plan's yearly „Hodnota celkem“ does (K8)
            total, curs = total + (amt or 0) * (12 if MONTHLY.search(i["value"]) else 1), curs | {cur}
    return total, curs


def _one(o, f, err):
    t = _money(o[f])
    if len(t) != 1:
        err.append("offer: „%s“ má přesně 1 částku s měnou" % f)
        return None, None
    return amount(t[0])


def _multiplier(o, tv, fy, err):
    m = TIMES.search(norm(o["multiplier"]))
    if not m:
        err.append("offer: „multiplier“ má číslo s × (třeba „Dostanete 2× víc, než zaplatíte“)")
        return
    got, q = Decimal(m.group(1).replace(",", ".")), tv / fy
    ok = {Decimal(math.floor(q)), q.quantize(Decimal(1), ROUND_HALF_UP)}
    if got not in ok and abs(got - q) > Decimal("0.05"):
        err.append("offer: „multiplier“ %s× nesedí: hodnota celkem ÷ cena za 1. rok = %s, tedy %s×"
                   % (m.group(1), str(q.quantize(Decimal("0.01"))).replace(".", ","), math.floor(q)))


GUARANTEE = {"cs": "Garance:", "sk": "Garancia:"}
FREE = {"cs": "zdarma", "sk": "zadarmo"}


def is_free(price):
    """A price that says nothing is paid (a gift, free content), in words."""
    return isinstance(price, str) and norm(price).strip(" .").lower() in FREE.values()


def check_gift(a, texts, lang, w, err):
    """A buyer's gift picture (own `format`) says „zdarma“ (SK „zadarmo“) and never shows 0 as an amount; other
    pictures of a free offer are held by the verbatim-token rule, where „0 Kč“ is no offer token."""
    if a.get("viewer") != "kupujici" or not a.get("format"):
        return
    blob = " ".join(norm(str(t)) for t in texts)
    if FREE[lang] not in blob.lower():
        err.append(w + ": dárek říká na obrázku „%s“" % FREE[lang])
    for t in MONEY.findall(blob):
        if not amount(t)[0]:
            err.append(w + ": dárek neukazuje „%s“, napiš „%s“" % (t, FREE[lang]))


def check_offer(o, lang="cs"):
    """Czech problem lines of the offer; [] = it adds up and the guarantee starts „Garance:“ (SK „Garancia:“)."""
    err, g = _sums(o), o.get("guarantee") if isinstance(o, dict) else None
    if _str(g) and not g.startswith(GUARANTEE[lang]):
        err.append("offer: „guarantee“ začíná slovem „%s“ (texty-obrazku.md)" % GUARANTEE[lang])
    return err


def missing_multiplier(o):
    """Brief only, on an offer check_offer passed (the report shows what the plan states): value ≥ 2× the first-year
    price needs „multiplier“, a one-off price too (K10: 5 372 Kč for 390 Kč)."""
    if not _str(o.get("total")) or _str(o.get("multiplier")) or is_free(o.get("price")):
        return []
    tv = amount(_money(o["total"])[0])[0]
    fy = amount(_money(o["first_year"] if _str(o.get("first_year")) else o["price"])[0])[0]
    q = tv / fy if fy else Decimal(0)
    return ["offer: doplň „multiplier“ (hodnota ÷ cena za 1. rok = %s×)" % math.floor(q)] if q >= 2 else []


def _sums(o):
    if not isinstance(o, dict):
        return ["chybí „offer“ (objekt s nabídkou z plánu)"]
    err = ["offer: chybí „%s“" % f for f in ("name", "price") if not _str(o.get(f))]
    err += ["offer: „%s“ je text, nebo null" % f for f in TEXT_FIELDS[3:]
            if o.get(f) is not None and not _str(o.get(f))]
    if not isinstance(o.get("items"), list) or not o["items"]:
        err.append("offer: „items“ je seznam částí nabídky [{label, value}]")
    if not isinstance(o.get("bonuses", []), list):
        err.append("offer: „bonuses“ je seznam [{label, value}]")
    if _str(o.get("price_monthly")) and not _str(o.get("first_year")):
        err.append("offer: s „price_monthly“ patří i „first_year“ (cena za 1. rok)")
    for f, need in (("price_monthly", ("měsíčn", "mesačn")), ("first_year", ("rok",))):
        if _str(o.get(f)) and not any(n in o[f].lower() for n in need):
            err.append("offer: „%s“ řekne slovem, co je to za částku (třeba „%s“)"
                       % (f, "4 900 Kč měsíčně" if f == "price_monthly" else "za 1. rok 69 800 Kč"))
    if err:
        return err
    total, curs = _rows(o, err)
    if err:
        return err
    if not _str(o.get("total")):
        if total or _str(o.get("multiplier")):
            err.append("offer: bez „total“ mají části jen „v ceně“ a „multiplier“ je null")
        return err
    if is_free(o["price"]):
        tv, _ = _one(o, "total", err)
        if tv is not None and tv != total:
            err.append("offer: „total“ %s nesedí se součtem částí a bonusů (%s)" % (o["total"], total))
        if any(_str(o.get(f)) for f in ("price_monthly", "first_year", "multiplier")):
            err.append("offer: s cenou „%s“ jsou „price_monthly“, „first_year“ a „multiplier“ null" % o["price"])
        return err
    (tv, tc), (pv, pc) = _one(o, "total", err), _one(o, "price", err)
    fy, fc = _one(o, "first_year", err) if _str(o.get("first_year")) else (pv, pc)
    if err:
        return err
    if len(curs | {tc, pc, fc}) > 1:
        err.append("offer: všechny částky jsou v 1 měně")
    if tv != total:
        err.append("offer: „total“ %s nesedí se součtem částí a bonusů (%s)" % (o["total"], total))
    if not pv < tv:
        err.append("offer: „price“ musí být nižší než „total“")
    q = tv / fy if fy else Decimal(0)
    if q < 2 and _str(o.get("multiplier")):
        err.append("offer: „multiplier“ dej null: hodnota ÷ cena za 1. rok je jen %s×, to na obrázek nepatří"
                   % str(q.quantize(Decimal("0.1"))).replace(".", ","))
    elif _str(o.get("multiplier")):
        _multiplier(o, tv, fy, err)
    return err

