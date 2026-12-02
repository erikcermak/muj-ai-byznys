"""Files Claude writes beside the brief: the landing page web.html, the logo marks, plan.md, the demo.

Invariant: web.html and the demo pass only through obrazky_cisty.clean_html, and the gallery shows only
its rebuilt copy; a logo mark is a short whitelist of SVG shapes in the style's colours, with no text,
and the gallery inlines only the markup rebuilt from its checked tree. Every visible word of web.html
goes through the brief's text checks.
"""
import json, re
import xml.etree.ElementTree as ET
from pathlib import Path

from obrazky_cisty import MAX_BYTES, clean_html
from obrazky_gif import IMAGE_EXT
from obrazky_texty import check, check_copy, flat, names, norm, tokens

ICONS = {k: v for p in sorted(Path(__file__).parent.glob("ikony-lucide-*.json"))
         for k, v in json.loads(p.read_text(encoding="utf-8"))["icons"].items()}
LOGOS, LOGO_MAX, LOGO_SHAPES = 3, 30 * 1024, 14
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*)*")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
COLOUR_FN = re.compile(r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(\s*([^)]*)\)", re.I)
SVG_TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs",
            "linearGradient", "radialGradient", "stop", "clipPath", "mask", "title"}
SHAPES = {"path", "circle", "ellipse", "rect", "line", "polyline", "polygon"}
SVG_ATTRS = set("""xmlns viewBox width height id d cx cy r rx ry x y x1 y1 x2 y2 fx fy points fill stroke
stroke-width stroke-linecap stroke-linejoin stroke-miterlimit stroke-dasharray stroke-dashoffset fill-rule
clip-rule opacity fill-opacity stroke-opacity transform offset stop-color stop-opacity gradientUnits
gradientTransform clip-path mask role aria-label""".split())
ANCHORS = ("nabidka", "jak", "otazky")


def icon(name, size=24):
    """1 Lucide icon as inline SVG in currentColor; KeyError for a name that is not bundled."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
            'aria-hidden="true">%s</svg>' % (size, size, ICONS[name]))


def relative(p, ext):
    return isinstance(p, str) and p.endswith(ext) and bool(NAME.fullmatch(p)) and ".." not in p


def inside(base, p):
    """The file p beside the brief, or None: no symlink and nothing outside the brief's folder."""
    f = Path(base) / p
    try:
        return f if f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(Path(base).resolve()) else None
    except OSError:
        return None


def palette(style, logo=False):
    """Allowed colour values: the style's 6 roles; the web also white and black, a logo never (it swaps them)."""
    bw = {"#fff", "#ffffff", "#000", "#000000"}
    own = {c.lower() for c in style["colors"].values()}
    return own - bw if logo else own | bw


def _hex_ok(h, ok):
    h = h.lower()
    return h in ok or (len(h) == 9 and h[:7] in ok)


def _bw(args):
    n = re.findall(r"\d+(?:\.\d+)?%?", args)[:3]
    return n in (["0", "0", "0"], ["255", "255", "255"])


