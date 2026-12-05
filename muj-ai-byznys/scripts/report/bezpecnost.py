"""The page contract (kontrakt.json, SEC-1..10): head, CSP, hashes, tag/attribute allowlist, links, pictures, private
data, and link provenance against code-owned sources (P4 SEC-2)."""
import json, re
from collections import Counter
from pathlib import Path

from .dlazdice import spocitane
from .precti import DATA_SVG, KONTRAKT, b64sha, has, mimo, norm, pevne, shown_text, spaced, svg_kod
from .html import BIDI, NAME, REL, SCORE, is_image, safe_url
from .markdown import Para, Part, sentences
from .odkazy import JOIN_HOSTED, JOIN_REL, door
from .verze import kontrola

kontrola()
from adresy import komunity  # noqa: E402  1 community-link rule with the plan check

SCRIPTS = Path(__file__).parent.parent
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_S = r"[ .-]"
PHONE = re.compile(r"(?<![\w+])(?<!\d[ .-])(?:\+\d{3}%s?(?:\d{3}%s?\d{3}%s?\d{3}|\d{3}%s\d{2}%s\d{2}%s\d{2})"
                   r"|\d{3}%s\d{3}%s\d{3}|\d{3}%s\d{2}%s\d{2}%s\d{2})(?!\d)" % ((_S,) * 11))
RATED = re.compile(r"[★☆]|" + SCORE)
DATA_IMG = re.compile(r"data:image/(?:png|jpeg|webp|svg\+xml);base64,[A-Za-z0-9+/=]+")
TOKEN = re.compile(r"[a-z0-9-]+")


def head(doc, pg, title=None, style=None):
    """`title`/`style`: another page's own title and style pin (kontrakt.json kratce). The script pin and the allowed
    languages come from the contract part of the page (`pg.spec`); meta and the CSP are shared."""
    err = []
    k, h = KONTRAKT, KONTRAKT["head"]
    style, script = style or k["style_sha256"], pg.spec["script_sha256"]
    langs = pg.spec.get("langs") or [h["lang"]]
    lang = next((x for x in langs if '<html lang="%s">' % x in doc), langs[0])
    csp = k["csp"].format(script=script, style=style)
    want = ['<html lang="%s">' % lang, '<meta charset="utf-8">', '<meta http-equiv="Content-Security-Policy" content="%s">' % csp,
            "<title>%s</title>" % (title or h["title"])] + ['<meta name="%s" content="%s">' % kv for kv in h["meta"].items()]
    err += ["head: missing %s" % w for w in want if doc.count(w) != 1]
    n = Counter(t for t, _, _, _ in pg.tags)
    if n["meta"] != 2 + len(h["meta"]):
        err.append("head: unexpected extra <meta>")
    if not doc.startswith("<!doctype html>\n"):
        err.append("head: no <!doctype html> first")
    styles, scripts = pg.bodies["style"], pg.bodies["script"]
    if len(styles) != 1:
        err.append("SEC-6: expected exactly 1 <style>")
    elif b64sha(styles[0]) != style:
        err.append("SEC-6: the style is not the pinned static style (sha256 differs)")
    if len(scripts) != 1:
        err.append("contract: expected exactly 1 inline <script>")
    elif b64sha(scripts[0]) != script:
        err.append("contract: the script is not the pinned peer script (sha256 differs)")
    elif re.search(r"history\.(?:push|replace)State", scripts[0]):
        err.append("SEC-8: the script writes browser history")
    return err


