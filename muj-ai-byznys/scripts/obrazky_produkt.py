"""The product picture of every offer, drawn free (no key, no network): `nakresli(plan, obrazky) -> 0|1`, never raises.

Each offer folder a/ b/ c/ gets SOUBOR (kresleni.moznost.produkty: the SOLD thing's kind, the offer's name as its title,
the brand or the offer's own hue, no price) and 1 manifest entry {file, slug, role: produkt, caption} that the short
page puts on the offer card (report/kratce.sloty). `zarad` is the only writer of that entry: every other entry and key
of manifest.json stays in place, the drawing goes last; a photo of the product (a raster `produkt-N` picture of the
brief, the paid path, or `produkt.jpg` with role produkt) holds the slot instead and the drawing goes, so there is never
a 2nd one; a role-less `produkt-N` counts too (report.fotky.role). obrazky_galerie keeps this entry when it rewrites
manifest.json; both picture steps still call this after it (obrazky_zplanu_brief.write_from_plan, report/uplnost.moznosti).
prompty(plan) = the paid photo prompt of each offer's product, built like a way's (obrazky_moznosti.poradi buys them).
"""
from pathlib import Path

import obrazky_moznosti_texty as ot
import obrazky_rychle
import znacka
from kresleni.moznost import produkty
from obrazky_druh import platforma
from obrazky_moznosti import _barvy, _json, _popis, _prompt, _zapis
from obrazky_zplanu import _offer_heads, plan_letters
from obrazky_zplanu_format import offer_kind

SOUBOR, SLUG, ROLE = "produkt.svg", "produkt", "produkt"
POPISEK = {"cs": "Ukázka, co klient dostane: %s", "sk": "Ukážka, čo klient dostane: %s"}
FOTKY = (".jpg", ".jpeg", ".webp", ".png")


def _fotka(d, im):
    """True for a real photo of the product in folder d."""
    from report.fotky import is_image, role
    f = d / str(im.get("file") or "")
    return role(im) == ROLE and f.suffix.lower() in FOTKY and f.parent == d and f.is_file() and is_image(f)


def zarad(d, svg, caption, jazyk):
    """Puts the drawing into the product slot of offer folder d; False when a product photo holds the slot."""
    d = Path(d)
    m = _json(d / "manifest.json")
    ims = [x for x in m.get("images") or [] if isinstance(x, dict) and x.get("file") != SOUBOR] \
        if isinstance(m.get("images"), list) else []
    photo = any(_fotka(d, x) for x in ims)
    f = d / SOUBOR
    if photo:
        f.unlink(missing_ok=True)
    else:
        if not f.is_file() or f.read_text(encoding="utf-8") != svg:
            f.write_text(svg, encoding="utf-8")
        ims.append({"file": SOUBOR, "slug": SLUG, "role": ROLE, "caption": caption})  # last: order-readers keep their 1st picture
    new = {**(m or {"version": 1, "language": jazyk}), "images": ims}
    if new != m:
        _zapis(d / "manifest.json", new)
    return not photo


def nakresli(plan, obrazky):
    """Draws the product of every offer of the plan into obrazky/<letter>/; 0 = done (or no offers), 1 = failed and
    said why in 1 line. The page and the ads stand without it."""
    try:
        text = Path(plan).read_text(encoding="utf-8")
        jazyk, heads = obrazky_rychle.jazyk(text), _offer_heads(text)
        nab = [{"letter": L, "name": (heads.get(L) or (None,))[0], "kind": offer_kind(text, L)} for L in plan_letters(text)]
        for o, svg in zip(nab, produkty(nab, jazyk, obrazky)):
            d = Path(obrazky) / o["letter"].lower()
            d.mkdir(parents=True, exist_ok=True)
            cap = POPISEK[jazyk] % o["name"] if o["name"] else POPISEK[jazyk].split(":")[0]
            zarad(d, svg, cap, jazyk)
        return 0
    except Exception as e:
        print("Obrázky produktů se nepodařilo nakreslit: %s: %s" % (type(e).__name__, e))
        return 1


def prompty(plan):
    """[{slozka, file, caption, prompt, ratio}]: 1 photo of each offer's SOLD thing, built like a way's (plan and UI words only)."""
    text, brand = Path(plan).read_text(encoding="utf-8"), znacka.nacti(Path(plan).parent)
    jazyk, heads, out = obrazky_rychle.jazyk(text), _offer_heads(text), []
    ctx = ot.kontext(text, [], jazyk, brand)
    nab = [(L, (heads.get(L) or ("",))[0] or "") for L in plan_letters(text)]
    for (L, name), b in zip(nab, _barvy(brand, [n for _, n in nab])):
        kind = offer_kind(text, L)
        look, areas, *_ = ot.obrazovka({"hotova_vec": "„%s“" % name if name else ""}, kind, platforma(name), dict(ctx, znacka=None))
        out.append({"slozka": L.lower(), "file": SLUG, "ratio": "1:1", "caption": POPISEK[jazyk] % name if name else
                    POPISEK[jazyk].split(":")[0], "prompt": _prompt(name, _popis(name) + "." if name else "", kind, look, areas, _popis(name, 120), jazyk, b)})
    return out
