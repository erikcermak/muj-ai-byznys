"""`cast.py krok` (plan 2026-12-01 §3): the step flow; its sentences are krok_vety.py's; storage, regions and state
are cast.py's. API: krok(...) -> Krok (fields for the runner, text() for the CLI); cli_* = cast.py's CLI dispatch."""
import re
from pathlib import Path

import cast
from cast import CEKA, KONEC, KROK_MD, MAX_KOL, PREHLED
# spatny_prikaz and nic_neulozeno are re-exported: cast.py's CLI dispatch calls them as krok.*
from krok_vety import (CISLA_ID, DAL, DALSI, KONEC_R, KONEC_T, MAX_KONTROL, MD, PO_KONCI, POD, ULOZ, Krok, Vada,  # noqa: F401
                       _tail, max_kontrol, nic_neulozeno, rychly, spatny_prikaz)
from nacti import Prikaz
import rychly_krok
import stop

MESIC_ROW = re.compile(r"^\s+[-*] \*\*(?:Měsíc \d+|Kdy cíl vyjde)\b")
HODINY_ROW = re.compile(r"^(\s+[-*] \*\*Hodiny týdně:\*\* ).*$")
CENA = "Cenu jsem upravil na %s, protože nastavení a měsíční cena nesmí být skoro stejné. V dalších krocích piš jen tuhle cenu."


def krok(plan_path, cast_id, text, *, dukazy=(), zdroje=None, stranka=None):
    """Save, check, return the next action. Prikaz, then nejdriv (an earlier part failed) before any write; a crash
    up to the plan write: ulozeno=False, nothing written; after it: accepted (spadla)."""
    path = Path(plan_path)
    if not text.strip():
        raise Prikaz("prázdný text kroku %s" % cast_id)
    if not path.parent.is_dir():
        raise Prikaz("složka plánu neexistuje: %s" % path.parent)
    v = path.is_file() and cast.nejdriv(cast.doc(path), cast.data(path)["chunks"], cast_id)
    if v:  # nothing written, no check used
        return Krok("nejdriv", cast_id, ulozeno=False, dalsi=(v, "znovu"), plan=path)
    r, spadl = rychly(path), []
    try:
        d, druh = cast.pred_ulozenim(path, cast_id, stranka)
        stav = (d.get(cast_id) or {}) if r else {}  # read after the reset of an accepted step
        zk = stav.get("zkontrolovano", 0)
        text = stop.nouze(text) if zk >= stop.STOP else text
        posledni = r and cast_id == "rychly-nabidky" and zk >= stop.mez(
            max_kontrol(path), stav.get("zbyva") or [], path.read_text(encoding="utf-8").splitlines(), cast_id)
        kusy = rychly_krok.kusy(path, cast_id, text, posledni, dukazy)  # Rychlý: code writes every repeat around the model's text
        tela = [cast.telo(x.cast_id, x.text, path) for x in kusy]
        had = [cast.uloz_plan(path, x.cast_id, body) for x, (body, _) in zip(kusy, tela)][0]
    except Prikaz:
        raise
    except Exception as e:  # noqa: BLE001
        return Krok("oprav", cast_id, ulozeno=False, spadla=True, chyba=e, plan=path)
    try:  # way 1 is sold by the lead offer: its example follows the saved offer
        rychly_krok.obnov_priklad(path, cast_id, dukazy)
    except Exception as e:  # noqa: BLE001  saved is saved
        spadl.append(Vada("F-ZPUSOB-PRIKLAD", "chyba", None, "celý krok", "", "Příklad čísla 1 nešel přepočítat (%s): "
                          "zkontroluj cenu v nabídkách." % e, None))
    for j, x in enumerate(kusy):  # F6: the month rows are always the calculator's in Rychlý; saved is saved
        try:
            if r and x.cast_id == CISLA_ID:
                tela[j] = (_dopocitej(path, tela[j][0]) or tela[j][0], tela[j][1])
        except Exception as e:  # noqa: BLE001
            spadl.append(Vada("F-CIL", "chyba", None, "celý krok", "", "Měsíce nešly spočítat (%s): zkontroluj čísla ve vstupech." % e,
                              None))
    for x in kusy:
        d = cast.po_ulozeni(d, x.cast_id, had and len(kusy) == 1, stale=druh != "oprava")
    try:
        k = _zkontroluj(path, cast_id, text, list(zip(kusy, tela)), d, druh, dukazy, zdroje, stranka, spadl)
    except Exception:  # noqa: BLE001  saved = accepted
        try:
            k = _prijmi(path, cast_id, d, [], [], d[cast_id].get("zkontrolovano", 0), 0, druh, stranka,
                        zaver=len(kusy) > 1, spadla=True, plan=path, max_kontrol=max_kontrol(path))
        except Exception:  # noqa: BLE001
            k = Krok("posli", cast_id, spadla=True, plan=path)
    k.ceny = [x for kus in kusy for x in kus.ceny]
    k.poznamky = [x for kus in kusy for x in kus.poznamky]
    return k


