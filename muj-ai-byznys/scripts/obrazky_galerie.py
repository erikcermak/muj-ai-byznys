"""galerie.html and manifest.json for obrazky.py: everything this brief made, already in the folder.

Invariant: the page loads nothing from outside but Google Fonts for the logo name (CSP: inline style,
the one hashed script, local images, the sandboxed local pages); it frames and links only the copies
of web.html and the demo rebuilt by the cleaner (galerie-web.html, galerie-ukazka.html) and inlines
only logo markup rebuilt from its checked tree; every ad or post carries the AI label; manifest.json
lists what the page shows, for any other viewer of the same run, plus the entries with a `role` that
another step wrote (the drawn product), last.
"""
import base64, hashlib, html, json, re, struct
from pathlib import Path
from string import Template

import obrazky_gif as gif
from obrazky_brief import FEED_KINDS
from obrazky_meta import carousel, display_name, feed
from kresleni.platno import FACES_CSS
from report.odkazy import JOIN
from obrazky_nabidka import SCENES, style_of
from obrazky_web import clean_web, inside, logo_markup, palette

PAGE = Path(__file__).with_name("obrazky-galerie.html").read_text(encoding="utf-8")
e = html.escape


def demo_link(b, brief, out=None):
    """The demo file beside the brief, or None; the gallery shows only its cleaned copy."""
    d = b.get("demo_html")
    return inside(Path(brief).expanduser().resolve().parent, d) if d else None


def _clean_copy(src, files, out, name, web=True):
    """Rebuild src through the cleaner into out/name; the name, or None when it no longer passes."""
    page, bad, _, _ = clean_web(src, files, web) if src else (None, ["chybí"], 0, 0)
    if bad or not page:
        return None
    (out / name).write_text(page, encoding="utf-8")
    return name


def _width(f):
    """Native pixel width of a PNG, JPEG or WEBP, so the page never shows it larger than it is; None if unknown."""
    with f.open("rb") as h:
        d = h.read(65536)
    if d[:8] == b"\x89PNG\r\n\x1a\n" and len(d) >= 24:
        return struct.unpack(">I", d[16:20])[0]
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP" and len(d) >= 30:
        t = d[12:16]
        if t == b"VP8 ":
            return struct.unpack("<H", d[26:28])[0] & 0x3FFF
        if t == b"VP8L":
            return 1 + (struct.unpack("<I", d[21:25])[0] & 0x3FFF)
        if t == b"VP8X":
            return 1 + int.from_bytes(d[24:27], "little")
    i = 2 if d[:2] == b"\xff\xd8" else len(d)
    while i + 9 <= len(d) and d[i] == 0xFF:
        m, n = d[i + 1], struct.unpack(">H", d[i + 2:i + 4])[0]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            return struct.unpack(">H", d[i + 7:i + 9])[0]
        i += 2 + n
    return None




def _pic(s, f, t):
    w = _width(f)
    cap = ('<img src="%s" alt="%s"%s>' % (e(f.name), e(s["caption"]), ' style="max-width:min(100%%,%dpx)"' % w if w else ""))
    return ('<figure class="pic"><a href="%s">%s</a><figcaption>%s <a class="dl" href="%s" download>%s</a></figcaption></figure>'
            % (e(f.name), cap, e(s["caption"]), e(f.name), e(t["download"])))


def _logos(b, out, t):
    style = style_of(b)
    st, ok, marks = style["colors"], palette(style, logo=True), []
    for x in b.get("logos") or []:
        f = inside(out, x)
        m = logo_markup(f, ok)[1] if f else None
        if not m:
            continue
        n = len(marks) + 1  # ids get a per-mark prefix: every mark is inlined many times in 1 page
        m = re.sub(r'(\bid="|url\(#)', lambda g: g.group(1) + "m%d-" % n, m).replace("<svg", '<svg class="m"', 1)
        nm = '<span class="nm">%s</span>' % e(display_name(b))
        marks.append((x, m, '<figure class="lg"><div class="on" style="background:%s;color:%s">%s%s</div>'
                      '<div class="on st" style="background:%s;color:%s">%s%s</div><figcaption>%s %d</figcaption></figure>'
                      % (st["canvas"], st["ink"], m, nm, st["ink"], st["canvas"], m, nm, e(t["variant"]), n)))
    return marks


