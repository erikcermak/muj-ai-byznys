"""Every sentence `cast.py krok` prints (plan 2026-12-01 §3): the next-action texts and `Krok`, the result the step
flow in krok.py returns. Import through krok.py."""
from collections import namedtuple

from cesty import SKILL, tabulka
from cast import KROK_MD, MAX_KOL, PREHLED, doc

MAX_KONTROL = 3  # Úplný: the 4th call is accepted for the record (plan C9); Rychlý: rychly.json maxKontrol
CISLA_ID = "cisla"  # its last failed check writes the calculator's month rows, never „Doplníš:“ (plan 2026-12-02 §6)
# Printed after every step: after the interview nothing waits for the person (plan 2026-12-02-muj-ai-byznys-rychly §1).
DAL = ("Odpověď ukonči až závěrečnými větami (zpravy.md; bez otázek koncem z bez-otazek.md, část 2). Po rozhovoru se "
       "na nic neptej (jen otázku na konci bloku z `cast.py vystupy`): žádná jiná otázka, žádné „pokračuj?“ ani „napiš pokračuj“, žádný průběžný souhrn „co chybí“, nikdy nečekej na odpověď a nezastavuj kvůli délce, dlouhá "
       "odpověď je v pořádku. „Po té části nic nepiš“ v lekci platí jen pro text kroku: po přečtení lekcí hned piš další krok. "
       "Fakt, který chybí, napiš jako „odhad, protože …“ nebo řádek „Doplníš:“ a pokračuj.")
CTI = "Čti celé, každý soubor 1 voláním, všechny najednou, nikdy cat/head/sed: "
KONEC_T = "udělej `references/konec-planu.md` od kroku 1 až po závěrečné věty (bez otázek `bez-otazek.md`, část 2)."
# Rychlý (plan 2026-12-02 F1, F7): steps live only in the file; the chat gets the short summary at the end.
KONEC_R = "udělej `references/rychly.md`, část 6, od kroku 1 až po závěrečné věty (bez otázek `bez-otazek.md`, část 2)."
HOTOVO_R = ("pošli 3 až 5 řádků shrnutí (`rychly.md`, část 6, krok 5) a pod ně závěrečné věty (`zpravy.md`; bez otázek "
            "`bez-otazek.md`, část 2), nic jiného: žádný seznam slabin, oprav ani nástrojů.")
# Owner 12-05: after the end the person answers the open-folder question or asks where the files are.
PO_KONCI = ('Plán už má konec: na „ano“ k otevření složky spusť `cast.py otevri "<plán>"`, na dotaz, kde co najde, '
            '`cast.py vystupy "<plán>" --jen-seznam` a pošli jen to, co vypíše, bez nového shrnutí.')
JEN_RADKY = "Uprav je nástrojem Edit, soubor nikdy nepiš celý znovu."  # G8
POZOR_NECHCI = ("POZOR: člověk nechce „%s“ Když některý z 10 způsobů nebo jeho prodej něco z toho potřebuje, vyměň tu kartu a "
                "spusť stejný příkaz znovu, jinak pokračuj. Platí to i pro nabídky, místa a první úkoly.")
TICHO = "do chatu ho neposílej, pokračuj dalším krokem: "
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


def max_kontrol(plan_path=None):
    """Checks before a step is accepted anyway: 3 in Úplný, rychly.json „maxKontrol“ in Rychlý."""
    import cast
    return cast.data(plan_path).get("maxKontrol") or MAX_KONTROL if plan_path else MAX_KONTROL


def cti_kroku(cid, plan_path=None):
    """([absolute files to read], hint) for step `cid`: the chunk's „cti“ list in Rychlý, else the SKILL.md table."""
    import cast
    chunk = next((c for c in cast.data(plan_path)["chunks"] if c["id"] == cid), {}) if plan_path else {}
    if chunk.get("cti"):
        return [str(SKILL.parent / "references" / f) for f in chunk["cti"]], ""
    return tabulka().get(cid, ([], ""))


def rychly(plan_path):
    import cast
    return bool(plan_path) and cast.rezim(plan_path) == "rychly"


def _tail(posli, nxt, akce, plan_path=None):
    r = rychly(plan_path)
    pre = "" if r else "".join("pošli i krok %s do chatu z uložené části v plánu a " % x for x in posli)
    if akce in ("report", "hotovo"):
        if r:
            return pre + (KONEC_R if akce == "report" else HOTOVO_R), []
        return pre + (KONEC_T if akce == "report" else "pošli závěrečné věty (`zpravy.md`; bez otázek "
                      "`bez-otazek.md`, část 2)."), []
    try:
        cti, hint = cti_kroku(nxt, plan_path)
    except Exception:  # noqa: BLE001
        cti, hint = [], ""
    head = "%szavolej nástroj na čtení pro soubory %s ➜ %s%s ➜ `cast.py krok` pro %s%s." % (
        pre, "z řádku DALŠÍ" if cti else "kroku %s z tabulky v `SKILL.md`" % nxt, "" if r else "hledání ➜ ", MD, nxt,
        " znovu" if akce == "znovu" else "")
    return head, ["DALŠÍ %s · %s%s%s" % (nxt, CTI, ", ".join(cti), " (%s)" % hint if hint else "")] if cti else []


