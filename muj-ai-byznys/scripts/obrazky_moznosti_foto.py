"""The paid photos of the ways and of each offer's product: `vyfot(...)` -> the Czech summary of obrazky_moznosti.py,
never an exception for a refusal; `po_reklamach(...)` = the same purchase inside the ads' photo door (obrazky_sada), right
after the ads; `odhad(...)` = the --dry-run list with prices, no key, no call, no ledger row.

Same door as the ads: every call is reserved in the plan's ledger (obrazky_rozpocet) at its high estimate before it is sent
and settled after, and its brakes (2 failed in a row, a price over the estimate) end the run. What does not fit the ledger, the key or the page is left as a drawing; nothing is tried twice.
A shot's `slozka` is its folder: m (way n) or a/b/c (the product, put into the offer's slot by obrazky_produkt.zarad).
"""
import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from obrazky_beh import estimate, shot_usd
from obrazky_klic import has_key, key_remaining, load_key, model, parametry, where
from obrazky_moznosti import FOTKY, SLOZKA, _json, _zapis, fotka
from obrazky_openrouter import (Failed, Stop, _usd, build_request, explain, generate, maybe_billed,
                                model_params)
from obrazky_rozpocet import otevri
from obrazky_texty import image_type

NARAZ, KVALITA = 2, "medium"
VELKA, MALA = 2_300_000, 400_000  # bytes of 1 photo: PNG, and the small format
PRIPONA = dict(zip(("image/jpeg", "image/webp", "image/png"), FOTKY))
KRESBY = "Možnosti mají nakreslené obrázky."


def _produkt(d):
    """The product photo in offer folder d (this step's file, or one the brief's paid path registered), or None."""
    import obrazky_produkt as op
    mine = next((f for f in (d / (op.SLUG + x) for x in FOTKY) if f.is_file()), None)
    from report.fotky import is_image
    if mine and is_image(mine):
        return mine
    ims = _json(d / "manifest.json").get("images")
    return next((d / x["file"] for x in ims if isinstance(x, dict) and op._fotka(d, x)), None) if isinstance(ims, list) else None


def _hotova(root, s):
    return fotka(root / SLOZKA, s["n"]) if s["slozka"] == SLOZKA else _produkt(root / s["slozka"])


def zarad_fotky(root, shots, jazyk):
    """Puts every finished product photo into its offer's slot (also one a cut-off run left unregistered)."""
    import obrazky_produkt as op
    for s in shots:
        d = root / s["slozka"]
        f = _produkt(d) if s["slozka"] != SLOZKA else None
        if not f:
            continue
        m = _json(d / "manifest.json")
        ims = [x for x in m.get("images") or [] if isinstance(x, dict)]
        if not any(x.get("file") == f.name for x in ims):  # last: a reader of a/'s 1st picture keeps the ad
            _zapis(d / "manifest.json", {**(m or {"version": 1, "language": jazyk}), "images": ims + [
                {"file": f.name, "slug": op.SLUG, "role": op.ROLE, "caption": s["caption"]}]})
        svg = d / op.SOUBOR
        op.zarad(d, svg.read_text(encoding="utf-8") if svg.is_file() else "", s["caption"], jazyk)


def odhad(root, shots, usd):
    """The --dry-run text: each shot in the paid order with its high price and whether the money left still holds it."""
    from obrazky_rozpocet import otevri
    with otevri(root.parent, root / SLOZKA, limit=usd) as r:  # root may not exist yet: no drawing in a dry run
        left = r.zbyva() if not r.proc() else 0  # a brake (e.g. „bez fotek“) buys nothing
    out, todo, m = [], [], model()[0]
    for s in shots:
        hi = shot_usd(s, m)[1]
        name = "%s/%s" % (s["slozka"], s["file"])
        if _hotova(root, s):
            out.append("%s · už hotová, nic nestojí" % name)
            continue
        fits = hi <= left
        left -= hi if fits else 0
        todo += [s] if fits else []
        out.append("%s · %s · %s\n  %s" % (name, _usd(hi), "vejde se" if fits else "nevejde se do limitu", s["prompt"]))
    return "\n".join(out + ["Koupí se: " + (estimate(todo, m) if todo else "nic") + ". Nic jsem nevolal."])


