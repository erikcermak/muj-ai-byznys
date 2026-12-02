# Konec plánu

Po kroku `prehled`, beze slova k člověku:
1. Přehled plánu jako stránka: `python3 "<složka skillu>/scripts/report.py" render "<plán>" --obrazky "<složka plánu>/muj-ai-byznys-obrazky" --out "<složka plánu>/muj-ai-byznys-prehled" --hledani "<složka plánu>/zdroje-z-hledani.md"`; stránku hned i zkontroluje. Stránka je `<složka plánu>/muj-ai-byznys-prehled/prehled.html`. Exit 1: oprav krok s řádkem, na který ukazuje, a ulož ho přes `cast.py krok`. Exit 3: doplň část nebo řádek, který chyba jmenuje. Po obou spusť znovu, nejvýš 2×. Exit 2: chybí plán nebo špatný příkaz, oprav 1×. Když stránka ani potom nevznikne, vynech ji i její řádek beze slova; vlastní HTML nepiš, PDF a závěrečné věty pošli vždy.
   Hned potom stejný příkaz se slovem `kratce` místo `render` udělá krátkou verzi `<složka plánu>/muj-ai-byznys-prehled/kratce.html` a stejně ji zkontroluje. Řádek `warning: kratce: …` jen řekne, který blok chybí nebo že věta plánu má datum; nic nedoplňuj ani nepřepisuj. Při exit 1 nebo 3 ji spusť znovu nejvýš 1×, potom ji vynech beze slova; přehled ani PDF na ní nezávisí.
2. PDF podle `pdf.md`.
3. Závěrečné věty ze `zpravy.md`.

Na „ano“ obrázky kreslí `python3 "<složka skillu>/scripts/obrazky.py" "<složka plánu>/muj-ai-byznys-obrazky" --kresli svg`, briefy podle `obrazky-claude-code.md`. Potom znovu krok 1 výš, ať přehled má i obrázky.
