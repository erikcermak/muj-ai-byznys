"""The end block the person reads (owner 2026-12-05): where the outputs are (the absolute path, or „ke stažení“ on
claude.ai) and 1 sentence per output that really sits in the folder, then the community line and the 1 open-folder
question. Czech or Slovak by the plan's letters. The model pastes it as is; `cast.py vystupy` and `cast.py otevri`
are its only printers.

blok(plan, otazka) -> (text, asks) · otevri_slozku(plan) -> the 1 sentence for the person.
"""
import sys
from pathlib import Path

import cesty
from cesty import OBRAZKY, PRACOVNI, STARSI, VYSTUPY

if (_S := str(Path(__file__).resolve().parent.parent)) not in sys.path:
    sys.path.append(_S)  # scripts/: the shared opener and the short page's language rule
from obrazky_rychle import jazyk  # noqa: E402
from otevri import otevri  # noqa: E402

OBR = next(n for n, (rel, _) in VYSTUPY.items() if rel == OBRAZKY)
PORADI = ("Přehled.html", "Krátce.html", "Můj AI byznys.pdf", "Celý plán.md", OBR, STARSI, PRACOVNI)
FOTKA = {".jpg", ".jpeg", ".png", ".webp"}
JOIN = "https://www.skool.com/aitvurci"
T = {
    "cs": {
        "nadpis": "### 📁 Kde najdeš všechno, co vzniklo",
        "kde": "Všechno je ve složce „%s“. Celá cesta k ní:",
        "v_ni": "V ní najdeš:",
        "web": "Všechno máš ke stažení pod touto zprávou:",
        "Přehled.html": "přehled celého plánu jako stránka s nabídkami, cenami a obrázky. Otevři ho v prohlížeči, stačí na "
                        "něj 2× kliknout.",
        "Krátce.html": "krátká stránka s 10 možnostmi, jak vydělávat s AI, a se 3 nabídkami s cenou a reklamami. Otevři ji "
                       "v prohlížeči, stačí na ni 2× kliknout.",
        "Můj AI byznys.pdf": "celý plán jako PDF. Můžeš ho číst, vytisknout nebo poslat dál.",
        "Celý plán.md": "celý plán krok za krokem jako obyčejný text. Otevřeš ho v Poznámkovém bloku nebo v jiném textovém "
                        "editoru.",
        OBR: "složka s %s. Můžeš je dát na web, do nabídky nebo do reklamy.",
        "reklamy": "reklamami ke každé nabídce (složky %s)",
        "fotky": "reklamami a fotkami ke každé nabídce (složky %s)",
        "m": "obrázkem ke každé možnosti (složka m)",
        "a": " a s ",
        STARSI: "starší verze, které vznikly dřív. Platí vždycky soubory nahoře, ne tyhle.",
        PRACOVNI: "pracovní soubory, ze kterých plán vznikl. Nemusíš je otevírat.",
        "komunita": "Když ještě nejsi v komunitě AI Tvůrci, můžeš se přidat na %s." % JOIN,
        "otazka": "**❓ Mám ti složku „%s“ rovnou otevřít?**",
        "moznosti": ("1. Ano, otevři složku.", "2. Ne, díky."),
        "otevrena": "Hotovo, složka „%s“ je otevřená.",
        "neotevrena": "Složku se otevřít nepodařilo. Zkopíruj si tuhle cestu a vlož ji nahoru do adresního řádku ve "
                      "složkách (na Macu ve Finderu zmáčkni Cmd+Shift+G): `%s`",
        "jen_web": "Na claude.ai žádná složka v počítači není: všechno máš ke stažení pod zprávou s plánem.",
    },
    "sk": {
        "nadpis": "### 📁 Kde nájdeš všetko, čo vzniklo",
        "kde": "Všetko je v priečinku „%s“. Celá cesta k nemu:",
        "v_ni": "V ňom nájdeš:",
        "web": "Všetko máš na stiahnutie pod touto správou:",
        "Přehled.html": "prehľad celého plánu ako stránka s ponukami, cenami a obrázkami. Otvor ho v prehliadači, stačí "
                        "naň 2× kliknúť.",
        "Krátce.html": "krátka stránka s 10 možnosťami, ako zarábať s AI, a s 3 ponukami s cenou a reklamami. Otvor ju "
                       "v prehliadači, stačí na ňu 2× kliknúť.",
        "Můj AI byznys.pdf": "celý plán ako PDF. Môžeš ho čítať, vytlačiť alebo poslať ďalej.",
        "Celý plán.md": "celý plán krok za krokom ako obyčajný text. Otvoríš ho v Poznámkovom bloku alebo v inom textovom "
                        "editore.",
        OBR: "priečinok s %s. Môžeš ich dať na web, do ponuky alebo do reklamy.",
        "reklamy": "reklamami ku každej ponuke (priečinky %s)",
        "fotky": "reklamami a fotkami ku každej ponuke (priečinky %s)",
        "m": "obrázkom ku každej možnosti (priečinok m)",
        "a": " a s ",
        STARSI: "staršie verzie, ktoré vznikli skôr. Platia vždy súbory hore, nie tieto.",
        PRACOVNI: "pracovné súbory, z ktorých plán vznikol. Nemusíš ich otvárať.",
        "komunita": "Keď ešte nie si v komunite AI Tvůrci, môžeš sa pridať na %s." % JOIN,
        "otazka": "**❓ Mám ti priečinok „%s“ rovno otvoriť?**",
        "moznosti": ("1. Áno, otvor priečinok.", "2. Nie, ďakujem."),
        "otevrena": "Hotovo, priečinok „%s“ je otvorený.",
        "neotevrena": "Priečinok sa otvoriť nepodarilo. Skopíruj si túto cestu a vlož ju hore do adresného riadka v "
                      "priečinkoch (na Macu vo Finderi stlač Cmd+Shift+G): `%s`",
        "jen_web": "Na claude.ai žiadny priečinok v počítači nie je: všetko máš na stiahnutie pod správou s plánom.",
    },
}


