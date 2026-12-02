"""`cast.py krok` (plan 2026-12-01 §3): the step flow and every sentence the door prints; storage, regions and state
are cast.py's. API: krok(...) -> Krok (fields for the runner, text() for the CLI); cli_* = cast.py's CLI dispatch."""
from collections import namedtuple
from pathlib import Path

import cast
from cesty import tabulka
from cast import CEKA, KONEC, KROK_MD, MAX_KOL, PREHLED
from nacti import Prikaz

MAX_KONTROL = 3  # the 4th call is accepted for the record (plan C9)
DAL = ("Odpověď ukonči až závěrečnými větami (zpravy.md; bez otázek koncem z bez-otazek.md, část 2) nebo otázkou ❓ "
       "z otazky.md, nikdy kvůli délce ani prosbou o „pokračuj“, dlouhá odpověď je v pořádku. Zastav se jen pro fakt, "
       "který zná jen člověk.")
CTI = "Čti celé, každý soubor 1 voláním, všechny najednou, nikdy cat/head/sed: "
KONEC_T = "udělej `references/konec-planu.md` od kroku 1 až po závěrečné věty (bez otázek `bez-otazek.md`, část 2)."
MD = "`%s`" % KROK_MD
ULOZ, POD = "s čárou a řádkem uložení (`zpravy.md`", "a hned pod textem ve stejné odpovědi "
POSLI = "Pošli ho do chatu celý, jak jsi ho napsal, %s; bez otázek bez něj), %s" % (ULOZ, POD)
DALSI = "spusť `cast.py dalsi` (`SKILL.md`, „Soubor je stav“): řekne další krok."
Vada = namedtuple("Vada", "kod uroven radek misto ukazka oprava cizi")


def spatny_prikaz(e):
    return ("Špatný příkaz: %s. Oprav ho podle `SKILL.md`, krok 1, a spusť znovu; %s zůstává, a když jsi ho v tomto "
            "chatu nečetl, před zápisem ho přečti.\n%s" % (str(e).rstrip("."), MD, DAL))


def nic_neulozeno(e):
    return ("Kontrola spadla (%s: %s), nic se neuložilo: krok projdi ručně podle `SKILL.md` („Bez Pythonu …“).\n%s"
            % (type(e).__name__, e, DAL))


def _tail(posli, nxt, akce):
    pre = "".join("pošli i krok %s do chatu z uložené části v plánu a " % x for x in posli)
    if akce in ("report", "hotovo"):
        return pre + (KONEC_T if akce == "report" else "pošli závěrečné věty (`zpravy.md`; bez otázek "
                      "`bez-otazek.md`, část 2)."), []
    try:
        cti, hint = tabulka().get(nxt, ([], ""))
    except Exception:  # noqa: BLE001
        cti, hint = [], ""
    head = "%szavolej nástroj na čtení pro soubory %s ➜ hledání ➜ %s ➜ `cast.py krok` pro %s%s." % (
        pre, "z řádku DALŠÍ" if cti else "kroku %s z tabulky v `SKILL.md`" % nxt, MD, nxt,
        " znovu" if akce == "znovu" else "")
    return head, ["DALŠÍ %s · %s%s%s" % (nxt, CTI, ", ".join(cti), " (%s)" % hint if hint else "")] if cti else []


