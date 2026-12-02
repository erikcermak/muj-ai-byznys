"""`cast.py krok` (plan 2026-12-01 §3): the step flow; its sentences are krok_vety.py's; storage, regions and state
are cast.py's. API: krok(...) -> Krok (fields for the runner, text() for the CLI); cli_* = cast.py's CLI dispatch."""
import re
from pathlib import Path

import cast
from cast import CEKA, KONEC, KROK_MD, MAX_KOL, PREHLED
# spatny_prikaz and nic_neulozeno are re-exported: cast.py's CLI dispatch calls them as krok.*
from krok_vety import (CISLA_ID, DAL, DALSI, KONEC_T, MAX_KONTROL, MD, POD, ULOZ, Krok, Vada, _tail,  # noqa: F401
                       nic_neulozeno, spatny_prikaz)
from nacti import Prikaz

MESIC_ROW = re.compile(r"^\s+[-*] \*\*(?:Měsíc \d+|Kdy cíl vyjde)\b")
HODINY_ROW = re.compile(r"^(\s+[-*] \*\*Hodiny týdně:\*\* ).*$")


def krok(plan_path, cast_id, text, *, dukazy=(), zdroje=None, stranka=None):
    """Save, check, return the next action. Prikaz before any write; a crash up to the plan write: ulozeno=False,
    nothing written; after it: accepted (spadla)."""
    path = Path(plan_path)
    if not text.strip():
        raise Prikaz("prázdný text kroku %s" % cast_id)
    if not path.parent.is_dir():
        raise Prikaz("složka plánu neexistuje: %s" % path.parent)
    try:
        body, own = cast.telo(cast_id, text)
        d, druh = cast.pred_ulozenim(path, cast_id, stranka)
        had = cast.uloz_plan(path, cast_id, body)
    except Prikaz:
        raise
    except Exception as e:  # noqa: BLE001
        return Krok("oprav", cast_id, ulozeno=False, spadla=True, chyba=e)
    d = cast.po_ulozeni(d, cast_id, had, stale=druh != "oprava")
    try:
        return _zkontroluj(path, cast_id, text, body, own, d, druh, dukazy, zdroje, stranka)
    except Exception:  # noqa: BLE001  saved = accepted
        try:
            return _prijmi(path, cast_id, d, [], [], d[cast_id].get("zkontrolovano", 0), 0, druh, stranka,
                           spadla=True)
        except Exception:  # noqa: BLE001
            return Krok("posli", cast_id, spadla=True)


def _zkontroluj(path, cast_id, text, body, own, d, druh, dukazy, zdroje, stranka):
    import plan_kontrola
    cast.zapis_stav(path, d)
    n, c, lead = d[cast_id].get("zkontrolovano", 0), d[cast_id].get("cizi", 0), len(text) - len(text.lstrip("\n"))
    plan = path.read_text(encoding="utf-8")
    poradi = [k for k, v in d.items() if isinstance(v, dict) and not k.startswith("_")]
    found = cast.zkontroluj_cast(plan, cast_id, poradi=poradi, dukazy=dukazy, zdroje=zdroje, pokus=n + 1)
    nalezy = [Vada(f.kod, f.uroven, k, m, q, f.oprava, o) for f, k, m, q, o in
              cast.mista(found, plan.splitlines(), cast_id, text.splitlines(), len(body), (lead, own))]
    vlastni = [f for f in nalezy if f.uroven == "chyba" and not f.cizi]
    cizi = [f for f in nalezy if f.uroven == "chyba" and f.cizi]
    n, c = (n, c + 1) if cizi and not vlastni else (n + 1, c)  # another part: own rounds
    kody = sorted({f.kod for f in vlastni + cizi})
    kw = {"prvni": n + c == 1, "pohled": plan_kontrola.prvni_pohled(
        cast_id, [(lead + own + j + 1, s) for j, s in enumerate(body)]) if n + c == 1 else []}
    if cast_id == CISLA_ID and vlastni and n == MAX_KONTROL and _dopocitej(path, body):
        plan = path.read_text(encoding="utf-8")
        left = cast.zkontroluj_cast(plan, cast_id, poradi=poradi, dukazy=dukazy, zdroje=zdroje, pokus=n + 1)
        kody = sorted({f.kod for f in left if f.uroven == "chyba"})
        return _prijmi(path, cast_id, d, [], kody, n, c, druh, stranka, dopocitano=True)
    if (vlastni and n <= MAX_KONTROL) or (cizi and not vlastni and c <= MAX_KONTROL):
        d[cast_id].update(zkontrolovano=n, hotova=False, zbyva=kody, **({"cizi": c} if c else {}))
        cast.zapis_stav(path, d)
        return Krok("oprav", cast_id, nalezy, n, cizi=not vlastni, **kw)
    return _prijmi(path, cast_id, d, nalezy, kody, n, c, druh, stranka, **kw)