def _uloz(m, s, data):
    m.mkdir(parents=True, exist_ok=True)  # an offer folder the free drawing never made
    f = m / (s["file"] + PRIPONA[image_type(data)])
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(str(tmp), str(f))


def _jedna(m, s, fut, hi, model_id):
    """(cost or None when unknown, the photo is saved, why not, the run must stop) of 1 finished call."""
    cost = None
    try:
        data, _, cost = fut.result()
        _uloz(m, s, data)
        return None if cost is None else Decimal(str(cost)), True, None, False  # None: OpenRouter gave no price
    except Failed as f:
        known = Decimal(str(f.cost)) if f.cost is not None else hi if maybe_billed(f.status) else Decimal(0)
        return known, False, explain(f.status, f.body, model_id).replace(" přes --only", ""), f.status in (401, 402, 404)
    except Exception as e:  # 1 bad picture never loses the run or its spend total
        return hi if cost is None else Decimal(str(cost)), False, "nečekaná chyba (%s)" % type(e).__name__, False


def _kola(r, root, todo, key, params, hi, prekresli, m):
    """Rounds of NARAZ while the ledger has room -> (made, spent, last reason)."""
    made, spent, duvod, videl = 0, Decimal(0), None, r.nejvyssi(m) > 0
    with ThreadPoolExecutor(max_workers=NARAZ) as pool:
        while todo:
            fit = r.kolik(hi, min(NARAZ if videl else 1, len(todo)))
            if fit < 1:
                return made, spent, r.proc() or "další fotka by se nevešla do limitu %s" % _usd(min(r.limit, r.strop))
            batch, todo = todo[:fit], todo[fit:]
            cisla = [r.rezervuj(root / s["slozka"], s, m, KVALITA, hi) for s in batch]  # on disk before any call
            futs = [pool.submit(generate, key, build_request(m, s, params, KVALITA, small=True)) for s in batch]
            stop = False
            for s, i, fut in zip(batch, cisla, futs):
                cost, ok, proc, konec = _jedna(root / s["slozka"], s, fut, hi, m)
                znama, cost = cost is not None, hi if cost is None else cost
                r.uhrad(i, cost, ok, znama)
                made, spent, hi, videl = made + ok, spent + cost, max(hi, cost), videl or ok
                duvod, stop = proc or duvod, stop or konec
            prekresli()
            if stop:
                return made, spent, duvod
    return made, spent, duvod


def vyfot(root, shots, usd, misto, prekresli):
    """Photos for the shots under the pictures folder `root` that have none yet, in the given order, for at most `usd`;
    prekresli() registers them, rewrites the ways' manifest and returns the ways shown as a photo."""
    return _vyfot(root, shots, usd, misto, prekresli)[0]


def _pocty(root, shots, prekresli):
    """(ways shown as a photo, ways, products with a photo, products) once prekresli() registered what is on disk."""
    shown = len(prekresli())
    prod = [bool(_hotova(root, s)) for s in shots if s["slozka"] != SLOZKA]
    return shown, sum(s["slozka"] == SLOZKA for s in shots), sum(prod), len(prod)


