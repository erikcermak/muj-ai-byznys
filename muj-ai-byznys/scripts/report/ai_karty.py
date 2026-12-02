"""The AI cards of the full report (owner's original goal c, finish plan W2b #3): what AI does and what you do, and
the hours of 1 finished thing without AI and with AI. Saved hours stay hours, never money.

model(text, d) -> block | None; markup(b) -> HTML. Readers only: the production line of K01-P23 („Jak to vyrobím s
AI“, „Čas na 1 hotovou věc“, „Co mi AI ušetří“) through penize()'s `vyroba`, and the ways' „Co udělá AI“ / „Co uděláš
ty“ rows through the ways reader (pole.cti). A plan with none of these rows gets no block.
"""
import re

from .html import esc, inl
from .verze import kontrola

TITLE = "Co za tebe udělá AI"
MAX_WAYS = 3  # the main way first, then the recommended ones: 10 cards would bury the hours
ARROW = ('<svg class="ai-ar" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def _vyroba(text, d):
    if d is not None:
        return d.get("vyroba")
    kontrola()
    import vyroba  # noqa: E402
    from cteni import _Plan  # noqa: E402
    return vyroba.vyroba(_Plan(text.splitlines()))


def _usetri_kc(text):
    """True when the plan's „Co mi AI ušetří“ row turns hours into money (the page shows hours only)."""
    m = re.search(r"(?m)^- \*\*Co mi AI ušetří:\*\*(.*)$", text)
    return bool(m and re.search(r"\bKč\b|€|\$", m.group(1)))


def model(text, d, z):
    """(block or None, warnings) of 1 plan; `z` is the ways dict (pole.cti) or None."""
    v = _vyroba(text, d) or {}
    by = {r["n"]: r for r in (z or {}).get("radky") or [] if r.get("ai") and r.get("ty")}
    order = [n for n in [(z or {}).get("hlavni")] + list((z or {}).get("doporucene") or []) if n in by]
    ways = [dict(by[n], hlavni=n == (z or {}).get("hlavni")) for n in dict.fromkeys(order)][:MAX_WAYS]
    kroky = v.get("kroky") or []
    if not kroky and not ways:
        return None, []
    b = {"kind": "ai", "kroky": kroky, "bez": v.get("bez"), "s": v.get("s"), "usetri": v.get("usetri"),
         "zpusoby": [{k: w.get(k) for k in ("n", "nazev", "ai", "ty", "hlavni")} for w in ways]}
    warn = ["ai: řádek „Co mi AI ušetří“ počítá ušetřené hodiny v penězích, stránka ukáže jen hodiny"] if _usetri_kc(text) else []
    return b, warn


def _h(x):
    kontrola()
    from penize import f  # noqa: E402  the 1 number format (fix round 2026-12-02 CR-3)
    return f(x) + " h"


def _bar(cls, x, top):
    pct = min(100.0, round(100.0 * x / top, 1)) if top else 0.0
    return ('<svg class="ai-bar %s" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true">'
            '<rect width="100" height="10" rx="5" fill="#e2e8f0"/><rect width="%s" height="10" rx="5" fill="%s"/></svg>'
            % (cls, pct, "#94a3b8" if cls == "bez" else "#2563eb"))


def _cas(bez, s):
    """The before/after pair: 2 bars on 1 scale, the numbers as text beside them."""
    top = max(bez, s)
    return ('<div class="ai-cas"><p class="ai-k">Čas na 1 hotovou věc</p>'
            '<div class="ai-r"><span class="ai-l">Bez AI</span>%s<span class="ai-n">%s</span></div>'
            '<div class="ai-r ai-on"><span class="ai-l">S AI</span>%s<span class="ai-n">%s</span></div></div>'
            % (_bar("bez", bez, top), _h(bez), _bar("s", s, top), _h(s)))


def _krok(k):
    who = "AI · %s" % k["nastroj"] if k["ai"] else ("Ty" if k["nastroj"].strip().lower() == "ty" else k["nastroj"])
    return ('<li class="ai-krok%s"><span class="ai-tag">%s</span><p class="ai-t">%s</p><p class="ai-hod">'
            '<span>bez AI %s</span>%s<span class="ai-s">s AI %s</span></p></li>'
            % (" ai-on" if k["ai"] else "", inl(who), inl(k["krok"]), _h(k["bez"]), ARROW, _h(k["s"])))


def _way(w):
    tag = '<span class="pc-v">tvoje volba</span>' if w["hlavni"] else ""
    return ('<li class="ai-w"><p class="ai-wn"><span class="zn">%d</span> <span class="zt">%s</span>%s</p>'
            '<div class="ai-2"><div class="ai-c ai-on"><p class="ai-k">Udělá AI</p><p>%s</p></div>'
            '<div class="ai-c"><p class="ai-k">Uděláš ty</p><p>%s</p></div></div></li>'
            % (w["n"], inl(w["nazev"] or ""), tag, inl(w["ai"]), inl(w["ty"])))


def markup(b):
    """The AI cards block: the hours of 1 finished thing, the steps (AI or you), then the ways' AI and you."""
    out = ['<div class="ai-sek" role="region" aria-label="%s"><p class="ai-h">%s</p>' % (esc(TITLE), esc(TITLE))]
    if b.get("bez") is not None and b.get("s") is not None:
        out.append(_cas(b["bez"], b["s"]))
    if b.get("usetri") is not None:
        out.append('<p class="ai-u">Za měsíc ti AI ušetří asi %s.</p>' % _h(b["usetri"]))
    if b["kroky"]:
        out.append('<p class="grp">Krok za krokem</p><ol class="ai-kroky">%s</ol>' % "".join(_krok(k) for k in b["kroky"]))
    if b["zpusoby"]:
        out.append('<p class="grp">Co udělá AI a co ty</p><ul class="ai-ws">%s</ul>' % "".join(_way(w) for w in b["zpusoby"]))
    return "".join(out) + "</div>"