def _jazyk(plan):
    try:
        return jazyk(Path(plan).read_text(encoding="utf-8"))
    except OSError:
        return "cs"


def _obrazky(folder, t):
    """The pictures sentence from the subfolders that really hold pictures: offers a, b, c and the ways' m."""
    subs = {d.name: {f.suffix.lower() for f in d.rglob("*") if f.is_file()} for d in sorted(folder.iterdir()) if d.is_dir()}
    nab = [n for n in sorted(subs) if n != "m" and subs[n]]
    parts = [t["fotky" if any(subs[n] & FOTKA for n in nab) else "reklamy"] % ", ".join(nab)] if nab else []
    parts += [t["m"]] if subs.get("m") else []
    return t[OBR] % t["a"].join(parts) if parts else None


def polozky(top, lang):
    """[(name, sentence)] for what really sits in `top`, most useful first; an empty pictures folder is left out."""
    t, out = T[lang], []
    for name in PORADI:
        p = top / name
        if name == OBR:
            text = _obrazky(p, t) if p.is_dir() else None
        elif name in (STARSI, PRACOVNI):
            text = t[name] if p.is_dir() and any(p.iterdir()) else None
        else:
            text = t[name] if p.is_file() else None
        if text:
            out.append((name, text))
    return out


def skladej(top, items, lang, web, otazka=True):
    """The block from a path as shown (`str(top)`: backslashes on Windows) and the items; claude.ai has no path and no
    question (`otazka and not web` is whether it asks)."""
    t = T[lang]
    lines = [t["nadpis"], ""]
    lines += [t["web"], ""] if web else [t["kde"] % top.name, "", "`%s`" % top, "", t["v_ni"], ""]
    lines += ["- **%s**: %s" % (n, s) for n, s in items]
    lines += ["", t["komunita"]]
    if otazka and not web:
        lines += ["", "---", "", t["otazka"] % top.name, ""] + list(t["moznosti"])
    return "\n".join(lines)


def blok(plan, otazka=True):
    """(the block, True when it ends with the open-folder question)."""
    top, lang = cesty.slozka_vystupu(plan), _jazyk(plan)
    web = cesty.CLAUDE_AI.is_dir()
    items, fotky = polozky(top, lang) if top.is_dir() else [], _fotky(plan)
    items = [(n, s + "\n  - " + fotky if n == OBR and fotky else s) for n, s in items]
    return skladej(top, items, lang, web, otazka), otazka and not web


def _fotky(plan):
    """The photo door's line for the person (obrazky_sada.fotky, `_fotky` in the state file); "" when it said nothing."""
    from stav_planu import doc
    f = doc(plan).get("_fotky")
    return f.get("radek") or "" if isinstance(f, dict) else ""


def otevri_slozku(plan):
    """Opens the output folder; the sentence says honestly whether it opened (no screen, claude.ai: it did not)."""
    t = T[_jazyk(plan)]
    if cesty.CLAUDE_AI.is_dir():
        return t["jen_web"]
    top = cesty.slozka_vystupu(plan)
    return t["otevrena"] % top.name if top.is_dir() and otevri(top) else t["neotevrena"] % top

