"""Looping GIFs for obrazky.py, made locally and free from images already in the folder.

zoom = slow push-in on 1 image; kroky = 2 to 4 images in order, each held, with a short crossfade.
A kroky frame with the same `scene` as the first one is drawn with the first as reference (follows()).
Invariant: a GIF adds no words, every letter comes from a generated image. Pillow is imported only
in make(), so the validator and the dry run stay standard library.
"""
import io, re

from obrazky_nabidka import style_of

RASTER = (".png", ".jpg", ".webp")  # Pillow and the paid reference frame read only these
IMAGE_EXT = RASTER + (".svg",)
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
MAX_GIFS, SECONDS = 3, (3, 8)
FROM = {"zoom": (1, 1), "kroky": (2, 4)}
MAX_BYTES = 15 * 1024 * 1024
# quality first: (max width, fps) steps, fps down before width, never under 720 px; the first that fits wins
LADDER = ((1080, 15), (1080, 12), (1080, 10), (900, 10), (720, 10))
ZOOM, END_HOLD_MS, FADE_S = 1.12, 700, 0.4
NO_PIL = ("GIFy potřebují knihovnu Pillow. Spusť: python3 -m pip install --user pillow "
          "a pak skript znovu s --gifs-only. Obrázky to neovlivní.")


def present(out, stem, exts=RASTER):
    return next((out / (stem + e) for e in exts if (out / (stem + e)).is_file()), None)


def follows(gifs, frames):
    """{follower slug: base slug}: kroky frames sharing the first frame's scene are drawn from it."""
    out = {}
    for g in gifs or []:
        src = g.get("from") if isinstance(g, dict) and g.get("kind") == "kroky" else None
        if isinstance(src, list) and src and all(x in frames for x in src):
            out.update({x: src[0] for x in src[1:] if x != src[0] and frames[x][1] == frames[src[0]][1]})
    return out


def _same_scene(src, frames, w, bases, err):
    base = frames[src[0]]
    for x in src[1:]:
        if frames[x][1] != base[1]:
            continue
        if frames[x][0] != base[0]:
            err.append(w + ": krok %s má stejnou „scene“ jako %s, tak potřebuje i stejné „ratio“" % (x, src[0]))
        if bases.setdefault(x, src[0]) != src[0] or x in bases.values():
            err.append(w + ": krok %s navazuje jen na 1 obrázek a sám není první krok jiného GIFu" % x)
    if src[0] in bases:
        err.append(w + ": první krok %s už navazuje na %s" % (src[0], bases[src[0]]))


def check_gifs(gifs, frames, text):
    """Problems of brief["gifs"] as Czech lines; called by the one brief validator.

    frames = {asset slug: (ratio, scene)} (GIF slugs must differ, --only shares 1 name list);
    text(where, s) checks shown words.
    """
    if gifs is None or gifs == []:
        return []
    if not isinstance(gifs, list) or not 1 <= len(gifs) <= MAX_GIFS:
        return ["„gifs“ je seznam 1 až %d GIFů" % MAX_GIFS]
    err, seen, slugs, bases = [], set(frames), frames, {}
    for n, g in enumerate(gifs, 1):
        if not isinstance(g, dict):
            err.append("gifs[%d] není objekt" % n)
            continue
        slug, kind, src, s = g.get("slug"), g.get("kind"), g.get("from"), g.get("seconds")
        w = "gifs[%d] (%s)" % (n, slug)
        if not (isinstance(slug, str) and re.fullmatch(SLUG, slug) and len(slug) <= 40):
            err.append(w + ": „slug“ jen a-z, 0-9 a -")
        elif slug in seen:
            err.append(w + ": „slug“ už je použitý (i mezi assets)")
        seen.add(slug)
        if kind not in FROM:
            err.append(w + ": „kind“ je zoom nebo kroky")
        lo, hi = FROM.get(kind, (1, 4))
        if not (isinstance(src, list) and lo <= len(src) <= hi and all(isinstance(x, str) for x in src)):
            err.append(w + ": „from“ je seznam %s slugů z assets" % ("1" if kind == "zoom" else "2 až 4"))
        else:
            if [x for x in src if x not in slugs]:
                err.append(w + ": „from“ zná jen slugy z assets: " + ", ".join(x for x in src if x not in slugs))
            if len(set(src)) != len(src):
                err.append(w + ": „from“ má každý obrázek jen jednou")
            elif kind == "kroky" and all(x in slugs for x in src):
                _same_scene(src, frames, w, bases, err)
        if not (type(s) is int and SECONDS[0] <= s <= SECONDS[1]):
            err.append(w + ": „seconds“ je celé číslo %d až %d" % SECONDS)
        if isinstance(g.get("caption"), str) and g["caption"].strip():
            text(w + " caption", g["caption"])
        else:
            err.append(w + ": chybí „caption“")
    return err