def _web(src, t, photos):
    if not src:
        return ""
    src = e(src)
    return ('<h2>%s</h2><div class="web"><div><h3>%s</h3><div class="dk"><div class="bar0"><i></i><i></i><i></i></div>'
            '<div class="vp"><iframe sandbox="allow-same-origin" src="%s" title="%s"></iframe></div></div>'
            '<a class="open" href="%s">%s</a></div><div><h3>%s</h3><div class="mb"><div class="vp"><iframe sandbox="allow-same-origin" '
            'src="%s" title="%s"></iframe></div></div></div></div>%s'
            % (e(t["web"]), e(t["desktop"]), src, e(t["desktop"]), src, e(t["web_open"]), e(t["mobile"]), src, e(t["mobile"]),
               '<div class="grid">%s</div>' % "".join(photos) if photos else ""))


def _csp(page):
    script = re.search(r"<script>(.*?)</script>", page, re.S).group(1)
    digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
    # 'self' does not match file: pages in every browser, so file: is named too
    return ("default-src 'none'; style-src 'unsafe-inline'; font-src data:; "
            "script-src 'sha256-%s'; img-src data: 'self' file:; frame-src 'self' file:; media-src 'none'; "
            "form-action 'none'; base-uri 'none'" % digest)


def _cizi(out, shown):
    """Old entries another step wrote (they carry a `role`, e.g. obrazky_produkt's product), still on disk, kept last;
    none of a slot this gallery fills itself (fotky.role)."""
    try:
        old = json.loads((out / "manifest.json").read_text(encoding="utf-8")).get("images")
    except (OSError, ValueError, AttributeError):
        return []
    from report.fotky import role
    mine, held = {f for _, f in shown}, {role(s) for s, _ in shown}  # a shown product photo holds the slot: no 2nd one
    return [x for x in old if isinstance(x, dict) and x.get("role") and role(x) not in held and x.get("file") not in mine
            and Path(str(x.get("file") or "")).name == x.get("file") and (out / x["file"]).is_file()] if isinstance(old, list) else []