def _nalezy(path, text, kusy, plan, **kw):
    """(findings of every saved chunk on the model's own lines, first-look lines)."""
    out, pohled = [], []
    for x, (body, own) in kusy:
        lead = len(x.text) - len(x.text.lstrip("\n"))
        found = cast.zkontroluj_cast(plan, x.cast_id, path, **kw)
        for f, k, m, q, o in cast.mista(found, plan.splitlines(), x.cast_id, x.text.splitlines(), len(body), (lead, own)):
            k2, q = rychly_krok.zpet(k, q, x, text)
            v = Vada(f.kod, f.uroven, k2, m if k is None else "ř. %d" % k2, q, f.oprava, o)
            out += [v] if v not in out else []
        pohled += [(rychly_krok.zpet(lead + own + j + 1, "", x, text)[0], s) for j, s in enumerate(body)]
    return out, pohled


def _zkontroluj(path, cast_id, text, kusy, d, druh, dukazy, zdroje, stranka, spadl=()):
    import plan_kontrola
    cast.zapis_stav(path, d)
    n, c, body = d[cast_id].get("zkontrolovano", 0), d[cast_id].get("cizi", 0), kusy[0][1][0]
    plan = path.read_text(encoding="utf-8")
    poradi = [k for k, v in d.items() if isinstance(v, dict) and not k.startswith("_")]
    nalezy, pohled = _nalezy(path, text, kusy, plan, poradi=poradi, dukazy=dukazy, zdroje=zdroje, pokus=n + 1)
    nalezy += spadl
    vlastni = [f for f in nalezy if f.uroven == "chyba" and not f.cizi]
    cizi = [f for f in nalezy if f.uroven == "chyba" and f.cizi]
    n, c = (n, c + 1) if cizi and not vlastni else (n + 1, c)  # another part: own rounds
    kody = sorted({f.kod for f in vlastni + cizi})
    mk = max_kontrol(path)
    mk = stop.mez(mk, [f.kod for f in vlastni], plan.splitlines(), cast_id) if rychly(path) else mk
    kw = {"prvni": n + c == 1, "pohled": plan_kontrola.prvni_pohled(cast_id, pohled) if n + c == 1 else [], "plan": path,
          "max_kontrol": mk}
    if cast_id == CISLA_ID and vlastni and n == mk and _dopocitej(path, body):
        plan = path.read_text(encoding="utf-8")
        left = cast.zkontroluj_cast(plan, cast_id, path, poradi=poradi, dukazy=dukazy, zdroje=zdroje, pokus=n + 1)
        kody = sorted({f.kod for f in left if f.uroven == "chyba"})
        return _prijmi(path, cast_id, d, [], kody, n, c, druh, stranka, dopocitano=True, plan=path, max_kontrol=mk)
    if (vlastni and n <= mk) or (cizi and not vlastni and c <= mk):
        d[cast_id] = cast.polozka(d[cast_id], sorted({f.cizi for f in cizi}), zkontrolovano=n, hotova=False, zbyva=kody,
                                  **({"cizi": c} if c else {}))
        cast.zapis_stav(path, d)
        return Krok("oprav", cast_id, nalezy, n, cizi=not vlastni, **kw)
    return _prijmi(path, cast_id, d, nalezy, kody, n, c, druh, stranka, zaver=len(kusy) > 1, **kw)


def _dopocitej(path, body):
    """Writes the calculator's month rows and „Hodiny týdně“ over the written ones -> the new body; None: block can't
    be counted."""
    import penize
    from cteni import _Plan
    d = penize.penize(_Plan(path.read_text(encoding="utf-8").splitlines()))
    if d is None:
        return None
    old = [k for k, line in enumerate(body) if MESIC_ROW.match(line)]
    keep = [HODINY_ROW.sub(lambda m: m.group(1) + penize.hodiny(d), line)
            for k, line in enumerate(body) if k not in old]
    head = next((k for k, line in enumerate(keep) if line.startswith("- **Klienti do cíle:**")), None)
    at = old[0] if old else len(keep) if head is None else head + 1
    while not old and head is not None and at < len(keep) and keep[at].startswith((" ", "\t")):
        at += 1
    new = keep[:at] + penize.radky(d) + keep[at:]
    cast.uloz_plan(path, CISLA_ID, new)
    return new


