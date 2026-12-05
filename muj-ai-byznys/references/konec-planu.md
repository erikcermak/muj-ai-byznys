# Konec plánu

Po kroku `prehled`, beze slova k člověku a bez otázky, v tomto pořadí:
1. Zpráva „Název a ukázka“ podle `vzory-plan.md`.
2. Obrázky vždy, i když je v zadáních hodně polí k doplnění: vyplň je a nakresli podle `obrazky-claude-code.md`, části 2 až 4, zdarma. V Claude Code vždy i fotky podle části 5 (klíč hlídá skript, jeho řádek „Fotky…“ předej slovo od slova), v popředí, ať je stránka i PDF už vezmou.
3. Přehled plánu jako stránka: `python3 "<složka skillu>/scripts/report.py" render "<plán>" --obrazky "<složka plánu>/muj-ai-byznys-obrazky" --out "<složka plánu>/muj-ai-byznys-prehled" --hledani "<složka plánu>/zdroje-z-hledani.md"`; stránku hned i zkontroluje. Stránka je `<složka plánu>/muj-ai-byznys-prehled/prehled.html`. Exit 1: oprav krok s řádkem, na který ukazuje, a ulož ho přes `cast.py krok`. Exit 3: doplň část nebo řádek, který chyba jmenuje. Po obou spusť znovu, nejvýš 2×. Exit 2: chybí plán nebo špatný příkaz, oprav 1×. Když stránka ani potom nevznikne, vynech ji i její řádek beze slova; vlastní HTML nepiš, PDF a závěrečné věty pošli vždy.
   Hned potom stejný příkaz se slovem `kratce` místo `render` udělá krátkou verzi `<složka plánu>/muj-ai-byznys-prehled/kratce.html` a stejně ji zkontroluje. Řádek `warning: kratce: …` jen řekne, který blok chybí nebo že věta plánu má datum; nic nedoplňuj ani nepřepisuj. Při exit 1 nebo 3 ji spusť znovu nejvýš 1×, potom ji vynech beze slova; přehled ani PDF na ní nezávisí.
4. PDF podle `pdf.md`.
5. `python3 "<složka skillu>/scripts/kontrola/cast.py" vystupy "<plán>"`
6. Závěrečné věty ze `zpravy.md` s blokem pod ▼, který vypsal krok 5, beze změny.