def clean_web(path, files, web=True):
    """(rebuilt page, problems, words, (css, ids)) of web.html, or with web=False of the demo."""
    if path.stat().st_size > MAX_BYTES:
        return None, ["je větší než 512 KB"], [], None
    page, bad, words, css, viewport, ids = clean_html(path.read_text(encoding="utf-8", errors="replace"), files)
    if web and not viewport:
        bad.append("potřebuje <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">")
    return page, bad, words, (css, ids)


def check_web(b, base, files, ctx, err):
    """web.html: rebuilt by the cleaner, only style colours, every word checked, sells the offer, full page."""
    w = b.get("web")
    if w is None:
        return
    f = inside(base, w) if relative(w, ".html") else None
    if not f:
        return err.append("„web“ je cesta k souboru .html vedle briefu (písmena bez diakritiky, číslice, . - _)")
    page, bad, words, extra = clean_web(f, files)
    err += ["„web“ " + x for x in bad]
    if not page:
        return
    css, ids = extra
    ok = palette(ctx["style"])
    vals = " ".join(re.sub(r"[^{}]*\{", "{", c) if "{" in c else c for c in css)
    wrong = sorted({h for h in HEX.findall(vals) if not _hex_ok(h, ok)} |
                   {m.group(0)[:24] for m in COLOUR_FN.finditer(vals) if not _bw(m.group(1))})
    if wrong:
        err.append("„web“: barvy mimo styl: %s (jen hex barvy stylu, bílá a černá)" % ", ".join(wrong[:6]))
    for s in words:
        where = "web: „%s“" % s[:40]
        check(where, s.replace('"', "“"), ctx["lang"], "cs", err)
        err += ["%s: „%s“ není doslova z nabídky" % (where, t) for t in tokens(s) if t not in ctx["allowed"]]
        err += ["%s: „%s“ vypadá jako jméno člověka nebo firmy" % (where, n) for n in names(s, ctx["own"])]
    blob = norm(" ".join(words))
    for need in list(ctx["hook"]) + [ctx["ai_label"]]:
        if " ".join(need.split()) not in blob:
            err.append("„web“ nese doslova: „%s“" % need[:60])
    if "<footer" not in page or not set(ANCHORS) <= ids:
        err.append("„web“ má <footer> a sekce s id %s (web-a-logo.md)" % ", ".join(ANCHORS))


def logo_markup(f, ok):
    """(problem or None, markup rebuilt from the checked tree): comments and <?…?> never survive."""
    if f.stat().st_size > LOGO_MAX:
        return "je větší než 30 KB", None
    raw = f.read_text(encoding="utf-8", errors="replace")
    if re.search(r"<!|<\?(?!xml\s)|<\?xml[\s\S]*<\?", raw, re.I):
        return "obsahuje <!…>, komentář nebo <?…?> (jen tvary)", None
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        return "není platné SVG (%s)" % e, None
    if root.tag != "{%s}svg" % SVG_NS or not root.get("viewBox"):
        return "nemá kořen <svg xmlns=\"%s\"> s viewBox" % SVG_NS, None
    n = 0
    for el in root.iter():
        tag = el.tag.split("}", 1)[-1]
        if not el.tag.startswith("{%s}" % SVG_NS) or tag not in SVG_TAGS:
            return "obsahuje <%s> (jen tvary, bez textu, obrázků a stylů)" % tag, None
        n += tag in SHAPES
        for k, v in el.attrib.items():
            if "}" in k or k not in SVG_ATTRS:
                return "má atribut „%s“" % k, None
            if "url(" in v and not re.fullmatch(r"url\(#[\w-]+\)", v.strip()):
                return "má „%s“ mimo url(#id)" % v[:30], None
            if k in ("fill", "stroke", "stop-color") and v not in ("none", "currentColor") and not (
                    HEX.fullmatch(v) and _hex_ok(v, ok)) and not v.startswith("url(#"):
                return "má barvu %s mimo styl (barvy stylu, currentColor, none; díry přes fill-rule)" % v, None
    if not 1 <= n <= LOGO_SHAPES:
        return "má %d tvarů, značka má 1 až %d" % (n, LOGO_SHAPES), None
    return None, ET.tostring(root, encoding="unicode")


def check_logos(b, base, style, err):
    lg = b.get("logos")
    if lg is None:
        return
    if not (isinstance(lg, list) and len(lg) == LOGOS and all(relative(x, ".svg") for x in lg)):
        return err.append("„logos“ jsou %d cesty k .svg vedle briefu, 3 různé nápady" % LOGOS)
    seen = set()
    for x in lg:
        f = inside(base, x)
        if not f:
            err.append("„logos“: soubor %s neexistuje" % x)
            continue
        why, mark = logo_markup(f, palette(style, logo=True))
        if why:
            err.append("„logos“ %s %s" % (x, why))
        elif mark in seen:
            err.append("„logos“: %s je stejné jako jiné logo, každá varianta je jiná značka" % x)
        seen.add(mark)


def carousels(assets, slug, err):
    """{group: slides in order}, slugs of the slides after the 1st; a carousel is 2 to 5 post slides of 1 ratio."""
    groups = {}
    for a in assets:
        if isinstance(a, dict) and a.get("carousel") is not None:
            if not isinstance(a["carousel"], str):
                err.append("„carousel“ je název kolotoče a-z, 0-9 a -")
                continue
            groups.setdefault(a["carousel"], []).append(a)
    for g, sl in groups.items():
        if not (isinstance(g, str) and re.fullmatch(slug, g) and 2 <= len(sl) <= 5
                and all(x.get("kind") == "post" for x in sl) and len({x.get("ratio") for x in sl}) == 1):
            err.append("kolotoč %s: 2 až 5 karet s kind post a stejným „ratio“" % g)
    return groups, {x.get("slug") for sl in groups.values() for x in sl[1:]}


FEED_LOOKS = {"ad": ("reklama-feed", "reklama-pribeh"), "post": ("karusel-slide",), "package": ("balicek-karta", "balicek-foto")}


def asset_rules(assets, err, offer=None):
    """Rules across assets: every part a different item; an ad, post or package in its own creative look,
    with its text in the ad format and its own hook; a story ad has only a headline and a badge."""
    its = [a.get("item") for a in assets if isinstance(a, dict) and a.get("kind") == "part"]
    if len(its) != len(set(map(str, its))):
        err.append("každá část nabídky (part) má jiné „item“")
    hooks = {}
    for a in (x for x in assets if isinstance(x, dict)):
        need, pc, slug = FEED_LOOKS.get(a.get("kind")), a.get("platform_copy"), a.get("slug")
        if need and a.get("look") not in need:
            err.append("%s: %s má „look“ %s" % (slug, a["kind"], " nebo ".join(need)))
        pc = pc if isinstance(pc, dict) else {}
        if need and isinstance(pc.get("primary_text"), str):
            h = check_copy("%s platform_copy.primary_text" % slug, pc["primary_text"], a["kind"], offer, err)
            if h in hooks:
                err.append("%s: háček (1. blok textu) je stejný jako u %s, každá reklama a příspěvek má jiný" % (slug, hooks[h]))
            hooks.setdefault(h, slug)
        if a.get("look") != "reklama-pribeh":
            continue
        ars = [r for r in a.get("areas") or [] if isinstance(r, dict)]
        if any(not re.search("headline|badge", str(r.get("role")), re.I) for r in ars):
            err.append("%s: reklama do příběhů má v „areas“ jen nadpis a štítek, tlačítko přidá aplikace" % slug)
        cta = flat(pc.get("cta") or "").lower()
        texts = [t for r in ars for t in (r.get("text") if isinstance(r.get("text"), list) else [r.get("text")])]
        if cta and any(flat(t).lower() == cta for t in texts):
            err.append("%s: text tlačítka „%s“ v „areas“ není, tlačítko přidá aplikace" % (slug, pc["cta"]))


def check_files(b, base, stems, ctx, err):
    """Every file beside the brief; stems = image names the run will write (any IMAGE_EXT)."""
    files = {s + e for s in stems for e in IMAGE_EXT} | set(b.get("logos") or [])
    for f, ext in (("demo_html", ".html"), ("plan", ".md")):
        d = b.get(f)
        if d is None:
            continue
        if not relative(d, ext):
            err.append("„%s“ je relativní cesta k souboru %s vedle briefu" % (f, ext))
        elif not inside(base, d):
            err.append("„%s“: soubor %s neexistuje" % (f, d))
        elif f == "demo_html":
            err += ["„demo_html“ obsahuje chybu: " + x for x in clean_web(base / d, (), web=False)[1]]
    check_logos(b, base, ctx["style"], err)
    check_web(b, base, files, ctx, err)
