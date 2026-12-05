# Plán krok za krokem

Po poslední odpovědi pošleš celý plán v 1 odpovědi, protože mezi kroky člověk nemá co rozhodnout: věta před výzkumem ➜ kroky z tabulky v `SKILL.md`, každý hned po kontrole ➜ závěrečné věty. Text kroku v ní stojí vždy těsně před dalším voláním nástroje, nikdy na jejím konci. Po rozhovoru odpověď končí jen závěrečnými větami. V Rychlém jde do chatu jen to, co říká `rychly.md`. Chybějící údaj z webu hledej dál po Náhradních cestách 1 až 4 (`vyzkum.md`, bez webu „Když web nefunguje“), teprve potom ho odhadni („odhad, protože …“) nebo dej řádek „Doplníš:“. Volbu rozhodni doporučenou možností a řekni 1 větou proč. Dlouhá odpověď je v pořádku: plán nahrazuje celý 1. modul kurzu.

**Věta před výzkumem:** hned po poslední odpovědi, před prvním hledáním, napiš slovo od slova jen tohle a pak začni hledat: „Mám od tebe všechno, co potřebuju. Teď na webu udělám důkladný průzkum a připravím ti podrobnou strategii a plán krok za krokem, ať můžeš s AI vydělávat co nejdřív. Zabere mi to asi hodinu a na nic se už ptát nebudu. Ozvu se, až bude všechno hotové.“ · SK „Mám od teba všetko, čo potrebujem. Teraz na webe urobím dôkladný prieskum a pripravím ti podrobnú stratégiu a plán krok za krokom, nech môžeš s AI zarábať čo najskôr. Zaberie mi to asi hodinu a na nič sa už pýtať nebudem. Ozvem sa, keď bude všetko hotové.“ Za celý plán 1×, i když plán začíná pozdějším krokem po vloženém dokumentu. Před dalším krokem ji nepiš.

## Tvar každého kroku
1. Odpověď lekce celá podle jejího vzoru: karty, srovnání, tabulky a obrázky, které lekce chce. Štítky řádků piš slovo od slova jako ve vzoru, přehled podle nich skládá karty nabídek. U kroku mimo lekce podle jeho souboru. Mezi velké bloky `---`, mezi menší prázdný řádek.
2. Čára `---` a pod ní 1 řádek uložení z oddílu Uložení.
3. Uložená část celá, jak je v souboru: u lekce z jejího NA KONCI, u kroku mimo lekce ze `sekce-dokumentu.md`, nadpis a řádky beze změny, u `prvnich-30-dni` všechny týdny i první krok. Nikdy jen shrnutí.

Každý fakt je v plánu 1×: co nese uložená část, nad čarou neopakuj doslova. Rozpis lekce nad čarou zůstává celý. Části „Co ukážeš“ a co soubory chtějí „v přemýšlení“, do chatu nepiš.

- **Nahoře u kroku `muj-start`:** nadpis `## Čím můžeš vydělávat s AI`, Tvůj náskok a S čím počítám (`rozhovor.md`), u vloženého dokumentu výsledek kontroly vložených částí (`SKILL.md`).
- **U kroku `K01-P07`** pod doporučení slovo od slova: „Plán dělám pro způsob číslo X. Když chceš jiný způsob, napiš třeba „chci číslo 3“ a plán pro něj přepočítám.“ · SK „Plán robím pre spôsob číslo X. Keď chceš iný spôsob, napíš napríklad „chcem číslo 3“ a plán preň prepočítam.“ X je číslo doporučeného způsobu.
- **U kroku `K01-P12+P14`** pod výběr oborů: „Když chceš jiný obor, napiš třeba „změň C na C2“.“ · SK „Keď chceš iné odvetvie, napíš napríklad „zmeň C na C2“.“
- **Levnější náhrada:** když dokument zmiňuje program, aplikaci nebo konkurenci, která to dělá levněji, přidej u kroku `K01-P20` 1 řádek, proč on a ne ona.
- **Co člověk dělat nechce** (volat, natáčet se), v plánu není. Když se prodejní hovor obejít nedá, nabídni 1× nad čarou: „Napiš „nácvik“ a zahraju majitele.“
- **Řádek Stav** je v plánu 1×, hned pod čarou kroku `prvnich-30-dni`, nad „Prvních 30 dní“, s konečnými hodnotami: hotové všechny části, bez „Další část“, Hlavní obor, Můj 1. krok (první krok plánu podle `SKILL.md` slovo od slova, s dnem a časem) a datum. Co je hotové, poznáš v novém chatu podle nadpisů v dokumentu, protože platí dokument.
- **Další kroky** (`vzory-plan.md`) přijdou za krokem `dodani`, za uloženou částí, oddělené jen prázdným řádkem.
- **Když dokument už má hotové části**, začni prvním krokem, jehož uložená část chybí. Hotové části opiš beze změny, jen s opravami z kontroly.
- **Komunitu AI Tvůrci** jmenuj jen ve větách, které ji v souborech mají slovo od slova, a nejvýš 1× v části Co AI udělá s tvou prací. Bez nátlaku, slibu příjmu a spěchu („jen dnes“).

## Závěrečné věty
Před nimi udělej PDF podle `pdf.md`. V Rychlém PDF není. Pořadí konce je v `konec-planu.md`, v Rychlém v `rychly.md`. Za Dalšími kroky, v Rychlém za shrnutím z `rychly.md`, napiš slovo od slova: „Plán je hotový. Když budeš chtít něco změnit, napiš mi nadpis té části, třeba „Moje ceny“ nebo „Prvních 30 dní“.“ · SK „Plán je hotový. Keď budeš chcieť niečo zmeniť, napíš mi nadpis tej časti, napríklad „Moje ceny“ alebo „Prvních 30 dní“.“

