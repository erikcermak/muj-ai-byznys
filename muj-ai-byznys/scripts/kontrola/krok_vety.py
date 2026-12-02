"""Every sentence `cast.py krok` prints (plan 2026-12-01 §3): the next-action texts and `Krok`, the result the step
flow in krok.py returns. Import through krok.py."""
from collections import namedtuple

from cesty import tabulka
from cast import KROK_MD, MAX_KOL, PREHLED

MAX_KONTROL = 3  # the 4th call is accepted for the record (plan C9)
CISLA_ID = "cisla"  # its 3rd failed check writes the calculator's month rows, never „Doplníš:“ (plan 2026-12-02 §6)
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
                 posli=(), dalsi=(None, None), kolo=0, cizi=False, chyba=None, dopocitano=False):
        self.stav, self.cast_id, self.nalezy, self.n_kontrol, self.posli = stav, cast_id, list(nalezy), n_kontrol, posli
        self.ulozeno, self.spadla, self.prvni, self.pohled, self.kolo = ulozeno, spadla, prvni, list(pohled), kolo
        (self.dalsi_id, self.akce), self.cizi, self.chyba, self.dopocitano = dalsi, cizi, chyba, dopocitano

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
                        "příkaz znovu." if n < MAX_KONTROL or cid == CISLA_ID else "Co z CHYBA "
                        "nedoložíš, nahraď v %s řádkem „Doplníš:“ "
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
        elif self.dopocitano:
            first = ("Krok %s je uložený s měsíci, které spočítal kód z bloku „Z čeho počítám“. Pošli ho do chatu z "
                     "uložené části v plánu, ne z %s, %s; bez otázek bez něj), %s%s" % (cid, MD, ULOZ, POD, tail))
        elif self.stav == "zmena":
            first = "Část %s je uložená. Pošli ji do chatu podle `zpravy.md` („Změna je jen změněná část…“) %s%s" \
                    % (cid, POD, tail)
        else:
            first = "Krok %s je uložený. %s%s" % (cid, "Ve stejné odpovědi hned " if cid == PREHLED else POSLI, tail)
        return "\n".join(rows + [first] + extra + [DAL])
