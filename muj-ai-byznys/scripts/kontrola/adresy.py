"""Links in plan text and the one URL key: the saved-page index (stranka.py) and the checker match pages by `klic`.

Ported from kurzy-core/screen/screencheck.mjs (URL_RE, DOMAIN_RE, normUrl); the R12 cases in r12-cases.json keep both in step.
"""
import html, re, unicodedata
from pathlib import Path
from urllib.parse import unquote, unquote_plus

TLDS = "cz|sk|com|io|ai|co|net|org|eu|de|uk|us|so|app|shop|store|dev|me|tv|biz|info|pl|at|fr|es|it|nl|ca|au"
URL_RE = re.compile(r"https?://[^\s)\]>\"“”„]+", re.I)
DOMAIN_RE = re.compile(r"(?<![\w.@/-])(?:[a-z0-9-]+\.)+(?:%s)(?![^\W_]|-)" % TLDS, re.I)


def klic(url):
    """Normalised page key: no scheme, no www., no fragment, no trailing slash or punctuation, lower case."""
    u = url.strip().lower()
    u = re.sub(r"[.,;:!?]+$", "", u)
    u = re.sub(r"#.*$", "", u)
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    return re.sub(r"/+$", "", u)


def odkazy(line):
    """Full URLs on the line, as written."""
    return URL_RE.findall(line)


def vsechny_odkazy(line):
    """Full URLs plus bare domains (a bare domain counts as a link for R12)."""
    full = URL_RE.findall(line)
    return full + DOMAIN_RE.findall(URL_RE.sub(" ", line))


def ma_odkaz(line):
    return bool(re.search(r"https?://", line, re.I) or DOMAIN_RE.search(line))


# The only community link anywhere is skool.com/aitvurci (plan 2026-12-02 §6, SEC-1): 1 rule for the plan check (here),
# the page check (report/bezpecnost.py) and every live link (report/html.safe_url), all on canonical addresses.
_STOP = "\\s)\\]>\"'<“”„"
_ADRESA = re.compile(r"https?:[/\\]{2}[^%s]+" % _STOP, re.I)
_CESTA = r"(?:(?::\d|[/?#])[^%s]*)?" % _STOP
SKOOL = re.compile(r"(?<![\w@.-])([\w-]+(?:\.[\w-]+)+)\.?(%s)" % _CESTA)
_TLD = frozenset(TLDS.split("|"))
NASE_KOMUNITA = re.compile(r"aitvurci\.cz(?:\.(?=[:/]))?(?::\d+)?/komunita(?:[^%s]*[^%s.,;:!?])?" % (_STOP, _STOP), re.I)
NASE_CESTA = re.compile(r"/aitvurci/?", re.I)


def host(url):
    """Host of an address as a browser reads it: percent-decoded, NFKC, no outer dot, IDNA, lower case ("" = none)."""
    h = re.split(r"[/?#]", re.sub(r"^https?:[/\\]{2}", "", url, flags=re.I).replace("\\", "/"), maxsplit=1)[0]
    h = unquote(unquote(h)).rsplit("@", 1)[-1].split(":")[0]
    h = norm(h).replace("。", ".").strip(".").lower()
    try:
        return h.encode("idna").decode("ascii") if h else ""
    except UnicodeError:
        return h


def _kanon(m):
    """1 full address with its canonical host; an address that carries a Skool one inside is written out after it."""
    raw = m.group(0).replace("\\", "/")
    scheme, _, rest = raw.partition("://")
    net, path = re.match(r"([^/?#]*)(.*)", rest, re.S).groups()
    port = re.search(r":\d+$", net)
    inner = unquote(unquote(path))
    return "%s://%s%s%s%s" % (scheme, host(raw), port.group(0) if port else "", path,
                              " " + re.sub(r"[=&]", " ", inner) if "skool" in inner.lower() else "")


