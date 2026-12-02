"""Pictures from muj-ai-byznys-obrazky/<set>/manifest.json, each placed under its section of the plan.

Web mockups go under „Název, logo a ukázka“ (else „Jak to bude vypadat v praxi“), posts and ads under
„Reklamy a příspěvky“. A picture whose section is missing lands in a closing „Obrázky k plánu“.
Needs Pillow to turn the PNGs into JPEG; without it load() raises ImportError and the caller leaves pictures out.
"""
import io, json, sys
from pathlib import Path

from pdf_md import inline

WEB = ("název, logo", "názov, logo", "jak to bude vypadat", "ako to bude vyzerať")
ADS = ("reklamy a příspěvky", "reklamy a príspevky")


def _plain(runs):
    return "".join(t for t, _, _ in runs).strip()


_SEEN = {}


def load(folder):
    """[(manifest entry, path)] of the pictures that exist and open; accepts the set folder or its parent (uses a/).
    The one rule for both PDFs: a broken picture is left out with 1 line on stderr, the rest still go in."""
    d, out = Path(folder), []
    if not (d / "manifest.json").is_file() and (d / "a" / "manifest.json").is_file():
        d = d / "a"
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    ims = m.get("images") if isinstance(m, dict) else None
    _SEEN.clear()
    for im in ims if isinstance(ims, list) else []:
        name = im.get("file") if isinstance(im, dict) else None
        f = d / name if isinstance(name, str) and name else None
        if not f or not f.is_file() or f.resolve().parent != d.resolve():
            continue
        try:
            jpeg(f)
        except ImportError:
            raise
        except Exception:  # Pillow raises many kinds for a broken file
            print("Obrázek %s se do PDF nevložil, soubor nejde otevřít." % name, file=sys.stderr)
            continue
        out.append((im, f))
    return out


def jpeg(path, longest=1400):
    """(JPEG bytes, (w, h)); each file version is converted once per load(), however many PDFs use it."""
    st = Path(path).stat()
    key = (str(path), st.st_mtime_ns, st.st_size, longest)
    if key not in _SEEN:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((longest, longest))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=84, optimize=True)
            _SEEN[key] = buf.getvalue(), im.size
    return _SEEN[key]


def _section(blocks, names):
    for i, b in enumerate(blocks):
        if b[0] == "h" and b[1] <= 3 and any(n in _plain(b[2]).lower() for n in names):
            end = next((j for j in range(i + 1, len(blocks)) if blocks[j][0] == "h" and blocks[j][1] <= 3), len(blocks))
            return i, end
    return None


def _copy(pc):
    if not isinstance(pc, dict):
        return []
    sub = [("p", inline(t)) for t in str(pc.get("primary_text") or "").split("\n") if t.strip()]
    for lab, key in (("Nadpis", "headline"), ("Tlačítko", "cta")):
        if pc.get(key):
            sub.append(("p", inline("**%s:** %s" % (lab, pc[key]))))
    return [("quote", sub)] if sub else []


def hero(pictures):
    """(entry, path) of the web mockup to open a PDF with, a "hero" kind first; None without one."""
    web = [p for p in pictures if str(p[0].get("kind", "")).startswith("website")]
    return next((p for p in web if "hero" in str(p[0].get("kind", ""))), web[0] if web else None)


def offer(pictures):
    """(entry, path) of the picture that shows the offer: a "package" kind, else the first non-web one; or None."""
    rest = [p for p in pictures if not str(p[0].get("kind", "")).startswith("website")]
    return next((p for p in rest if "package" in str(p[0].get("kind", ""))), rest[0] if rest else None)


def place(blocks, pictures):
    """Blocks with ("img", jpeg, w, h, caption, max height) added; an existing heading named like the caption gets the
    picture under it, without a caption of its own."""
    adds, used, rest = {}, set(), []
    for im, path in pictures:
        data, (w, h) = jpeg(path)
        cap = str(im.get("caption") or "").strip()
        top = 360 if h > w else 470  # a tall phone picture would leave half a page empty
        pic = ("img", data, w, h, "", top)
        sec = _section(blocks, WEB if str(im.get("kind", "")).startswith("website") else ADS)
        hit = None
        if sec and cap:
            hit = next((j for j in range(sec[0] + 1, sec[1]) if j not in used and blocks[j][0] == "h"
                        and _plain(blocks[j][2]).lower().startswith(cap.lower())), None)
        if hit is not None:
            used.add(hit)
            adds.setdefault(hit + 1, []).append(pic)
            continue
        new = [pic[:4] + (cap, top)] + _copy(im.get("platform_copy"))
        if sec:
            adds.setdefault(sec[1], []).extend(new)
        else:
            rest += new
    out = []
    for i, b in enumerate(blocks + [None]):
        out += adds.get(i, [])
        if b is not None:
            out.append(b)
    if rest:
        out += [("h", 3, inline("Obrázky k plánu", "b"))] + rest
    return out
