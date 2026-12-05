"""The block right under the 4 tiles of the full report (finish plan W2b, audit 2026-12-02 #1–#2): the money chart
(graf.py) with 1 honest line, the community bridge in the band look, then the AI cards (ai_karty.py).

bloky(text, d, z) -> ([block], warnings); markup(bloky) -> HTML; stranka places it right after the tiles. The money
block exists only with the calculator's dict `d`; the bridge always; the AI cards only when the plan has their rows.
"""
from . import ai_karty, graf
from .dlazdice import _blok
from .html import esc
from .ramec import band
from .verze import kontrola

MOST = "Plán máš. Jak ho s Claudem vyrobit krok za krokem, tě naučíme v komunitě AI Tvůrci."
CTA = "Přidej se do komunity AI Tvůrci"
TITLE = "Kolik a kdy"
NE_GARANCE = "Je to odhad z tvých čísel, ne garance."


def kapsa(text):
    """The chart's caption on both pages (V8 v3 :627): money in the pocket after costs, naming Claude Pro when the
    plan's „Výdaje měsíčně“ row does (the same test as the Náklady tile)."""
    claude = "Claude" in (_blok(text) or {}).get("Výdaje měsíčně", "")
    return "Peníze v kapse měsíc po měsíci, už po zaplacení výdajů%s." % (" včetně Claude Pro" if claude else "")


def g5():
    """THE honest line of every money example (kontrola/zpusoby.py G5): calculation, never a promise."""
    kontrola()
    from cena_cteni import G5  # noqa: E402
    return G5


def bloky(text, d, z):
    out = [{"kind": "vydelek", "d": d, "veta": g5(), "kapsa": kapsa(text)}] if d else []
    out.append({"kind": "most", "text": MOST, "cta": CTA})
    ai, warn = ai_karty.model(text, d, z)
    return out + ([ai] if ai else []), warn


def _vydelek(b):
    g = graf.graf(b["d"])
    if g is None:
        return '<p class="note vy-g5">%s</p>' % esc(b["veta"])
    return ('<div class="vy" role="region" aria-label="%s"><p class="vy-h">%s</p><p class="vy-v">%s</p>%s'
            '<p class="note vy-g5">%s %s</p></div>' % (TITLE, TITLE, esc(g.veta), g.html, esc(b["kapsa"]), NE_GARANCE))


def _most(b):
    return band(None, esc(b["text"]), b["cta"])


def markup(bloky):
    """The blocks as page markup, 1 per line."""
    kinds = {"vydelek": _vydelek, "most": _most, "ai": ai_karty.markup}
    return "\n".join(kinds[b["kind"]](b) for b in bloky)