def _dopocitej(path, body):
    """Writes the calculator's month rows and „Hodiny týdně“ over the written ones; False: block can't be counted."""
    import penize
    from cteni import _Plan
    d = penize.penize(_Plan(path.read_text(encoding="utf-8").splitlines()))
    if d is None:
        return False
    old = [k for k, line in enumerate(body) if MESIC_ROW.match(line)]
    keep = [HODINY_ROW.sub(lambda m: m.group(1) + penize.hodiny(d), line)
            for k, line in enumerate(body) if k not in old]
    head = next((k for k, line in enumerate(keep) if line.startswith("- **Klienti do cíle:**")), None)
    at = old[0] if old else len(keep) if head is None else head + 1
    while not old and head is not None and at < len(keep) and keep[at].startswith((" ", "\t")):
        at += 1
    cast.uloz_plan(path, CISLA_ID, keep[:at] + penize.radky(d) + keep[at:])
    return True


def _prijmi(path, cast_id, d, nalezy, kody, n, c, druh, stranka, **kw):
    d[cast_id] = dict(d[cast_id], zkontrolovano=n, hotova=True, zbyva=kody, **({"cizi": c} if c else {}))
    kolo = 0
    if druh == "oprava":  # a page fix: no chat, one more round
        kolo = d[KONEC]["kolo"] = d[KONEC].get("kolo", 0) + 1
        d[KONEC].update({"vynechana": True} if kolo > MAX_KOL else {})
    elif cast_id == PREHLED:  # never sent to chat; the end flow starts
        d[cast_id]["odeslano"] = True
        d[KONEC] = {"od": path.stat().st_mtime_ns, "kolo": 0}
    cast.zapis_stav(path, d)
    posli, nxt, akce = cast.dal(path, dict(d, **{cast_id: dict(d[cast_id], odeslano=True)}), stranka)
    if druh != "oprava":
        d.pop(CEKA, None)
        d.update({CEKA: ([] if cast_id == PREHLED else [cast_id]) + posli} if cast_id != PREHLED or posli else {})
    cast.zapis_stav(path, d)
    stav = "konec" if kolo > MAX_KOL else "report" if kolo or akce == "report" else "zmena" if druh == "zmena" \
        else "posli"
    return Krok(stav, cast_id, nalezy, n, posli=[] if kolo else posli, dalsi=(nxt, akce), kolo=kolo, **kw)


def cli_krok(a):
    import plan_kontrola
    plan = Path(a.plan).resolve()
    if plan.name != cast.PLAN_MD:
        raise Prikaz("plán se musí jmenovat %s, ne %s" % (cast.PLAN_MD, plan.name))
    md = plan.parent / KROK_MD
    text = md.read_text(encoding="utf-8") if md.is_file() else ""
    if not text.strip():
        raise Prikaz("chybí krok: napiš ho celý do %s ve složce plánu" % MD)
    dukazy, zdroje = cast.zdroje(plan)
    k = krok(plan, a.cast, text, stranka=a.stranka, **plan_kontrola.vstupy(a.dukazy or dukazy, a.zdroje or zdroje))
    try:
        out = k.text()
    except Exception:  # noqa: BLE001  saved is saved
        k.spadla = k.ulozeno
        out = "Kontrola spadla, krok %s je uložený bez kontroly, teď %s\n%s" % (k.cast_id, DALSI, DAL) if k.ulozeno \
            else nic_neulozeno(k.chyba)
    if k.ulozeno and k.kod != 1:
        md.unlink(missing_ok=True)
    print(out)
    return k.kod


def cli_dalsi(a):
    if a.odeslano:
        cast.dalsi(a.plan, a.odeslano, a.stranka)
    posli, nxt, akce = cast.dal(a.plan, cast.doc(a.plan), a.stranka)
    if posli:
        nxt, (tail, extra) = posli[0], _tail(posli[1:], nxt, akce)
        line = "Pošli krok %s do chatu z uložené části v plánu, %s), %s%s" % (nxt, ULOZ, POD, tail)
    elif akce in ("report", "hotovo"):
        line, extra = ("Plán je novější než stránka s přehledem, nebo stránka chybí: teď " + KONEC_T if akce == "report"
                       else "Plán je odeslaný celý a stránka je aktuální."), []
    else:
        tail, extra = _tail([], nxt, akce)
        line = tail[0].upper() + tail[1:]
        line += " Starý %s před zápisem přečti." % MD if (Path(a.plan).resolve().parent / KROK_MD).is_file() else ""
    print("\n".join([nxt or "hotovo", line] + extra + [DAL]))
    return 0