def _manifest(out, b, shown, gifs, logos, demo, web):
    m = {"version": 1, "language": b["language"], "business_name": b.get("business_name"), "place": b.get("place"),
         "style": b["style"], "plan": b.get("plan") if b.get("plan") and inside(out, b["plan"]) else None,
         "web": web, "demo": demo,
         "logos": logos, "offer": b.get("offer"), "gallery": "galerie.html",
         "images": [dict({k: s.get(k) for k in ("slug", "kind", "caption", "viewer", "ratio", "carousel", "item",
                                                "platform_copy")}, file=f) for s, f in shown] + _cizi(out, shown),
         "gifs": [{"file": f, "slug": s["slug"], "caption": s["caption"], "from": s["from"]} for s, f in gifs]}
    (out / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def write_gallery(out_dir, b, shots, demo):
    """galerie.html + manifest.json from every file of this brief in the folder, not only this run's."""
    t, st = SCENES["gallery"][b["language"]], style_of(b)
    by = {a["slug"]: a for a in b["assets"]}
    marks = _logos(b, out_dir, t)
    lg = (b.get("brand") or {}).get("logo")
    avatar = marks[0][1] if marks else '<img src="%s" alt="">' % e(lg) if lg and inside(out_dir, lg) else None
    groups, shown, gifs, cars, parts = {k: [] for k in ("offer", "product", "ads", "posts", "gifs", "photo")}, [], [], {}, []
    for s in shots + gif.jobs(b, shots):
        f = gif.present(out_dir, s["file"], (".gif",) if "from" in s else gif.IMAGE_EXT)
        if not f:
            continue
        if "from" in s:
            gifs.append((s, f.name))
            groups["gifs"].append(_pic(s, f, t))
            continue
        a = by.get(s["slug"], {})
        s = dict(s, carousel=a.get("carousel"), item=a.get("item"))
        tl = dict(t, ai_label="") if f.suffix == ".svg" else t  # a drawn SVG is not an AI picture
        shown.append((s, f.name))
        if s["carousel"]:
            cars.setdefault(s["carousel"], []).append((s, f.name))
        elif s["kind"] in FEED_KINDS:
            groups["ads" if s["kind"] == "ad" else "posts"].append('<div class="row">%s</div>' % feed(s, f.name, b, tl, avatar))
        elif s["kind"] == "part":
            parts.append((s["item"], _pic(s, f, t)))
        elif s["kind"] == "photo":
            groups["photo"].append(_pic(s, f, t))
        else:
            groups["offer" if s["viewer"] == "kupujici" else "product"].append(_pic(s, f, t))
    groups["offer"] = [p for _, p in sorted(parts, key=lambda x: x[0])] + groups["offer"]
    for g, sl in cars.items():  # the post text sits on the brief's 1st card, which may not be drawn yet
        pc = next(x.get("platform_copy") for x in b["assets"] if x.get("carousel") == g)
        sl[0] = (dict(sl[0][0], platform_copy=pc), sl[0][1])
        tl = t if any(not f.endswith(".svg") for _, f in sl) else dict(t, ai_label="")
        groups["posts"].append('<div class="row">%s</div>' % carousel(sl, b, tl, avatar))
    body = ('<h2>%s</h2><div class="logos">%s</div>' % (e(t["logos"]), "".join(m[2] for m in marks)) if marks else "")
    files = {s["file"] + x for s in shots for x in gif.IMAGE_EXT} | set(b.get("logos") or [])
    web = _clean_copy(inside(out_dir, b["web"]) if b.get("web") else None, files, out_dir, "galerie-web.html")
    demo = _clean_copy(demo, (), out_dir, "galerie-ukazka.html", web=False)
    body += _web(web, t, groups["photo"])
    if not web:
        groups["product"] = groups.pop("photo") + groups["product"]
    if demo:
        body += ('<h2>%s</h2><div class="demo"><iframe sandbox="allow-same-origin" src="%s" title="%s">'
                 '</iframe><a href="%s">%s</a></div>' % (e(t["demo"]), e(demo), e(t["demo"]), e(demo), e(t["demo_open"])))
    for k in ("offer", "product", "ads", "posts", "gifs"):
        if groups[k]:
            body += '<h2>%s</h2><div class="%s">%s</div>' % (e(t[k]), "grid" if k in ("offer", "product", "gifs") else "one",
                                                           "".join(groups[k]))
    if b.get("plan") and inside(out_dir, b["plan"]):
        body += '<p><a class="open" href="%s">%s</a></p>' % (e(b["plan"]), e(t["plan"]))
    body += ('<section class="next"><h2>%s</h2><p>%s</p><a href="%s" target="_blank" rel="noopener">%s</a></section>'
             % (e(t["next"][0]), e(t["next"][1]), JOIN, e(t["next"][2])))
    fonts = '<style>%s:root{--hf:"MabGothic",system-ui,sans-serif}</style>' % FACES_CSS if marks else ""
    ai = any(not f.endswith(".svg") for _, f in shown)
    path = out_dir / "galerie.html"
    c = st["colors"]
    path.write_text(Template(PAGE).substitute(
        lang=b["language"], name=e(display_name(b)), lead=e(t["lead"] + (" " + t["ai_label"] if ai else "")), fonts=fonts,
        accent=c["accent"], surface=c["surface"], ink=c["ink"], body=body, csp=e(_csp(PAGE))), encoding="utf-8")
    _manifest(out_dir, b, shown, gifs, [m[0] for m in marks], demo, web)
    return path