def tags(pg, doc, out):
    """The allowlist: kontrakt.json tags, plus the page's own `tags` (the short page adds some, kratce.tags)."""
    more = {} if pg.spec is KONTRAKT else pg.spec["tags"]
    allow = {t: KONTRAKT["tags"].get(t, []) + more.get(t, []) for t in {*KONTRAKT["tags"], *more}}
    err, values = [], {k: re.compile(v) for k, v in KONTRAKT["tag_values"].items()}
    for tag, attrs, parents, pcls in pg.tags:
        if tag not in allow:
            err.append("SEC-1: tag <%s> is not allowed" % tag)
            continue
        a, names = dict(attrs), [n for n, _ in attrs]
        err += ["SEC-1: duplicate attribute %s on <%s>" % (x, tag) for x in sorted({x for x in names if names.count(x) > 1})]
        for name, val in attrs:
            if name not in allow[tag]:
                err.append("SEC-1: attribute %s on <%s> is not allowed" % (name, tag))
            elif re.search(r"javascript:|vbscript:|expression\(", val or "", re.I):
                err.append("SEC-1: script in attribute %s on <%s>" % (name, tag))
            elif name in values and not values[name].fullmatch(val or ""):
                err.append("SEC-1: odd %s „%s“ on <%s>" % (name, (val or "")[:40], tag))
        for name in ("class", "id"):
            if a.get(name) and not all(TOKEN.fullmatch(x) for x in a[name].split()):
                err.append("SEC-1: odd %s %r on <%s>" % (name, a[name][:40], tag))
        if tag in ("text", "path") and "svg" not in parents:
            err.append("SEC-1: <%s> outside an <svg>" % tag)
        if tag == "a":
            err += link(a, pg.ids, pcls, pg.spec is not KONTRAKT)
        elif tag == "input" and a.get("type") != "range":
            err.append("SEC-10: <input> other than type=\"range\"")
        elif tag == "img":
            err += picture(a, out)
    if 'href="#"' in doc:
        err.append("contract: href=\"#\"")
    decoded = ["".join(pg.flat)] + [v for _, attrs, _, _ in pg.tags for _, v in attrs if v]
    if BIDI.search(doc) or any(BIDI.search(x) for x in decoded):
        err.append("SEC-10: bidi control characters on the page")
    if "{{ic:" in doc:
        err.append("SEC-5: an unrendered {{ic:}} icon marker")
    rated = RATED.findall(norm("".join(pg.flat)))
    if rated:
        err.append("contract: a star rating or score „%s“ on the page (owner drop list)" % rated[0])
    return err


def link(a, ids, pcls, kratka=False):
    """1 link; `kratka`: the short page links only its own sections, the community and the call."""
    href = a.get("href") or ""
    if href.startswith("#"):
        return [] if href[1:] in ids else ["SEC-2: link %s points at no section" % href]
    err = [] if a.get("target") == "_blank" else ["SEC-2: link %s without target=\"_blank\"" % href[:60]]
    name = {"join": "community", "call": "call"}.get(door(href))
    if name:
        if a.get("rel") != JOIN_REL:
            err.append("SEC-2: the %s link without rel=\"%s\"" % (name, JOIN_REL))
        return err if "pill" in (a.get("class") or "").split() else err + ["SEC-2: the %s link outside a button" % name]
    if kratka:
        return ["SEC-1: link %s on the short page; only the community and the call may be links" % href[:80]]
    if not safe_url(href):
        return ["SEC-2: unsafe link %s" % href[:80]]
    if a.get("rel") != REL:
        err.append("SEC-2: link %s without rel=\"%s\"" % (href[:60], REL))
    if not pcls or "src" not in pcls[-1]:
        err.append("SEC-2: link %s outside span.src" % href[:60])
    return err


def komunita(doc):
    """Plan 2026-12-02 §Links: the only community link is skool.com/aitvurci; any other Skool address, or our own
    /komunita other than the web host's join rewrite (odkazy.JOIN_HOSTED, as door() takes it), in text or attributes."""
    other, ours = komunity(doc)
    bad = [u for u in ours if not JOIN_HOSTED.fullmatch("https://" + u)]
    return (["SEC-2: jiná Skool komunita „%s“ na stránce; jediný odkaz na komunitu je skool.com/aitvurci" % u for u in other]
            + ["SEC-2: odkaz „%s“ na stránce; jediný odkaz na komunitu je skool.com/aitvurci" % u for u in bad])