def _vyfot(root, shots, usd, misto, prekresli):
    """(vyfot's text, why not every photo came or None, _pocty or None when no key)."""
    if where() == "claude.ai" or not has_key()[0]:
        return KRESBY, None, None
    made, spent, duvod = 0, Decimal(0), None
    try:
        with otevri(root, root / SLOZKA, limit=usd) as r:
            todo = [s for s in shots if not _hotova(root, s)]
            if not todo:
                return "Fotky možností už jsou hotové, nic dalšího nestojí.", None, _pocty(root, shots, prekresli)
            key = load_key()
            left = key_remaining(key)
            r.limit = r.limit if left is None else min(r.limit, left)
            m, params = parametry(*model(), print, model_params)
            mala = build_request(m, todo[0], params, KVALITA, small=True).get("output_format") in ("jpeg", "webp")
            misto -= sum(f.stat().st_size * 4 // 3 for f in (fotka(root / SLOZKA, s["n"]) for s in shots if s["slozka"] == SLOZKA) if f)
            vejde = max(0, misto // ((MALA if mala else VELKA) * 4 // 3))
            if not vejde:
                why = "stránka by s nimi byla moc těžká"
                return KRESBY + " Fotky nepřidávám, %s." % why, why, _pocty(root, shots, prekresli)
            hi = max(r.nejvyssi(m), shot_usd(todo[0], m)[1])
            made, spent, duvod = _kola(r, root, todo[:vejde], key, params, hi, prekresli, m)
            if not duvod and len(todo) > vejde:
                duvod = "víc fotek by stránku moc ztížilo"
    except Stop as s:
        duvod = str(s)
    pocty = _pocty(root, shots, prekresli)
    shown, ways, hotovo, prod = pocty
    out = "Fotky: nových %d, možností na stránce %d z %d%s. Cena %s." % (
        made, shown, ways, ", ostatní jsou nakreslené" if shown < ways else "", _usd(spent))
    out += " Fotky produktů nabídek: %d z %d." % (hotovo, prod) if prod else ""
    return out + (" Důvod: %s" % duvod.rstrip(".") + "." if duvod and (shown < ways or hotovo < prod) else ""), duvod, pocty


def fotky_planu(plan, usd):
    """The paid step of `obrazky_moznosti.py <plan> --max-usd` once the ways are drawn: _vyfot for the plan's ways and
    products, on the plan's ledger; already bought photos are never bought again."""
    import obrazky_moznosti as om
    m = plan.parent / om.OBRAZKY / SLOZKA
    radky, jazyk = om._radky(plan)
    shots = om.poradi(plan)
    return _vyfot(m.parent, shots, usd, om.misto(m),
                  lambda: (zarad_fotky(m.parent, shots, jazyk), om.manifest(m, om._zpusoby(radky), jazyk))[1])


PO = {"cs": (" Fotky možností: %d z %d%s.", ", ostatní jsou nakreslené", ", všechny jsou nakreslené",
             " Fotky produktů nabídek: %d z %d.", " Důvod: %s."),
      "sk": (" Fotky možností: %d z %d%s.", ", ostatné sú nakreslené", ", všetky sú nakreslené",
             " Fotky produktov ponúk: %d z %d.", " Dôvod: %s.")}


def _nabidky(root, rychly):
    """The offer folders whose brief passes: the ones an Úplný run still has to go through."""
    from obrazky_pokryti import nacti, offer_folder
    ok = set()
    for p in root.glob("[abc]/brief.json"):
        try:
            ok |= set() if offer_folder(p.parent.name, nacti(p, rychly), rychly) else {p.parent.name}
        except Stop:
            pass
    return ok


def po_reklamach(a, root, slozky, seen):
    """The ads' door (obrazky_sada._beh) buys the ways' and products' photos right after the ads, on the same plan ledger
    with the same --max-usd. -> (suffix of its 1 „Fotky:“ line, why not all came); ("", "") without the plan and its
    drawn ways beside `root`, after a dead key or no credit (`seen`), a brake, an --only fix, and while an Úplný run
    still has an offer folder to go (`slozky` = folders run so far, None = all at once). Never raises."""
    try:
        import obrazky_moznosti as om
        from stav_planu import PLAN_MD
        plan, m, r = root.parent / PLAN_MD, root / SLOZKA, getattr(a, "rozpocet", None)
        if getattr(a, "only", None) or "(401)" in seen or "(402)" in seen or r and r.proc():
            return "", ""
        if slozky is not None and _nabidky(root, getattr(a, "rychly", False)) - set(slozky):
            return "", ""
        if not plan.is_file() or not (m / om.MANIFEST).is_file() or om.nakresli(plan, root):
            return "", ""
        _, proc, pocty = fotky_planu(plan, a.max_usd)
        if not pocty:
            return "", ""
        (shown, ways, hotovo, prod), t = pocty, PO[om._radky(plan)[1]]
        out = t[0] % (shown, ways, t[1] if 0 < shown < ways else t[2] if shown < ways else "")
        out += t[3] % (hotovo, prod) if prod else ""
        return out, t[4] % proc.rstrip(".") if proc and (shown < ways or hotovo < prod) else ""
    except Exception as e:  # the ads' line and its state row must still come
        print("Obrázky možností se tentokrát nevyfotily: %s: %s" % (type(e).__name__, e))
        return "", ""
