"""Pictures of the page: real image files by their bytes (SEC-3), a plan's offer pictures from its manifests, and the
picture sources (OUT/img copies or data: URIs). No Pillow. Split out of html.py, which re-exports every name here.
"""
import base64, json, os, re, struct
from pathlib import Path

IMAGE_MAGIC = {".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".webp": (b"RIFF",)}
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}
WEB_ENV = "MUJ_AI_BYZNYS_STRANKA"  # the web runner sets it to "web" (plan 2026-12-08)
NAME = re.compile(r"[a-z]-[0-9A-Za-z][0-9A-Za-z._-]{0,80}\.(?:png|jpe?g|webp)")  # always fullmatch


def na_webu():
    """True only when the web hosts this page (WEB_ENV == "web"): photos have no page-weight cap and win every slot, a
    slot without one shows its drawing. Unset or any other value = the standalone skill. A runner property, never plan
    state a model could write."""
    return os.environ.get(WEB_ENV) == "web"


def size(path):
    """(width, height) of a PNG, JPEG or SVG file, or None; read from the bytes, no Pillow."""
    b = Path(path).read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b) - 9:
            seg, ln = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
            if seg in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + ln
    m = re.search(rb'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', b[:2000])
    return (round(float(m.group(1))), round(float(m.group(2)))) if m else None


def is_image(f):
    """A real PNG/JPEG/WebP/SVG by its bytes, not only its name (SEC-3)."""
    b = f.read_bytes()[:1024]
    if f.suffix.lower() == ".svg":
        return re.match(rb"\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*)*<svg\b", b, re.S) is not None
    ok = any(b.startswith(x) for x in IMAGE_MAGIC.get(f.suffix.lower(), ()))
    return ok and (f.suffix.lower() != ".webp" or b[8:12] == b"WEBP")


def role(im):
    """THE slot of 1 manifest entry: its `role`, else its slug's kind (produkt, produkt-1 → produkt; reklama-2, pribeh →
    reklama); the paid gallery writes no role, so `produkt-1.jpg` is a product by its slug alone."""
    slug = str(im.get("slug") or "")
    return str(im.get("role") or "") or ("produkt" if slug.startswith("produkt") else
                                          "reklama" if slug.startswith("reklama") or slug == "pribeh" else slug)


def manifest(obrazky, letter):
    """The picture manifest of 1 folder as a dict, {} when it is missing or broken."""
    mf = Path(obrazky) / letter.lower() / "manifest.json" if obrazky else None
    try:
        m = json.loads(mf.read_text(encoding="utf-8")) if mf and mf.is_file() else {}
    except (OSError, ValueError):
        return {}
    return m if isinstance(m, dict) else {}


def pictures(obrazky, letter, root=None):
    """Every picture of 1 offer in manifest order, the cover first; folder „m“ holds the ways' pictures, each with its
    way number `n`. A file outside `root`, a missing file or a non-image is skipped (SEC-3).
    Returns [{file, caption, letter}] plus n where the manifest has it."""
    found = manifest(obrazky, letter).get("images")
    if not isinstance(found, list):
        return []
    d, base, out = Path(obrazky) / letter.lower(), Path(root or obrazky).resolve(), []
    for im in found:
        name = str(im.get("file") or "") if isinstance(im, dict) else ""
        f = (d / name).resolve()
        if not name or not f.is_relative_to(base) or not f.is_file() or f.suffix.lower() not in MIME or not is_image(f):
            continue
        n = {"n": im["n"]} if type(im.get("n")) is int else {}
        out.append({"file": str(f), "caption": str(im.get("caption") or ""), "letter": letter.lower(), **n})
    return out


class Pics:
    """Picture sources: files copied to OUT/img as `<letter>-<name>` (hosted), or data: URIs (standalone, and SVG)."""

    def __init__(self, out, standalone=False):
        self.out, self.standalone, self.copies = Path(out), standalone, {}

    def src(self, pic):
        p = Path(pic["file"])
        name = "%s-%s" % (pic["letter"], p.name)
        if self.standalone or p.suffix.lower() == ".svg" or not NAME.fullmatch(name):
            return "data:%s;base64,%s" % (MIME[p.suffix.lower()], base64.b64encode(p.read_bytes()).decode())
        self.copies[name] = p
        return "img/" + name

    def img(self, pic, cls=""):
        wh = size(pic["file"])
        dims = ' width="%d" height="%d"' % wh if wh else ""
        c = ' class="%s"' % cls if cls else ""
        return '<img src="%s"%s alt="%s"%s>' % (self.src(pic), dims, esc(pic["caption"]), c)

    def write(self):
        if self.copies:
            (self.out / "img").mkdir(parents=True, exist_ok=True)
            for name, src in self.copies.items():
                (self.out / "img" / name).write_bytes(src.read_bytes())


from .html import esc  # noqa: E402  last: html.py re-exports this module, either may load first