def _prijmi(path, cast_id, d, nalezy, kody, n, c, druh, stranka, zaver=False, **kw):
    """zaver: the step saved the last chunks together (Rychlý), so the end flow starts as after prehled."""
    d[cast_id] = cast.polozka(d[cast_id], zkontrolovano=n, hotova=True, zbyva=kody, **({"cizi": c} if c else {}))
    kolo, konec = 0, zaver or cast_id == PREHLED
    if zaver:
        d.update({x: dict(d[x], hotova=True, odeslano=True) for x in (CISLA_ID, cast_id, PREHLED)})
        d[PREHLED].pop("zastarala", None)
    elif rychly(path) and not konec and druh != "novy" and rychly_krok.obnov(path, _dopocitej):
        d[PREHLED] = dict(d.get(PREHLED, {}), hotova=True, odeslano=True)
        d[PREHLED].pop("zastarala", None)
        d.update({KONEC: {"od": path.stat().st_mtime_ns, "kolo": 0}} if druh == "zmena" else {})  # the page is due again
    if druh == "oprava":  # a page fix: no chat, one more round
        kolo = d[KONEC]["kolo"] = d[KONEC].get("kolo", 0) + 1
        d[KONEC].update({"vynechana": True} if kolo > MAX_KOL else {})
    elif konec:  # never sent to chat; the end flow starts
        d[cast_id]["odeslano"] = True
        d[KONEC] = {"od": path.stat().st_mtime_ns, "kolo": 0}
    cast.zapis_stav(path, d)
    posli, nxt, akce = cast.dal(path, dict(d, **{cast_id: dict(d[cast_id], odeslano=True)}), stranka)
    if druh != "oprava":
        d.pop(CEKA, None)
        d.update({CEKA: ([] if konec else [cast_id]) + posli} if not konec or posli else {})
    cast.zapis_stav(path, d)
    stav = "konec" if kolo > MAX_KOL else "zmena" if druh == "zmena" and rychly(path) else \
        "report" if kolo or akce == "report" else "zmena" if druh == "zmena" else "posli"
    return Krok(stav, cast_id, nalezy, n, posli=[] if kolo else posli, dalsi=(nxt, akce), kolo=kolo, **kw)


def cli_krok(a):
    import plan_kontrola
    plan = Path(a.plan).resolve()
    if plan.name != cast.PLAN_MD:
        raise Prikaz("plán se musí jmenovat %s, ne %s" % (cast.PLAN_MD, plan.name))
    md = plan.parent / KROK_MD
    text = md.read_text(encoding="utf-8-sig") if md.is_file() else ""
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
    ceny = getattr(k, "ceny", []) if k.ulozeno else []
    head = list(getattr(k, "poznamky", [])) if k.ulozeno else []  # code's own rewrites first: the web keeps the head
    head += [CENA % ", na ".join("„%s“ (obor %s)" % (c, L) for L, c in ceny)] if ceny else []
    print("\n".join(head + [out]))
    return k.kod


def cli_dalsi(a):
    if a.odeslano:
        cast.dalsi(a.plan, a.odeslano, a.stranka)
    posli, nxt, akce = cast.dal(a.plan, cast.doc(a.plan), a.stranka)
    r = rychly(a.plan)
    for x in posli if r else ():  # Rychlý steps stay in the file: an accepted one counts as delivered
        cast.dalsi(a.plan, x, a.stranka)
    posli = [] if r else posli
    if posli:
        nxt, (tail, extra) = posli[0], _tail(posli[1:], nxt, akce, a.plan)
        line = "Pošli krok %s do chatu z uložené části v plánu, %s), %s%s" % (nxt, ULOZ, POD, tail)
    elif akce in ("report", "hotovo"):
        line, extra = ("Plán je novější než stránka s přehledem, nebo stránka chybí: teď " + (KONEC_R if r else KONEC_T)
                       if akce == "report"
                       else "Plán je odeslaný celý a stránka je aktuální."), [] if akce == "report" else [PO_KONCI]
    else:
        tail, extra = _tail([], nxt, akce, a.plan)
        line = tail[0].upper() + tail[1:]
        line += " Starý %s před zápisem přečti." % MD if (Path(a.plan).resolve().parent / KROK_MD).is_file() else ""
    print("\n".join([nxt or "hotovo", line] + extra + [DAL]))
    return 0
