"""The brand logo's bytes: the size check, the re-encode and what the picture rules need to know about it.

logo_png(data) -> (png, w, h)|None   a logo ≤512 px and ≤100 KB (the declared size is read before any decode).
rozbor(png) -> {w, h, shape, ink, mark}|None   shape wordmark|mark from width ÷ height; ink light|dark from the visible
    pixels (None when they cannot be read); mark = a square PNG of the sign left of a clear transparent gap, else None.
barva_loga(png) -> #RRGGBB|None      the logo's most used colourful colour.
Works without Pillow for the logo_png output and plain 8-bit PNGs (a member's bare Python).
"""
import colorsys, io, struct, zlib
from functools import lru_cache

try:
    from PIL import Image
except ImportError:  # a member's plain Python: only an already small PNG is kept
    Image = None

PNG = b"\x89PNG\r\n\x1a\n"
MAX_SIDE, MAX_LOGO, MAX_RAW, MAX_DECLARED = 512, 100_000, 2_000_000, 4096
WORDMARK = 2.2  # width ÷ height from which a logo reads as a written name, not a sign
ALPHA = 128


def _png_size(data):
    if data[:8] == PNG and data[12:16] == b"IHDR" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None


def png_ok(data, w=None, h=None):
    size = _png_size(data)
    return bool(size) and len(data) <= MAX_LOGO and max(size) <= MAX_SIDE and min(size) >= 1 and (w is None or size == (w, h))


def logo_png(data):
    """(png bytes, w, h) of a logo ≤512 px and ≤100 KB, or None. The declared size is read before any decode."""
    if not isinstance(data, bytes) or len(data) > MAX_RAW:
        return None
    size = _png_size(data)
    if Image is None:
        return (data, *size) if size and png_ok(data) else None
    old, Image.MAX_IMAGE_PIXELS = Image.MAX_IMAGE_PIXELS, MAX_DECLARED ** 2  # only here: other scripts open big photos
    try:
        im = Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP"))
        if max(size or im.size) > MAX_DECLARED or max(im.size) > MAX_DECLARED:
            return None
        im.load()
        im = im.convert("RGBA")
        for side in (MAX_SIDE, 256, 128):
            im.thumbnail((side, side))
            buf = io.BytesIO()
            im.save(buf, "PNG", optimize=True)
            if buf.tell() <= MAX_LOGO:
                return buf.getvalue(), im.width, im.height
    except Exception:
        return None
    finally:
        Image.MAX_IMAGE_PIXELS = old
    return None


def _chunks(data):
    i = 8
    while i + 8 <= len(data):
        n, t = struct.unpack(">I4s", data[i:i + 8])
        yield t, data[i + 8:i + 8 + n]
        i += 12 + n


def _decode(data):
    """Rows of RGBA tuples of a non-interlaced 8-bit PNG, None for any other kind."""
    head, idat, pal, trns = None, b"", None, b""
    for t, d in _chunks(data):
        head, idat = (d if t == b"IHDR" else head), idat + (d if t == b"IDAT" else b"")
        pal, trns = (d if t == b"PLTE" else pal), (d if t == b"tRNS" else trns)
    if not head:
        return None
    w, h, depth, kind, _, _, lace = struct.unpack(">IIBBBBB", head)
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(kind)
    if depth != 8 or lace or not bpp or (kind == 3 and not pal):
        return None
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a, b, c = line[x - bpp] if x >= bpp else 0, prev[x], prev[x - bpp] if x >= bpp else 0
            p = a + b - c
            pr = a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c
            line[x] = (line[x] + (0, a, b, (a + b) // 2, pr)[f]) & 255
        prev = line
        px = [line[i:i + bpp] for i in range(0, stride, bpp)]
        if kind == 3:
            px = [pal[3 * v[0]:3 * v[0] + 3] + bytes([trns[v[0]] if v[0] < len(trns) else 255]) for v in px]
        rows.append([tuple(v) if kind in (3, 6) else (v[0], v[0], v[0], v[1] if kind == 4 else 255) if kind in (0, 4)
                     else (v[0], v[1], v[2], 255) for v in px])
    return rows


def _pixels(png):
    if Image is not None:
        try:
            im = Image.open(io.BytesIO(png), formats=("PNG",)).convert("RGBA")
            d = list(zip(*[iter(im.tobytes())] * 4))
            return [d[y * im.width:(y + 1) * im.width] for y in range(im.height)]
        except Exception:
            return None
    try:
        return _decode(png)
    except (zlib.error, struct.error, IndexError, ValueError):
        return None


def _encode(rows):
    w, h = len(rows[0]), len(rows)
    body = b"".join(b"\x00" + bytes(v for p in r for v in p) for r in rows)
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    return PNG + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(body, 9)) + ch(b"IEND", b"")


def _ink(rows):
    vis = [p for r in rows for p in r if p[3] >= ALPHA]
    if not vis:
        return None
    light = sum(colorsys.rgb_to_hls(p[0] / 255, p[1] / 255, p[2] / 255)[1] for p in vis) / len(vis)
    return "light" if light >= .6 else "dark"


def _mark(rows):
    """The sign left of a transparent gap of ≥12 % of the height, padded square; None when there is no such gap."""
    h, w = len(rows), len(rows[0])
    cols = [any(rows[y][x][3] >= ALPHA for y in range(h)) for x in range(w)]
    start = next((x for x, c in enumerate(cols) if c), None)
    if start is None:
        return None
    end = next((x for x in range(start, w) if not cols[x]), w)
    gap = next((x for x in range(end, w) if cols[x]), w) - end
    if end == w or gap < max(3, h * .12) or not .5 <= (end - start) / h <= 1.6:
        return None
    ys = [y for y in range(h) if any(rows[y][x][3] >= ALPHA for x in range(start, end))]
    box = [r[start:end] for r in rows[ys[0]:ys[-1] + 1]]
    side = max(len(box), end - start)
    top, left = (side - len(box)) // 2, (side - (end - start)) // 2
    clear = (0, 0, 0, 0)
    out = [[clear] * side for _ in range(side)]
    for y, r in enumerate(box):
        out[top + y][left:left + len(r)] = list(r)
    return _encode(out)


@lru_cache(maxsize=8)
def rozbor(png):
    """{w, h, shape, ink, mark} of a logo PNG (bytes), or None when it is no PNG."""
    size = _png_size(png) if isinstance(png, bytes) else None
    if not size:
        return None
    w, h = size
    rows = _pixels(png)
    shape = "wordmark" if w / h >= WORDMARK else "mark"
    mark = _mark(rows) if rows and shape == "wordmark" else None
    return {"w": w, "h": h, "shape": shape, "ink": _ink(rows) if rows else None, "mark": mark}


def barva_loga(data):
    """The logo's most used colourful pixel colour as #RRGGBB, or None (no Pillow, a grey logo, or not a logo_png PNG)."""
    if Image is None or not data or not png_ok(data):  # bounded bytes only, whoever calls
        return None
    try:
        im = Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP")).convert("RGBA").resize((48, 48))
    except Exception:
        return None
    count = {}
    for r, g, b, a in im.getdata():
        _, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if a > 200 and s >= .25 and .12 <= l <= .85:
            k = (r // 16 * 16 + 8, g // 16 * 16 + 8, b // 16 * 16 + 8)
            count[k] = count.get(k, 0) + 1
    best = max(count.items(), key=lambda x: x[1], default=None)
    return "#%02X%02X%02X" % best[0] if best and best[1] >= 48 else None
