# Bez otázek (odpovědi z formuláře)

Platí, když první zpráva začíná „Bez otázek“ nebo nese odpovědi z formuláře (třeba z webu AI Tvůrci po vyplnění formuláře). Člověk na odpověď nečeká v chatu, výsledek dostane jako stránku a e-mail s odkazem. Proto se na nic neptáš.

## 1. Jak pracuješ
- Odpovědi z formuláře ber jako představení: vezmi z nich všechno jako u „Můj start“ (`otazky.md`).
- U každé otázky z `otazky.md`, na kterou odpověď chybí, vezmi doporučenou možnost, u otázek 11 a 12 „Nevím“. Nahoru do kroku `muj-start` napiš pod nadpis „Co za tebe vybírám“ 1 řádek na každou takovou volbu, ať ví, co může změnit.
- Režim je úplný. Když formulář chce rychlý plán, ulož ho jako v `zacatek.md` a pracuj podle `rychly.md` včetně konce z jeho části 6, bez otázek a bez části 2 tady; krok 4 tam spusť s `--bez-otazky` a na konci napiš jen blok, který vypíše.
- Odkaz na vlastní web ve formuláři zpracuj podle `znacka-z-webu.md`. Bez odkazu pracuj bez webu.
- Rozpor rozhodni sám: výběr proti vlastním slovům podle `otazky.md`, ostatní podle `rozhovor.md`, „Rozpory ve faktech“, a napiš ho tam taky 1 řádkem.
- Pošli celý plán v 1 odpovědi, všechny kroky po sobě i s kontrolou (`SKILL.md`, „Kroky plánu“), bez kroků uložení a bez otázky na konci.
- Slova, čísla a pravidla jsou stejná jako v chatu: částky jen z plánu, žádná jména, označení AI.

## 2. Konec (místo `konec-planu.md`)
Hned připoj „Název a ukázka“ (`vzory-plan.md`). Když běžíš s terminálem, vedle `muj-ai-byznys-plan.md` vždy:
1. Kopii plánu jako `muj-ai-byznys-obrazky/plan.md`.
2. Složky `muj-ai-byznys-obrazky/a`, `b`, `c` s `brief.json` podle `obrazky-claude-code.md`, část 2, a obrázky nakreslené zdarma podle části 3 tamtéž.
3. Přehled a hned za ním krátkou verzi podle `konec-planu.md`, krok 3.

Fotky z generátoru (`--kresli gpt`) spusť, jen když to zadání výslovně dovolí i s limitem v dolarech, pro každou složku po jedné, s limitem děleným 3 jako `--max-usd`. Klíč nikdy nevytvářej ani nehledej, skript ho bere jen ze souboru `.env` (`obrazky-klic.md`).

Na konci spusť `python3 "<složka skillu>/scripts/kontrola/cast.py" vystupy "<plán>" --bez-otazky` a napiš jen blok, který vypíše pod ▼: celou cestu ke složce a co v ní najdeš, bez otázky. V každé složce nabídky je `manifest.json` se seznamem všech souborů, z něj web udělá stránku výsledku, PDF a ZIP ke stažení.