Pod ni vlož beze změny blok, který vypíše `python3 "<složka skillu>/scripts/kontrola/cast.py" vystupy "<plán>"` pod značkou ▼: celá cesta ke složce, každý soubor, který opravdu vznikl, s 1 větou, co v něm je, řádek komunity a nakonec otázka, jestli složku otevřít. Když výpis v téhle odpovědi ještě nemáš, spusť příkaz teď. Blok nikdy nepiš sám, nezkracuj ho a nepřekládej. Na claude.ai v něm cesta ani otázka není, soubory ze složky `/mnt/user-data/outputs/Můj AI byznys` přilož ke zprávě.

Otázka z bloku je jediná otázka po rozhovoru. Na „ano“ nebo „1“ spusť `python3 "<složka skillu>/scripts/kontrola/cast.py" otevri "<plán>"` a pošli jen větu, kterou vypíše. Na otázku, kde co najdeš nebo kde jsou výstupy, spusť `python3 "<složka skillu>/scripts/kontrola/cast.py" vystupy "<plán>" --jen-seznam` a pošli celý blok znovu, nikdy jen 1 větu.

Jinak se po závěrečných větách na nic neptej. Mimo změněné části píšeš potom nejvýš 2 věty, bez nového kroku, řádku Stav, úkolu, prosby o čísla, „napiš hotovo“ a „počkám“. Změna je jen změněná část pod čarou `---` a znovu závěrečná věta. Na rozloučení 1 řádek, který na nic nečeká. Na otázku, kam část patří: 1 věta s nadpisem.

## Uložení (slovo od slova)
**Poprvé (krok `muj-start`):** „Takhle si tuhle část plánu uložíš:“
1. Označ text pod čarou. Začni nadpisem „Můj start“ a skonči jeho posledním řádkem.
2. Zkopíruj ho. Na počítači zmáčkni Ctrl+C (na Macu Cmd+C). Na mobilu podrž prst na označeném textu a klepni na „Kopírovat“.
3. Vlož ho do dokumentu „Můj byznys na jedné stránce“.
   - Dokument ještě nemáš? Do adresního řádku prohlížeče napiš docs.new a zmáčkni Enter. Dokument pojmenuj „Můj byznys na jedné stránce“ a text vlož (na počítači Ctrl+V, na mobilu podrž prst a klepni na „Vložit“).
   - Dokument už máš? Smaž v něm starý řádek „Stav“ a staré části se stejnými nadpisy a na jejich místo vlož nový text.

**Každý další krok, 1 řádek:** „Ulož si to: označ text pod čarou od nadpisu „<první uložená část>“ po poslední řádek, zkopíruj ho a vlož na konec dokumentu „Můj byznys na jedné stránce“, místo části se stejným nadpisem.“ U kroku `prvnich-30-dni` začni řádkem „Stav“ a starý řádek „Stav“ smaž. Kroky `ai-a-prace` a `prehled` řádek uložení nemají.

**SK poprvé:** „Takto si túto časť plánu uložíš:“ 1. Označ text pod čiarou. Začni nadpisom „Můj start“ a skonči jeho posledným riadkom. 2. Skopíruj ho. Na počítači stlač Ctrl+C (na Macu Cmd+C). Na mobile podrž prst na označenom texte a ťukni na „Kopírovať“. 3. Vlož ho do dokumentu „Můj byznys na jedné stránce“. Dokument ešte nemáš? Do adresného riadka prehliadača napíš docs.new a stlač Enter. Dokument pomenuj „Můj byznys na jedné stránce“ a text vlož (na počítači Ctrl+V, na mobile podrž prst a ťukni na „Vložiť“). Dokument už máš? Zmaž v ňom starý riadok „Stav“ a staré časti s rovnakými nadpismi a na ich miesto vlož nový text.
**SK každý další krok:** „Ulož si to: označ text pod čiarou od nadpisu „<první uložená část>“ po posledný riadok, skopíruj ho a vlož na koniec dokumentu „Můj byznys na jedné stránce“, namiesto časti s rovnakým nadpisom.“

## Město
Když člověk napíše město nebo kraj (otázka 11), použij ho takhle. Firmy, místa i příklady ber odtud a z okolí, nikdy z jiného kraje. Bez města i kraje počítej s celou zemí. Hledej i ve městě a kraji (`vyzkum.md`, V1, V5 a V7), vše s odkazem a rokem.
- **Karty a Shrnutí:** kdo ve městě nebo kolem něj dělá podobnou věc a za kolik, v řádku Konkurence.
- **Kde najdu klienty a Firmy:** firmy a místa ve městě a okolí, místní akce pro podnikatele, krajská hospodářská komora, coworking (sdílená kancelář). Oslovení dál jen e-mailem a LinkedInem, cizí až po kurzu 03.
- **Moje firma a papíry:** nejbližší místo, kde živnost nebo s.r.o. založí: v ČR živnostenský úřad nebo Czech POINT, u s.r.o. notář, v SR okresný úrad (jednotné kontaktné miesto), s odkazem na jeho stránku.
- **Podpora:** jen kde opravdu je a se zdrojem: příspěvek Úřadu práce na začátek podnikání pro toho, kdo nepracuje, krajská kancelář CzechInvestu, v SR obdobné instituce, třeba Slovak Business Agency. Podmínky ber z `zalozeni-cz-sk.md` a ze stránky úřadu.
