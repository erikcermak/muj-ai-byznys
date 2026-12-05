"""The paid batch of obrazky.py: price estimate, rounds of PARALLEL calls, and the spend total.

Invariant: every call goes through the budget of the plan (a.rozpocet, obrazky_rozpocet.py): reserved at the high
estimate, settled at the real price; one that may have been billed (timeout, cut connection, 5xx, unexpected error)
counts at the high estimate. The 1st picture of a model is drawn alone: its price sizes the next rounds.
Images shrink toward MAX_SIDE but never under MIN_SHORT, never when C2PA-marked or a reference base
(Pillow optional: without it, full size).
"""
import base64, io, struct
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import obrazky_gif as gif
from obrazky_nabidka import SCENES
from obrazky_galerie import write_gallery
from obrazky_openrouter import Failed, _usd, build_request, explain, generate, maybe_billed, model_params, takes_reference

PARALLEL = 2
MAX_REF_BYTES = 20 * 1024 * 1024
MAX_SIDE, MIN_SHORT = 1200, 1080  # MIN_SHORT keeps 9:16 frames over the GIF builder's 720 px floor
MAX_PIXELS = 40_000_000  # over this the image is kept as sent, never decoded
NO_PIL = ("Obrázky ukládám v plné velikosti, chybí knihovna Pillow. Menší budou po: "
          "python3 -m pip install --user pillow")
KEPT_C2PA = "Obrázky se značkou původu AI (C2PA) ukládám v plné velikosti, zmenšení by značku smazalo."


def per_image(model):
    """(low, high) USD per high-quality image; low None = price unknown, high falls back to a safe guess."""
    p = SCENES["prices_usd"].get(model)
    return (Decimal(p[0]), Decimal(p[1])) if p else (None, Decimal(SCENES["unknown_image_usd"]))


def shot_usd(s, model):
    """(low, high) for 1 shot; a reference frame adds its input tokens."""
    lo, hi = per_image(model)
    ref = Decimal(SCENES["reference_usd"]) if s.get("follow") or s.get("inspiration") else Decimal(0)
    return (None if lo is None else lo + ref), hi + ref