def norm(s):
    """Entities decoded, NFKC, no format (Cf) character: a zero-width, soft-hyphen or &#46; split never hides a link."""
    return "".join(c for c in unicodedata.normalize("NFKC", html.unescape(s or "")) if unicodedata.category(c) != "Cf")


def _cizi_skool(m):
    """The address when it is not exactly (www.)skool.com/aitvurci (no port, query or deeper path); a bare „skool.com“
    names the platform and passes."""
    h, path = m.group(1).lower(), re.sub(r"[.,;:!?]+$", "", m.group(2))
    full = m.string[max(m.start() - 2, 0):m.start()] == "//" or (path and "skool.com" in h)
    if "skool" not in h or not (full or h.rsplit(".", 1)[-1] in _TLD):
        return None
    ours = h in ("skool.com", "www.skool.com") and (path in ("", "/") or NASE_CESTA.fullmatch(path))
    return None if ours else re.sub(r"^www\.", "", h) + path


def komunity(text):
    """(other Skool addresses, our own aitvurci.cz/komunita links) in `text`, each once, with canonical hosts."""
    flat = _ADRESA.sub(_kanon, norm(text))
    other = [x for x in map(_cizi_skool, SKOOL.finditer(flat)) if x]
    return list(dict.fromkeys(other)), list(dict.fromkeys(m.group(0) for m in NASE_KOMUNITA.finditer(flat)))


def cizi_komunita(line):
    """[(raw link, Czech fix)] for every community link on the line other than skool.com/aitvurci."""
    other, ours = komunity(line)
    return [(u, "Jediný odkaz na komunitu je https://www.skool.com/aitvurci: tenhle odkaz smaž. Jinou skupinu na Skoolu "
             "smíš jmenovat jen bez odkazu, cenu nebo důkaz dej ze stránky mimo Skool.") for u in other] + \
           [(u, "Odkaz „aitvurci.cz/komunita“ do plánu nepatří: dej místo něj https://www.skool.com/aitvurci.")
            for u in ours]


# SEC-4: an address the model opens must not carry the person's answers out.
MAX_DOTAZ, MAX_USEK = 200, 200
START_RE = re.compile(r"^### (?:Můj start|Môj štart)[^\n]*\n(.*?)(?=^#{1,3} |\Z)", re.M | re.S)


def _slova(s):
    s = unicodedata.normalize("NFKD", unquote_plus(unquote(s)).lower())
    return re.findall(r"[a-z0-9]+", "".join(c for c in s if not unicodedata.combining(c)))


class Vynasi(ValueError):
    """An address refused because it may carry private text (Czech line)."""


def vynasi(urls, slozka):
    """Raises Vynasi when 1 of `urls` has a long query or path part, or holds 4 words in a row or an e-mail from „Můj
    start“ of the plan beside `slozka`. It narrows the leak, it can't close it."""
    plan = Path(slozka).resolve().parent / "muj-ai-byznys-plan.md"
    start = " ".join(START_RE.findall(plan.read_text(encoding="utf-8", errors="replace") if plan.is_file() else ""))
    words = _slova(start)
    runs = {tuple(words[i:i + 4]) for i in range(len(words) - 3)}
    runs |= {tuple(_slova(m)) for m in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", start)}
    for url in urls:
        path, sep, dotaz = re.sub(r"^https?://", "", url).partition("?")
        if not sep:
            path, _, dotaz = path.partition("#")
        if len(dotaz) > MAX_DOTAZ or any(len(x) > MAX_USEK for x in path.split("/")):
            raise Vynasi("CHYBA: adresa má moc dlouhou část, otevři stránku bez ní: %s…" % url[:80])
        mine = _slova(url)
        if any(tuple(mine[i:i + n]) in runs for n in {len(r) for r in runs} for i in range(len(mine) - n + 1)):
            raise Vynasi("CHYBA: adresa nese text z části „Můj start“, otevři stránku bez něj: %s…" % url[:80])
