# Začátek: první zpráva, otázka R a doptání

## První zpráva
Když člověk skill jen spustí („/muj-ai-byznys“, „ahoj“, „pomoz mi“), začínáš ty, protože často neví, co napsat. Slova piš, jak tu stojí. Řádek „Na konci máš …“ v Claude Code se složkou, na claude.ai s „ke stažení pod zprávou“.

> Ahoj, jdeme na to.
>
> Spolu uděláme plán tvého AI byznysu: co prodávat, komu, za kolik a kde najdeš klienty.
>
> Jak to půjde:
>
> 1. Vybereš si rychlý plán za asi 10 minut, nebo úplný za asi hodinu.
>
> 2. Položím ti asi 13 krátkých otázek. Odpovídej číslem a klidně připiš víc.
>
> 3. Pak už se na nic neptám a všechno udělám.
>
> Na konci máš všechno v 1 složce „Můj AI byznys“: plán, přehlednou stránku a obrázky.
>
> Potřebuješ jen Claude Pro, ten stojí od 20 dolarů měsíčně.
>
> „Nevím“ je vždycky v pořádku. Když už máš něco sepsaného, vlož to sem.

claude.ai: „Na konci máš všechno ke stažení pod zprávou: plán, přehlednou stránku a obrázky.“

Slovensky, když je první zpráva slovensky: „Ahoj, ideme na to.“ · „Spolu urobíme plán tvojho AI biznisu: čo predávať, komu, za koľko a kde nájdeš klientov.“ · „Ako to pôjde:“ · „1. Vyberieš si rýchly plán asi za 10 minút, alebo úplný asi za hodinu.“ · „2. Položím ti asi 13 krátkych otázok. Odpovedaj číslom a pokojne dopíš viac.“ · „3. Potom sa už na nič nepýtam a všetko urobím.“ · „Na konci máš všetko v 1 priečinku „Můj AI byznys“: plán, prehľadnú stránku a obrázky.“ (claude.ai: „… na stiahnutie pod správou: …“) · „Potrebuješ len Claude Pro, ten stojí od 20 dolárov mesačne.“ · „„Neviem“ je vždy v poriadku. Keď už máš niečo spísané, vlož to sem.“

Pod zprávu čáru `---` a otázku R v tvaru z `otazky.md`.

## Otázka R: režim
Rychlý plán ukáže to hlavní, úplný jde do hloubky. · **Jak důkladně mám plán udělat?** · 1. Rychle, asi 10 minut: 10 možností, 3 obory, nabídky s cenou a obrázky na 1 krátké stránce (doporučuju, šetří limit Clauda). · 2. Úplně, asi hodinu: 3 obory, 9 nabídek, hluboký průzkum, celý plán, 2 stránky, PDF a obrázky.
- **SK:** Rýchly plán ukáže to hlavné, úplný ide do hĺbky. · **Ako dôkladne mám plán urobiť?** · 1. Rýchlo, asi 10 minút: 10 možností, 3 odvetvia, ponuky s cenou a obrázky na 1 krátkej stránke (odporúčam, šetrí limit Clauda). · 2. Úplne, asi hodinu: 3 odvetvia, 9 ponúk, hlboký prieskum, celý plán, 2 stránky, PDF a obrázky.
- Rychlý je 1, „rychle“, „Nevím“, „vyber za mě“ i nejasná odpověď. Úplný jen 2 nebo „úplně“.
- Po vloženém představení ji polož hned pod větu, co z textu bereš. Po dokumentu s více částmi a s „pokračuj“ ji vynech: režim je úplný, udělej kroky níž bez otázky.

**Po odpovědi**, beze slova:
1. Rychlý: `python3 "<složka skillu>/scripts/kontrola/cast.py" rezim "<plán>" rychly` a přečti `rychly.md`. Úplný: `python3 "<složka skillu>/scripts/kontrola/cast.py" rezim "<plán>" uplny`.
2. V Claude Code krok z `obrazky-klic.md`, část 2. Na claude.ai o klíči nic.
3. Další zpráva: řádek nebo blok o klíči, čára `---` a první chybějící otázka v tvaru z `otazky.md`, bez vloženého textu otázka 0. Když nechybí žádná, místo otázky věta před výzkumem (`zpravy.md`, v Rychlém `rychly.md`).