class Krok:
    """stav ∈ oprav/posli/report/konec/zmena; kolo > 0 = a page-fix round (konec: page given up)."""

    def __init__(self, stav, cast_id, nalezy=(), n_kontrol=0, *, ulozeno=True, spadla=False, prvni=False, pohled=(),
                 posli=(), dalsi=(None, None), kolo=0, cizi=False, chyba=None):
        self.stav, self.cast_id, self.nalezy, self.n_kontrol, self.posli = stav, cast_id, list(nalezy), n_kontrol, posli
        self.ulozeno, self.spadla, self.prvni, self.pohled, self.kolo = ulozeno, spadla, prvni, list(pohled), kolo
        (self.dalsi_id, self.akce), self.cizi, self.chyba = dalsi, cizi, chyba

    @property
    def kod(self):
        return 3 if self.spadla else 1 if self.stav == "oprav" else 0

    @property
    def cti(self):
        return tabulka().get(self.dalsi_id, ([], ""))[0] if self.akce in ("napis", "znovu") else []

    def _hlava(self):
        import plan_kontrola
        shown = [f for f in self.nalezy if self.stav == "oprav" or f.uroven != "chyba"]
        return plan_kontrola.vypis(shown, self.cast_id, [], prvni=self.prvni and not self.spadla, kde=lambda f: f.misto,
                                   akce=lambda f: "oprav tento krok tak, aby sedělo s částí %s; část %s nepiš"
                                   % (f.cizi, f.cizi) if f.cizi else "oprav", pohled=self.pohled)

    def text(self):
        if not self.ulozeno:
            return nic_neulozeno(self.chyba)
        head, cid, n = self._hlava(), self.cast_id, self.n_kontrol
        rows = [head] if head else []
        if self.spadla:
            rows.append("Kontrola spadla, krok je uložený bez kontroly.")
        if self.stav == "oprav":
            rows.append("Krok nesedí s jinou částí plánu. Oprav v %s jen tenhle krok podle řádků CHYBA a spusť stejný "
                        "příkaz znovu." % MD if self.cizi else "Kontrola %d z %d neprošla. " % (n, MAX_KONTROL) + (
                        "Oprav v %s jen řádky z CHYBA (vynech jen údaj bez zdroje nebo nepravdivý) a spusť stejný "
                        "příkaz znovu." if n < MAX_KONTROL else "Co z CHYBA nedoložíš, nahraď v %s řádkem „Doplníš:“ "
                        "(`vyzkum.md`, Náhradní cesty) a spusť stejný příkaz: krok se uloží a ve stejné odpovědi jdi "
                        "na další krok.") % MD)
            return "\n".join(rows + [DAL])
        rows += ["Když bod neplatí, napiš krok znovu do %s a spusť stejný příkaz." % MD] if head else []
        tail, extra = _tail(self.posli, self.dalsi_id, self.akce) if self.akce else ("", [])
        if self.akce is None:
            first = "Krok %s je uložený. Pošli ho do chatu celý, jak jsi ho napsal, %s%s" % (cid, POD, DALSI)
        elif self.stav == "konec":
            first, extra = ("Krok %s je uložený, do chatu ho neposílej. Stránku s přehledem vynech i s jejím řádkem, "
                            "PDF podle `pdf.md` a závěrečné věty pošli (bez otázek `bez-otazek.md`, část 2)." % cid), []
        elif self.kolo:
            first, extra = ("Krok %s je uložený jako oprava stránky, do chatu ho neposílej. Spusť znovu `report.py` "
                            "podle `konec-planu.md`, krok 1 (kolo %d z %d), a dokonči konec plánu až po závěrečné věty."
                            % (cid, self.kolo, MAX_KOL)), []
            first += " Když stránka ani teď nevznikne, vynech ji, PDF a závěrečné věty pošli." \
                if self.kolo == MAX_KOL else ""
        elif self.stav == "zmena":
            first = "Část %s je uložená. Pošli ji do chatu podle `zpravy.md` („Změna je jen změněná část…“) %s%s" \
                    % (cid, POD, tail)
        else:
            first = "Krok %s je uložený. %s%s" % (cid, "Ve stejné odpovědi hned " if cid == PREHLED else POSLI, tail)
        return "\n".join(rows + [first] + extra + [DAL])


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
    if (vlastni and n <= MAX_KONTROL) or (cizi and not vlastni and c <= MAX_KONTROL):
        d[cast_id].update(zkontrolovano=n, hotova=False, zbyva=kody, **({"cizi": c} if c else {}))
        cast.zapis_stav(path, d)
        return Krok("oprav", cast_id, nalezy, n, cizi=not vlastni, **kw)
    return _prijmi(path, cast_id, d, nalezy, kody, n, c, druh, stranka, **kw)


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