def estimate(todo, model):
    n, (lo, hi) = len(todo), per_image(model)
    hi = sum(shot_usd(s, model)[1] for s in todo)
    lo = None if lo is None else sum(shot_usd(s, model)[0] for s in todo)
    s0, s1 = SCENES["seconds_per_image"]
    rounds = -(-n // PARALLEL)
    price = ("cena asi %s až %s" % (_usd(lo), _usd(hi))) if lo is not None else "cena neznámá"
    return "%d %s · %s · čas asi %d až %d min" % (n, "obrázek" if n == 1 else "obrázky" if n < 5 else "obrázků", price, max(1, rounds * s0 // 60), -(-rounds * s1 // 60))


def pillow(say):
    """PIL.Image, or None after 1 line that pictures stay full size."""
    try:
        from PIL import Image
        return Image
    except ImportError:
        say(NO_PIL)
        return None


def _c2pa(data):
    """True when data carries C2PA provenance: a PNG caBX chunk, a JPEG APP11 JUMBF box or a WEBP C2PA chunk."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 8 <= len(data):
            n, kind = struct.unpack(">I4s", data[i:i + 8])
            if kind in (b"caBX", b"IEND"):
                return kind == b"caBX"
            i += 12 + n
    elif data[:2] == b"\xff\xd8":
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF and data[i + 1] != 0xDA:
            if data[i + 1] == 0xFF:  # fill byte before a marker
                i += 1
                continue
            n = int.from_bytes(data[i + 2:i + 4], "big")
            if data[i + 1] == 0xEB and (b"jumb" in data[i + 4:i + 2 + n] or b"c2pa" in data[i + 4:i + 2 + n]):
                return True
            i += 2 + n
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        i = 12
        while i + 8 <= len(data):
            kind, n = data[i:i + 4], int.from_bytes(data[i + 4:i + 8], "little")
            if kind == b"C2PA" or (kind[:3] != b"VP8" and b"jumb" in data[i + 8:i + 8 + n]):
                return True
            i += 8 + n + (n & 1)
    return False


def shrink(Image, data, note=None):
    """data scaled so its long side is MAX_SIDE, its short side never under MIN_SHORT: same format and ratio, never
    upscaled. The original bytes when Image is None, the image is small enough, over MAX_PIXELS (not decoded),
    unreadable, or carries C2PA provenance (then note() is called: re-encoding would strip the AI mark)."""
    if Image is None:
        return data
    if _c2pa(data):
        if note:
            note()
        return data
    try:
        with Image.open(io.BytesIO(data)) as im:
            (w, h), fmt = im.size, im.format
            scale = max(MAX_SIDE / max(w, h), MIN_SHORT / min(w, h))
            if fmt not in ("PNG", "JPEG", "WEBP") or w * h > MAX_PIXELS or scale >= 1:
                return data
            small = im.resize(tuple(max(round(v * scale), MIN_SHORT) for v in (w, h)), Image.LANCZOS)
            buf = io.BytesIO()
            small.save(buf, fmt, **({"optimize": True} if fmt == "PNG" else {"quality": 90}))
            return buf.getvalue()
    except Exception:  # an image Pillow cannot shrink is still saved as the provider sent it
        return data


def _reference(s, out, model, params, say, base):
    """data URL of the frame s follows, else of its inspiration image (path from the brief folder), or None."""
    if not (s.get("follow") or s.get("inspiration")):
        return None
    if not takes_reference(model, params):
        say("%s kreslím bez předlohy, model ji neumí nebo je katalog nedostupný." % s["file"])
        return None
    p = gif.present(out, s["follow"]) if s.get("follow") else base / s["inspiration"]
    if not p or not p.is_file() or p.stat().st_size > MAX_REF_BYTES:
        say("%s kreslím bez předlohy, obrázek %s %s." % (s["file"], s.get("follow") or s["inspiration"],
                                                          "ve složce chybí" if s.get("follow") else "chybí"))
        return None
    media = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/" + p.suffix[1:].lower()
    return "data:%s;base64,%s" % (media, base64.b64encode(p.read_bytes()).decode("ascii"))


def draw(a, b, todo, key, out, shot_list, demo, say):
    """Generate in rounds of PARALLEL; bases before the frames that follow them. -> (done, spent)."""
    from obrazky_klic import parametry
    a.model, params = parametry(a.model, getattr(a, "zdroj", "zadaný"), say, model_params)
    seen = a.rozpocet.nejvyssi(a.model)  # the highest actual price so far, also from the offers before this one
    st = {"done": [], "spent": Decimal(0), "flying": 0, "total": len(todo), "seen": seen,
          "hi": max([seen] + [shot_usd(s, a.model)[1] for s in todo]), "pil": pillow(say), "c2pa": False,
          "bases": {x["follow"] for x in shot_list if x.get("follow")}}
    pool = ThreadPoolExecutor(max_workers=PARALLEL)
    try:
        for phase in ([s for s in todo if not s.get("follow")], [s for s in todo if s.get("follow")]):
            if not _rounds(a, b, phase, key, out, shot_list, demo, params, st, pool, say):
                break
    except KeyboardInterrupt:
        say("Přerušeno. Zatím to stálo asi %s%s." % (_usd(st["spent"]), ", rozpracované obrázky mohou přidat až %s"
                                                     % _usd(st["hi"] * st["flying"]) if st["flying"] else ""))
        raise
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return st["done"], st["spent"]


def _one(a, b, s, fut, out, shot_list, demo, st, say):
    """Cost of 1 finished call (known, or the high estimate when it may have been billed); fatal flag."""
    guess, cost = max(shot_usd(s, a.model)[1], st["seen"]), None
    try:
        data, media, cost = fut.result()
        st["znama"], cost = cost is not None, guess if cost is None else Decimal(str(cost))
        name = s["file"] + {"image/jpeg": ".jpg", "image/webp": ".webp"}.get(media, ".png")
        keep = s["file"] in st["bases"]  # followers, now or in a later --only run, read a base as their reference
        if keep and st["pil"] and _c2pa(data):
            _kept(st, say)
        (out / name).write_bytes(data if keep else shrink(st["pil"], data, lambda: _kept(st, say)))
        st["done"].append(name)
        write_gallery(out, b, shot_list, demo)
        say("✓ " + str(out / name) + " · cena " + _usd(cost))
        st["seen"] = max(st["seen"], cost)
        return cost, False
    except Failed as f:
        say("✗ " + s["caption"] + ": " + explain(f.status, f.body, a.model))
        known = Decimal(str(f.cost)) if f.cost is not None else None
        return (known if known is not None else guess if maybe_billed(f.status) else Decimal(0),
                f.status in (401, 402, 404))
    except Exception as e:  # last resort: 1 bad image never loses the run or its spend total
        say("✗ " + s["caption"] + ": nečekaná chyba (%s). Zkus ho znovu přes --only." % type(e).__name__)
        return (cost if isinstance(cost, Decimal) else guess), False


def _kept(st, say):
    if not st["c2pa"]:
        st["c2pa"] = True
        say(KEPT_C2PA)


def _rounds(a, b, phase, key, out, shot_list, demo, params, st, pool, say):
    i = 0
    while i < len(phase):
        fit = a.rozpocet.kolik(st["hi"], min(PARALLEL if st["seen"] else 1, len(phase) - i))
        if fit < 1:
            say("Zastavuji: %s. Hotovo %d z %d." % (a.rozpocet.proc(), len(st["done"]), st["total"]) if a.rozpocet.proc() else
                "Zastavuji: další obrázek by překročil limit --max-usd %s. Hotovo %d z %d."
                % (_usd(min(a.rozpocet.limit, a.rozpocet.strop)), len(st["done"]), st["total"]))
            return False
        reqs = [(s, build_request(a.model, s, params, a.quality, _reference(s, out, a.model, params, say,
                                                                            Path(a.brief).resolve().parent),
                                  small=getattr(a, "rychly", False) or not (s.get("follow") or s["file"] in st["bases"])))  # light on the page; GIF frames stay PNG
                for s in phase[i:i + fit]]
        rows = [a.rozpocet.rezervuj(out, s, a.model, a.quality, st["hi"]) for s, _ in reqs]  # on disk before any call
        batch = [(s, n, pool.submit(generate, key, r)) for (s, r), n in zip(reqs, rows)]
        i, st["flying"], fatal = i + fit, fit, False
        for s, n, fut in batch:
            had = len(st["done"])
            cost, stop = _one(a, b, s, fut, out, shot_list, demo, st, say)
            a.rozpocet.uhrad(n, cost, len(st["done"]) > had, st.pop("znama", True))
            st["spent"], st["hi"], st["flying"] = st["spent"] + cost, max(st["hi"], cost), st["flying"] - 1
            fatal = fatal or stop
        if fatal:
            return False
    return True