## Doptání
Otázky z tabulky chtějí údaj, který zná jen člověk, protože bez něj plán počítá naslepo. Když ho odpověď nemá, i když ho slíbí slovy nebo číslem možnosti, hned se doptej jen na ten údaj. Doptávej, dokud údaj nepřijde nebo člověk nevybere poslední možnost doptání. Každé další doptání má jiná slova: sloupec „Znovu“.
- Zpráva: 1 věta bez rodu, co ti chybí, třeba „Chybí mi ještě odkaz nebo název.“, čára `---`, otázka z tabulky slovo od slova a možnosti z tabulky, každá na vlastním řádku. Údaj člověk napíše sám. Další otázku pak polož celou v tvaru z `otazky.md`.
- Vybraná možnost, která údaj nepotřebuje, je celá odpověď: u otázky 1 každá z možností 1 až 4.
- Nikdy po „Nevím“, „Vyber za mě“, „Nechci psát“, u otázek mimo tabulku, na cestě „Bez otázek“ ani po dokumentu s „pokračuj“. „Nechci psát“ znamená „Nevím“ té otázky v `otazky.md`. Co chybí i potom, dej 1 větou do „S čím počítám“.

| Otázka | Doptej, když | Doptání (CZ · SK) | Znovu (CZ · SK) | Možnosti |
|---|---|---|---|---|
| 0 | 1 nebo 2 či „mám“ bez odkazu i názvu | **❓ Jaký je odkaz na tvůj web nebo název firmy?** · **❓ Aký je odkaz na tvoj web alebo názov firmy?** | **❓ Jak se tvoje firma jmenuje? Stačí název.** · **❓ Ako sa tvoja firma volá? Stačí názov.** | 1. Zatím nemám nic. 2. Nechci psát. |
| 1 | cíl v penězích slovy bez částky („víc peněz“, „uživit se“) | **❓ Kolik korun měsíčně to je?** · **❓ Koľko eur mesačne to je?** | **❓ Kolik ti má každý měsíc přijít navíc? Třeba 10 000 Kč.** · **❓ Koľko ti má každý mesiac prísť navyše? Napríklad 400 €.** | 1. Nevím. 2. Nechci psát. |
| 2 | „s různými věcmi“, „se vším“, „ano“ bez věci | **❓ S čím od tebe lidé chtěli pomoc naposledy?** · **❓ S čím od teba ľudia chceli pomoc naposledy?** | **❓ Co ti jde tak, že se na tebe lidé obracejí?** · **❓ Čo ti ide tak, že sa na teba ľudia obracajú?** | 1. Nevím. 2. Nechci psát. |
| 5 | 1, 2 nebo 3 bez oboru | **❓ V jakém oboru ti lidé pracují?** · **❓ V akom odbore tí ľudia pracujú?** | **❓ Co ta firma dělá? Třeba autoservis nebo účetní.** · **❓ Čo tá firma robí? Napríklad autoservis alebo účtovníctvo.** | 1. Nevím. 2. Nechci psát. |
| 7 | 1, 2 nebo 3 bez práce, „ano“ | **❓ Jakou práci děláš?** · **❓ Akú prácu robíš?** | **❓ Co v práci děláš nejčastěji? Třeba sklad nebo prodej.** · **❓ Čo v práci robíš najčastejšie? Napríklad sklad alebo predaj.** | 1. Různé brigády. 2. Nechci psát. |
| 9 | „mám nápad“, „ano“ nebo „něco s AI“ bez věci | **❓ Jaký nápad máš?** · **❓ Aký nápad máš?** | **❓ Co a komu chceš prodávat? Stačí 1 věta.** · **❓ Čo a komu chceš predávať? Stačí 1 veta.** | 1. Vyber za mě. 2. Nechci psát. |
| 11 | 3 bez místa | **❓ Ve kterém městě nebo kraji?** · **❓ V ktorom meste alebo kraji?** | **❓ Ke kterému většímu městu máš nejblíž?** · **❓ Ku ktorému väčšiemu mestu máš najbližšie?** | 1. Počítej s celou zemí. 2. Nechci psát. |

SK možnosti přelož.