class Krok:
    """stav ∈ oprav/nejdriv/posli/report/konec/zmena; kolo > 0 = a page-fix round (konec: page given up)."""

    def __init__(self, stav, cast_id, nalezy=(), n_kontrol=0, *, ulozeno=True, spadla=False, prvni=False, pohled=(),
                 posli=(), dalsi=(None, None), kolo=0, cizi=False, chyba=None, dopocitano=False, plan=None,
                 max_kontrol=MAX_KONTROL):
        self.stav, self.cast_id, self.nalezy, self.n_kontrol, self.posli = stav, cast_id, list(nalezy), n_kontrol, posli
        self.ulozeno, self.spadla, self.prvni, self.pohled, self.kolo = ulozeno, spadla, prvni, list(pohled), kolo
        (self.dalsi_id, self.akce), self.cizi, self.chyba, self.dopocitano = dalsi, cizi, chyba, dopocitano
        self.plan, self.max_kontrol = plan, max_kontrol

    @property
    def kod(self):
        return 3 if self.spadla else 1 if self.stav in ("oprav", "nejdriv") else 0

    @property
    def cti(self):
        return cti_kroku(self.dalsi_id, self.plan)[0] if self.akce in ("napis", "znovu") else []

    def _hlava(self):
        import plan_kontrola
        shown = [f for f in self.nalezy if self.stav == "oprav" or f.uroven != "chyba"]
        return plan_kontrola.vypis(shown, self.cast_id, [], prvni=self.prvni and not self.spadla, kde=lambda f: f.misto,
                                   akce=lambda f: "oprav tento krok tak, aby sedělo s částí %s; část %s nepiš"
                                   % (f.cizi, f.cizi) if f.cizi else "oprav", pohled=self.pohled)

    def _nechci(self):
        """The person's own „nechci“ after the 10 ways of Rychlý, else ''."""
        if self.cast_id != "K01-P07" or self.stav != "posli" or not rychly(self.plan):
            return ""
        import rychly_pestre
        return rychly_pestre.nechci(self.plan.read_text(encoding="utf-8").splitlines())

    def text(self):
        if self.stav == "nejdriv":
            v = self.dalsi_id
            kody = ", ".join((doc(self.plan).get(v) or {}).get("zbyva") or []) or "viz její kontrola"
            return ("Krok %s se neuložil: část %s neprošla kontrolou (%s) a plán nesmí jít dál. Přepiš %s celou uloženou "
                    "částí %s z plánu, oprav ji podle řádků CHYBA z její poslední kontroly (když je nemáš, spusť ji beze "
                    "změny a kontrola je vypíše) a spusť `cast.py krok \"<plán>\" %s`. Až projde, napiš znovu krok %s.\n%s"
                    % (self.cast_id, v, kody, MD, v, v, self.cast_id, DAL))
        if not self.ulozeno:
            return nic_neulozeno(self.chyba)
        head, cid, n, r = self._hlava(), self.cast_id, self.n_kontrol, rychly(self.plan)
        rows = [head] if head else []
        if self.spadla:
            rows.append("Kontrola spadla, krok je uložený bez kontroly.")
        if self.stav == "oprav":
            rows.append("Krok nesedí s jinou částí plánu. Oprav v %s jen tenhle krok podle řádků CHYBA a spusť stejný "
                        "příkaz znovu." % MD if self.cizi else "Kontrola %d z %d neprošla. " % (n, self.max_kontrol) + (
                        "Oprav v %s jen řádky z CHYBA (vynech jen údaj bez zdroje nebo nepravdivý) a spusť stejný "
                        "příkaz znovu." if n < self.max_kontrol or cid == CISLA_ID else "Co z CHYBA "
                        "nedoložíš, nahraď v %s " + ("u ceny větou „odhad, protože …“, jinde řádkem „Doplníš:“," if r
                        else "řádkem „Doplníš:“ (`vyzkum.md`, Náhradní cesty)") + " a spusť stejný příkaz: krok se "
                        "uloží a ve stejné odpovědi jdi na další krok.") % MD)
            return "\n".join(rows + ([JEN_RADKY] if r else []) + [DAL])
        rows += [POZOR_NECHCI % x for x in [self._nechci()] if x]
        rows += ["Když bod neplatí, napiš krok znovu do %s a spusť stejný příkaz." % MD] if head else []
        tail, extra = _tail(self.posli, self.dalsi_id, self.akce, self.plan) if self.akce else ("", [])
        if self.akce is None:
            first = "Krok %s je uložený. Pošli ho do chatu celý, jak jsi ho napsal, %s%s" % (cid, POD, DALSI)
        elif r and self.stav == "konec":
            first, extra = ("Krok %s je uložený, do chatu ho neposílej. Krátkou stránku vynech a přidej o tom větu z `rychly.md`, část 6, krok 3, %s" % (cid, HOTOVO_R)), []
        elif r and self.kolo:
            first, extra = ("Krok %s je uložený jako oprava stránky, do chatu ho neposílej. Spusť znovu `report.py "
                            "kratce` podle `rychly.md`, část 6 (kolo %d z %d), a dokonči ji až po závěrečné věty."
                            % (cid, self.kolo, MAX_KOL)), []
        elif r and self.stav != "zmena":
            first = "Krok %s je uložený%s, %s%s" % (
                cid, " s čísly, které spočítal kód z bloku „Z čeho počítám“" if self.dopocitano else "", TICHO, tail)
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
