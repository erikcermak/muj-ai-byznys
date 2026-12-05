"""The 3 ads of 1 offer as they run on Facebook and Instagram, read from its picture manifest only (spec-data §4).

reklamy(obrazky, letter, nabidka, plan, lang, kdo=None) -> ([{typ: fb|ig|story, znacka, ucet, inicial, logo, titulek, text, vic,
cta, pic}], warnings). The account (ucet, inicial, logo {src, ink}|None) is the advertiser, znacka.inzerent (`kdo`): the
person's own firm, never the offer and never an invented @handle; the offer name `nabidka` is only the headline's fallback. A text with a number the plan does not have, or with
any web or e-mail address, is dropped with 1 warning, its picture stays. The check reads the lines as shown, with the dates
already out: a cut date must never join 2 halves of an address (SEC-7). The texts are model-written: the renderer escapes them (never inl).
"""
import re

from .fotky import manifest, pictures
from .kratce_text import SLOVA, bez_dat
from .precti import nums, squash
from .verze import kontrola

kontrola()
import znacka  # noqa: E402  the 1 advertiser door

RAMY = {"reklama-1": ("fb", "Facebook"), "reklama-2": ("ig", "Instagram"), "pribeh": ("story", "Instagram")}
ADRESA = re.compile(r"https?:|www\.|@\w|\S@|(?<![\w.-])(?:[\w-]+\.)+[^\W\d_]{2,24}(?!\w)", re.I)
DELKA = 4000  # SEC-11: a longer ad text is no ad, it is never read


def odstavce(text):
    """The lines of the ad text: a wrapped line joins its sentence, a ✅ line stays its own; the first 2 blocks apart."""
    blocks = [re.sub(r"\s*\n(?!✅)\s*", " ", b.strip()).split("\n") for b in re.split(r"\n\s*\n", text.strip())]
    return [x for b in blocks[:2] for x in b if x], [x for b in blocks[2:] for x in b if x]


def _cizi(text, plan):
    from obrazky_texty import tokens  # noqa: E402
    money = {squash(t) for t in tokens(plan)}
    return sorted(nums(text) - nums(plan)) + [t for t in tokens(text) if squash(t) not in money] + ADRESA.findall(text)


def _bez_dat(line):
    """bez_dat until nothing changes: 1 cut can make another date."""
    while (new := bez_dat(line)) != line:
        line = new
    return line


def _texty(c):
    """(first lines, the rest, headline, button) as the page shows them."""
    text, vic = odstavce(c["primary_text"])
    return ([x for x in map(_bez_dat, text) if x], [x for x in map(_bez_dat, vic) if x], _bez_dat(c["headline"]), _bez_dat(c["cta"]))


def reklamy(obrazky, letter, nabidka, plan, lang, kdo=None):
    kdo = kdo or znacka.inzerent(obrazky, lang)
    by_file = {str(x.get("file")): x for x in manifest(obrazky, letter).get("images") or [] if isinstance(x, dict)}
    out, warn = [], []
    for pic in pictures(obrazky, letter) if obrazky else []:
        x = by_file.get(pic["file"].replace("\\", "/").rsplit("/", 1)[-1]) or {}
        if x.get("slug") not in RAMY:
            continue
        typ, sit = RAMY[x["slug"]]
        c = x.get("platform_copy") if isinstance(x.get("platform_copy"), dict) else {}
        c = {k: str(c.get(k) or "").strip() for k in ("primary_text", "headline", "cta")}
        dlouhy = sum(map(len, c.values())) > DELKA
        if dlouhy:
            warn.append("kratce: text reklamy %s/%s je moc dlouhý, takže stránka ukáže jen obrázek" % (letter.upper(), x["slug"]))
        text, vic, titulek, cta = ([], [], "", "") if dlouhy else _texty(c)
        cizi = _cizi(" \n ".join(text + vic + [titulek, cta]), plan)
        if cizi:
            warn.append("kratce: text reklamy %s/%s má něco, co v plánu není (%s), takže stránka ukáže jen obrázek"
                        % (letter.upper(), x["slug"], ", ".join(cizi[:3])))
            text, vic, titulek, cta = [], [], "", ""
        out.append({"typ": typ, "znacka": sit, "ucet": kdo["name"], "inicial": kdo["initial"], "logo": kdo["logo"],
                    "titulek": titulek or nabidka,
                    "text": text, "vic": vic, "cta": cta or SLOVA[lang]["cta"], "pic": pic})
    return out, warn