def picture(a, out):
    src = a.get("src") or ""
    err = [] if a.get("alt") is not None else ["SEC-3: picture without alt"]
    if src.startswith("data:"):
        svg = DATA_SVG.fullmatch(src)
        if not DATA_IMG.fullmatch(src) or svg and svg_kod(svg.group(1)) is None:
            err.append("SEC-4: odd data: picture %s" % src[:40])
        return err
    name = src[4:] if src.startswith("img/") else None
    if not name or not NAME.fullmatch(name):
        return err + ["SEC-3: picture source %s is not img/<letter>-<file>" % src[:60]]
    f = Path(out) / "img" / name
    if not f.is_file() or not is_image(f):
        err.append("SEC-3: picture %s is missing or not an image" % src)
    return err


def _paras(part):
    for b in part.blocks:
        if isinstance(b, Para):
            yield b
        elif isinstance(b, Part):
            yield from _paras(b)


def private(pg, plan):
    """SEC-9: no e-mail or phone in any text or attribute value (chrome too, after norm), and no line of the raw Můj
    start chunk unless another part or the calculator's composed text (dlazdice.spocitane, CR-1) repeats it; a labelled
    row counts at any length, other lines from 12 characters. The short page's own fixed sentences are no private data."""
    err = []
    for hay in [norm("".join(pg.flat))] + [norm(v) for v in pg.values()]:
        err += ["SEC-9: an e-mail address on the page (%s)" % m for m in EMAIL.findall(hay)]
        err += ["SEC-9: a phone number on the page (%s)" % m.group(0) for m in PHONE.finditer(hay)]
    start = plan.chunks.get("muj-start")
    if start is None:
        return err
    rest = spaced(shown_text("\n".join(ln for n, ln in enumerate(plan.lines, 1) if not (start.line <= n <= start.end + 1))))
    rest += " " + spaced(re.sub(r"<[^>]+>", " ", spocitane("\n".join(plan.lines))))
    page, vlastni = spaced("".join(pg.flat)), set() if pg.spec is KONTRAKT else pevne()
    lines = [(r.label, r.text) for r in start.rows() if r.text]
    lines += [(None, x) for b in _paras(start) for x in sentences(b.text)]
    for label, text in lines:
        v = spaced(shown_text(text))
        if v and (label is not None or len(v) >= 12) and mimo(page, v, vlastni) and not has(rest, v):
            err.append("SEC-9: the raw Můj start %s is on the page" % ("row „%s“" % label if label else "line „%s…“" % v[:40]))
    return err


def known_links(zdroje=None, hledani=None):
    """Keys of every link with code-owned provenance: saved pages (index.json), the runner's search list, the skill's
    references. evidence.jsonl is model-written, so its rows back no link (P4 SEC-2)."""
    kontrola()
    from adresy import klic  # noqa: E402
    keys = set()
    idx = Path(zdroje) / "index.json" if zdroje else None
    if idx and idx.is_file():
        keys |= {klic(x) for x in json.loads(idx.read_text(encoding="utf-8"))}
    if hledani and Path(hledani).is_file():
        keys |= {klic(u) for u in re.findall(r" · (https?://\S+)\s*$", Path(hledani).read_text(encoding="utf-8"), re.M)}
    for ref in (SCRIPTS.parent / "references").glob("*.md"):
        keys |= {klic(u) for u in re.findall(r"https?://[^\s)\]>\"“”„]+", ref.read_text(encoding="utf-8"))}
    return keys


def backed(keys):
    """href -> True when a code-owned source backs it (known_links); the one test render and check both use."""
    kontrola()
    from adresy import klic  # noqa: E402
    return lambda href: klic(href) in keys


def provenance(pg, keys, hosted):
    """keys None = no source given: an error on a hosted (runner) page, a warning for the Claude-only skill. A hosted
    render shows an unbacked link as plain text (html.unlink), so a live unbacked <a> here was never rendered by us."""
    if keys is None:
        msg = "SEC-2: links were not checked against sources (no --zdroje/--hledani/--dukazy given)"
        return ([msg], []) if hosted else ([], [msg])
    err, ok = [], backed(keys)
    for tag, attrs, _, _ in pg.tags:
        href = dict(attrs).get("href") if tag == "a" else None
        if href and not href.startswith("#") and not door(href) and not ok(href):
            err.append("SEC-2: the link %s has no saved page or search hit" % href[:80])
    return err, []