def jobs(b, shots):
    """One GIF job per brief gif, in brief order; shots give each asset's file stem."""
    stem = {s["slug"]: s["file"] for s in shots}
    return [{"slug": g["slug"], "file": "g%d-%s" % (n, g["slug"]), "kind": g["kind"], "from": g["from"],
             "sources": [stem[x] for x in g["from"]], "seconds": g["seconds"], "caption": g["caption"],
             "bg": style_of(b)["colors"]["canvas"]} for n, g in enumerate(b.get("gifs") or [], 1)]


def plan_line(todo):
    parts = ["%s.gif (%s: %s, %d s)" % (j["file"], j["kind"], " ➜ ".join(j["from"]), j["seconds"]) for j in todo]
    return "GIFy zdarma z hotových obrázků, udělají se samy po obrázcích: " + ", ".join(parts)


def _ticks(n, fps):
    """n frame times in ms on GIF's 10 ms grid that still add up to n / fps (15 fps = 70, 60, 70 ...)."""
    at = [round(100 * i / fps) * 10 for i in range(n + 1)]
    return [b - a for a, b in zip(at, at[1:])]


def _ease(t):
    return t * t * t * (t * (6 * t - 15) + 10)  # smootherstep: no jolt at start or end


def _zoom(Image, img, size, fps, seconds):
    n, (w, h) = max(2, round(fps * seconds)), img.size
    frames = []
    for i in range(n):
        z = 1 + (ZOOM - 1) * _ease(i / (n - 1))
        cw, ch = w / z, h / z
        box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)  # float box: no whole-pixel jitter
        frames.append(img.resize(size, Image.LANCZOS, box=box))
    # 1 shared palette, no dither: measured least flicker and smallest; per-frame or dithered palettes shimmer
    pal = frames[0].quantize(256, method=Image.Quantize.MEDIANCUT)
    durs = _ticks(n, fps)
    durs[-1] += END_HOLD_MS
    return [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames], durs


def _kroky(Image, ImageOps, imgs, size, fps, seconds, bg):
    k = len(imgs)
    shown = [ImageOps.pad(im, size, Image.LANCZOS, color=bg) for im in imgs]  # pad, never crop text
    fade = max(2, round(fps * FADE_S))
    steps = _ticks(fade, fps)
    hold = round(100 * seconds / k) * 10 - sum(steps)
    frames, durs = [], []
    for i in range(k):
        frames.append(shown[i])
        durs.append(hold)
        for m in range(1, fade + 1):
            frames.append(Image.blend(shown[i], shown[(i + 1) % k], m / (fade + 1)))
            durs.append(steps[m - 1])
    return [_best(Image, f) for f in frames], durs


def _best(Image, f):
    """Own 256-colour palette + Floyd-Steinberg: photo frames without banding (frames are held, no shimmer)."""
    return f.quantize(palette=f.quantize(256, method=Image.Quantize.MEDIANCUT), dither=Image.Dither.FLOYDSTEINBERG)


def _encode(Image, ImageOps, job, imgs, width, fps):
    w0, h0 = imgs[0].size
    size = (min(width, w0), round(h0 * min(width, w0) / w0))
    if job["kind"] == "zoom":
        src = imgs[0].copy()
        src.thumbnail((size[0] * 2, size[1] * 2), Image.LANCZOS)
        frames, durs = _zoom(Image, src, size, fps, job["seconds"])
    else:
        frames, durs = _kroky(Image, ImageOps, imgs, size, fps, job["seconds"], job["bg"])
    buf = io.BytesIO()
    frames[0].save(buf, "GIF", save_all=True, append_images=frames[1:], duration=durs, loop=0)
    return buf.getvalue(), size


def make(todo, out, say):
    """Build every GIF whose images are on disk -> GIFs made. Without Pillow: says NO_PIL, makes none."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        say(NO_PIL)
        return 0
    n = 0
    for j in todo:
        src = [present(out, s) for s in j["sources"]]
        if None in src:
            miss = [s for s, p in zip(j["sources"], src) if p is None]
            say("GIF %s přeskakuji, ve složce chybí obrázek %s. Udělej ho přes --only." % (j["slug"], ", ".join(miss)))
            continue
        try:
            imgs = [Image.open(p).convert("RGB") for p in src]
        except OSError:
            say("GIF %s přeskakuji, obrázek nejde přečíst. Udělej ho znovu přes --only." % j["slug"])
            continue
        for width, fps in LADDER:
            data, size = _encode(Image, ImageOps, j, imgs, width, fps)
            if len(data) <= MAX_BYTES:
                break
        path = out / (j["file"] + ".gif")
        path.write_bytes(data)
        n += 1
        big = "" if len(data) <= MAX_BYTES else ", víc než 15 MB i v nejmenší velikosti"
        say("✓ %s · %d×%d px, %d KB%s · zdarma" % (path, size[0], size[1], len(data) // 1024, big))
    return n
