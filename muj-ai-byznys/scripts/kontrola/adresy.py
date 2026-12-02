"""Links in plan text and the one URL key: the saved-page index (stranka.py) and the checker match pages by `klic`.

Ported from kurzy-core/screen/screencheck.mjs (URL_RE, DOMAIN_RE, normUrl); the R12 cases in r12-cases.json keep both in step.
"""
import re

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
