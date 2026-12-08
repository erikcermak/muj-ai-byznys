# Rychlý plán

Platí, když `cast.py rezim` uložil „rychly“. Čti jen tenhle soubor, soubory z tabulky níž a na konci ty z části 6, ne `vyzkum.md`, `pdf.md` ani `lekce-*.md` kromě `lekce-spolecne.md`. Skripty ani `cisla.md` neotvírej, tvary jsou tady. Pravidla `SKILL.md` (i „Výzkum“), `styl.md` a `lekce-spolecne.md` platí dál.

## Postup
Po poslední odpovědi napiš slovo od slova jen tohle: „Mám od tebe všechno, co potřebuju. Teď ti připravím plán: 10 možností, jak s AI vydělávat, 3 obory a nabídky s cenou a obrázky. Zabere mi to asi 10 minut a na nic se už ptát nebudu. Ozvu se, až bude všechno hotové.“ · SK „Mám od teba všetko, čo potrebujem. Teraz ti pripravím plán: 10 možností, ako s AI zarábať, 3 odvetvia a ponuky s cenou a obrázkami. Zaberie mi to asi 10 minút a na nič sa už pýtať nebudem. Ozvem sa, keď bude všetko hotové.“

Pak `muj-start` ➜ v přemýšlení části 1 až 3 ➜ 1 vlna hledání (část 4) ➜ kroky níž. Každý krok jen ulož přes `cast.py krok` a jdi na další, do chatu ho nepiš, ani když to výpis chce. Hodiny týdně v „Můj start“ piš jen `6`, `2,5` nebo `2 hodiny denně`.

Piš jen, co je v šabloně. Ostatní dopíše skript.

| Krok | Čti | Píšeš |
|---|---|---|
| `muj-start` | `znacka-z-webu.md` | Můj start |
| `K01-P07` | `katalog-zpusobu.md`, `ceny-v-cesku.md` | 10 karet (část 2) |
| `rychly-nabidky` | `hormozi-nabidka.md`, `ceny-v-cesku.md`, `ceny-v-zahranici.md` | 3 nabídky, 3 ceny, místa (část 3) |
| `rychly-start` | `rychly.md` | plán v 1 větě, vstupy pro čísla, první úkoly (část 5) |

## 1. Priorita č. 1: tvoje odpovědi
V přemýšlení sepiš každou odpověď z rozhovoru jeho slovy a ke každé chybějící „Nevím ➜ počítám s …“ podle `otazky.md`. Každý způsob, obor i nabídka je jmenuje.

## 2. 10 způsobů (`K01-P07`)
1. **20 kandidátů.** Začni od kupce: kdo ze známých člověka nebo z jeho oboru dnes platí za něco, co AI udělá rychleji nebo levněji? Nápady: `katalog-zpusobu.md`, sloupec „Filtr“. 10 karet má aspoň 3 druhy kupců a 3 způsoby placení, 1 způsob nejvýš 6×. Když nechce prodávat firmám, hledej dražší věci pro lidi: workshop, lekci, členství, práci přes agenturu nebo platformu, nikdy 10 malých souborů.
2. Vyřaď, co jde proti „nechci“, co potřebuje publikum, které nemá, placenou reklamu nebo licenci, za co dnes nikdo neplatí, a ze 2 skoro stejných horší.
3. **6 bodů od 1 do 5,** u poptávky, výhody, učení a výdělku v závorce krátký důvod, který jmenuje jeho fakt z „Můj start“ jeho slovy, SK slovensky: poptávka (platí za to někdo dnes) · výhoda (zná kupce, má výsledky) · rychlost (5 = první peníze do 2 týdnů) · učení (5 = skoro nic nového) · výdělek (3 a víc jen, když cena × 5 klientů je aspoň čtvrtina cíle) · AI (kolik práce udělá). Nech 10 nejlepších.
4. **Skupinu píše skript** z Body: učení 4+ a výdělek 3+ ➜ Začni hned · učení 4+ a výdělek do 2 ➜ Malý přivýdělek · učení do 3 a výdělek 3+ ➜ Velký projekt · jinak Odložit. Bod nikdy neohni.
5. **Pořadí:** číslo 1 je hlavní způsob: nejlepší peníze, na které dosáhne, z první skupiny bodu 4, kterou má. Ostatní seřadí skript. Aspoň 1 je Začni hned, jinak řekni 1 větou proč.
6. Než uložíš: žádné 2 nemají stejné důvody a první 3 by kupec zaplatil tento měsíc.

**Šablona.** 10× tahle karta, celá nejvýš 1 400 znaků, a 1× konec:
```
#### 1. <název: co prodáváš a komu, do 36 znaků>
- **Body:** poptávka N (důvod), výhoda N (důvod), rychlost N, učení N (důvod), výdělek N (důvod), AI N
- **Co to je:** <8 až 15 slov, bez superlativů>
- **Pro koho:** <kdo přesně, do 8 slov>
- **Hlavní problém:** <10 až 22 slov, 1 věta: co přesně ho dnes trápí a co ho to stojí>
- **Oslovení:** „<3 krátké věty kupci, vykáš: otázka na jeho problém ➜ co mu s AI připravíš ➜ co tím získá>“
- **Co z toho má zákazník:**
  - ◦ <co přesně získá, 3 až 7 slov, ne „víc radosti“> · <1 věta proč> (2 řádky, aspoň 1 s číslem)
- **Ukázka hotové věci:** <druh> · <1 konkrétní věc>
- **Co udělá AI:** <1 věta>
- **Co uděláš ty:** <1 věta>
- **Jak ti zaplatí:** <co prodáš> · <kde to lidi uvidí> · <jak to koupí>
- **Za kolik to prodávají jiní:** <země>: „<název nabídky>“ <cena a za co>, <odkaz>, viděno <rok>
- **Kolik ti zaplatí 1 klient:** <1 ze 3 tvarů řádku z `ceny-v-cesku.md`, SK `ceny-na-slovensku.md`>
- **První peníze:** <do 1 měsíce | za 1 až 3 měsíce | za 3 až 6 měsíců | za víc než 6 měsíců> (odhad), protože <důvod do 10 slov>

### Jak budu vydělávat
- **Konkrétně:** <1 věta v 1. osobě: co komu udělám>
```
- Číslo 1 má navíc řádky **Čím to uděláš nejsnáz:** `Claude: <co v něm uděláš>`, **Druh výdělku:** `<firmy | lidé | platforma> · <služba měsíčně | zakázka 1× | produkt 1× | členství měsíčně> · <známí | můj obsah | tržiště | veřejné poptávky>` a **Barva produktu:** `#RRGGBB` podle produktu a kupců, ne tyrkysová ani modrá stránky (jediný kód barvy v plánu).
- Důvod v Body má nejvýš 6 slov, bez částky a názvu jiného AI nástroje než Claude. Učení a výhoda: <co už umíš>, <koho znáš>, nikdy body ani cíl. Body piš česky, i ve slovenském plánu, „První peníze“ a „Druh výdělku“ taky.
- „Oslovení“ zní jako živá řeč v 1. osobě, bez „Pro vás to znamená“. Každá karta začne jinou otázkou.
- „Za kolik to prodávají jiní“ srovná cenu za stejnou věc a platbu: u 1 až 3 ze stránky z části 4, u 4 až 10 `odhad, protože <důvod>` bez odkazu.

**Čísla raději podceň, nikdy 0:** v 1. měsíci 1 až 2 klienti, potom nejvýš 5 měsíčně. Zisk kupce, nejvýš 8 hodin týdně, 15 poptávek měsíčně a 25 %, spočítej v každé kartě z jeho práce (kolikrát týdně × kolik minut), peníze = hodiny týdně × cena hodiny × 4,3. Výdělek slib jen s číslem o výdělku, které má v plánu odkaz. Piš 1 číslo, rozmezí jen u ceny klienta. Tvoje ceny končí na 90 nebo jsou celé tisíce, cizí a výpočty nech přesně.

STYL, NE OBSAH – nekopíruj:
- Hlavní problém: „Květinářka odpovídá nevěstám až po zavírání a ony mezitím objednají jinde.“ Ne: „Nemá čas na marketing.“
- Oslovení: „Píšou vám nevěsty i po zavírání? Připravím vám s AI odpovědi s cenami vašich kytic. Ráno jen potvrdíte objednávky.“

## 3. Obory, nabídky, ceny a místa (`rychly-nabidky`)
**Obory** jsou 3 různí kupci podle hlavního způsobu, u prodeje lidem skupiny lidí se stejným trápením: A, kde člověk pracuje nebo zná lidi · B s drahou ruční prací, které AI skoro nikdo nenabízí · C, kde firem nebo zákazníků přibývá a platí z vlastní kapsy. Nad čarou ke každému 1 řádek proč.

**🏆 nabídka pro každý obor podle Hormoziho:** hodnota = vysněný výsledek × jistota, že přijde, ÷ (čekání × práce kupce). Má garanci podle `SKILL.md`, „Peníze“ a to, co kupec dělat nemusí.

**Cena z hodnoty:** cena za 1. rok je nejvýš 1/3 ztráty za rok. Hodnota částí je úspora kupce, ne tvoje hodiny: celkem víc než cena za 1. rok, nejvýš 10× a nejvýš jeho ztráta za rok.

**Tvar.** Štítky slovo od slova a tučně, obsah nikdy ze vzoru. Když platí lidé, „<kdo platí>“ je ten člověk, ne firma.
```
### 🏢 Obor A, <obor>
#### 🏆 A1 „<název, nejvýš 9 slov, bez „plán“, „systém“, „sprint“>“
> 💬 **Nabídka:** „<nejvýš 22 slov: komu, co, výsledek s číslem a lhůtou ve dnech, garance celou větou se slovesem>“
> 🔥 **Proč to kupující chce:** <problém (N z 10)>. Majiteli řekneš: „Přicházíte o …, protože …“
> 📦 **Co přesně <kdo platí> dostane:**
> ◦ **„<část>“:** <co uděláš a co tím odstraníš> (3 části)
> ◦ 🎁 **Bonus zdarma „<název>“:** <jakou obavu bere, kolik ušetří>
> ➡️ **Jak to přinese výsledek:** 1. … 2. … 3. …
> 📌 **Podmínka:** Počítá se <co je výsledek>. <jen co udělá kupec a do kdy>
> 🧯 **Když to nevyjde:** Garance „<název>“ začne dnem, kdy <kdo platí> dostane celou věc. <platby> <co uděláš zdarma>
> 🗣️ **Námitky:** „<námitka>“ Odpověď: „<…>“
> 🥇 **Proč vyhrála:** <1 věta>

### 💰 A
- **Proč se hodí:** <1 fakt z jeho odpovědí>
- **Jak ti zaplatí:** <způsob a proč>
- **Za kolik to prodávají jiní:** <ceny z části 4 i s nastavením, jinak „odhad, protože …“>
- **Kolik <kdo platí> problém stojí:** <výpočet na 1 řádku, za měsíc i rok, odhad>
- **Části:**
  - „<část slovo od slova>“ N Kč (odhad: N hodin × N Kč za hodinu kupce) (3 řádky)
  - 🎁 „<bonus>“ N Kč (odhad: N hodin × N Kč za hodinu kupce)
- **Cena:** <1 tvar níž>
- **Hodiny na 1 klienta:** nastavení N, měsíčně M, odhad, protože <důvod>
- **Omezení:** <pravdivý počet, nikdy datum ani „žádné“>
- **Hotová věc:** <formát z karty 1> · <název>
- **Dárek:** <formát> · <název>
```
- Stejně B a C, každý obor má **jen 1 nabídku**.
- „Cena“ je 1 cena a nic za ní, tvar podle práce a pásmo z tabulky cen: `N Kč jednorázově za nastavení a M Kč měsíčně za údržbu`, `N Kč měsíčně`, `N Kč jednorázově` nebo `N Kč za kus`, i v €. Pozdější změnu ceny napiš jen do 💰 „Tvoje cena“, zbytek přepočítá skript.
- Dárek má formát jako „Ukázka hotové věci“. „Hodiny na 1 klienta“: práce do výsledku i s garancí, u zakázky 1 číslo, u produktu na 1 kus. Omezení služby podle nich opraví skript.
- Za C dej ke každému oboru 3 až 6 míst, kde jeho kupci jsou, v jeho městě, jinak v zemi. Každý obor má aspoň 1 sociální síť s tím, co přesně zadat do hledání („…“ nebo #značka), a 1 portal, adresar nebo trziste; 1 místo není ve všech 3 oborech. Když tam kupci nejsou, napiš „sociální sítě vynechávám, protože …“ nebo „portály vynechávám, protože …“. Jistý název nebo název a odkaz z části 4, jinak druh místa. Skool nikdy. „Co tam uděláš“ je příprava, oslovit cizí se naučí v komunitě.
```
### Kde najdu zákazníky
#### Obor A, <obor>
- **<Název místa>** (<instagram | linkedin | facebook | tiktok | youtube | portal | adresar | trziste | skupina | web | akce>): <proč tam kupci jsou> · <co tam uděláš>
```

## 4. Hledání: 1 vlna
S 10 způsoby a 3 nabídkami v přemýšlení spusť naráz asi 6 hledání: ceny prvních 3 způsobů a hlavní nabídky na trhu kupce, které tabulka nemá, a místa, kde se scházejí kupci hlavního oboru. Pak naráz otevři asi 4 stránky s cenou přes `stranka.py --najdi --trh <cz|sk>`, ber jen větu s cenou. Co napoprvé nevyjde, i „BEZ SÍTĚ“ nebo vypnutý web, znovu nehledej ani nezkoušej Náhradní cesty: dej službu z tabulky, jinak odhad.

## 5. Poslední krok (`rychly-start`)
Skript z něj napíše „Čísla mého byznysu“, „Prvních 30 dní“ a „Můj plán na 1 pohled“ z nabídky A.
```
- **Plán v 1 větě:** <co, komu, s jakou nabídkou a cenou, bez data a bez nové částky>
- **Lidé na startu:** <kolik lidí z oboru A zná>, odhad, protože <důvod>
- **Noví lidé za měsíc:** <N>, odhad, protože <důvod>
- **1 platba z:** <N> lidí, odhad, protože <důvod>
- **Týden 1, od <data> do <data>:**
  - <den, čas a co uděláš>. Hotovo, když <…>. (1 až 2 úkoly)
```
Cesta „můj obsah“ má navíc **Kusy obsahu týdně:** <N>. Jiný placený nástroj než Claude Pro dej, jen když ho jmenoval: **Výdaje měsíčně:** <součet a co v něm je>.

## 6. Konec (místo `konec-planu.md`)
Po kroku `rychly-start` beze slova a bez otázky, vše v popředí:
1. `python3 "<složka skillu>/scripts/obrazky.py" --z-planu "<plán>" --rychly`. „✍“ nebo chybu oprav podle výpisu nejvýš 1×. Pak `python3 "<složka skillu>/scripts/obrazky_moznosti.py" "<plán>" --texty`, vyplň ✍ podle `texty-obrazku.md`, část 5, a spusť znovu, nejvýš 2 opravy.
2. **Fotky**, vždy (Bash `timeout` 600000): `python3 "<složka skillu>/scripts/obrazky.py" "<složka plánu>/muj-ai-byznys-obrazky" --kresli gpt --max-usd 2`, vezme i fotky 10 možností a produktů. Jeho řádek „Fotky…“ dá krok 4 do bloku slovo od slova, i po chybě; jinak o fotkách nic nepiš.
3. `python3 "<složka skillu>/scripts/report.py" kratce "<plán>" --obrazky "<složka plánu>/muj-ai-byznys-obrazky" --out "<složka plánu>/muj-ai-byznys-prehled" --hledani "<složka plánu>/zdroje-z-hledani.md"`. Exit 1 a 3 oprav jako v `konec-planu.md`, krok 3, nejvýš 2×. Chybí-li část stránky, ulož znovu krok z výpisu. Bez stránky přidej na konec: „Krátká stránka tentokrát nevznikla, celý plán máš v souboru Celý plán.md. Když napíšeš „stránka“, zkusím ji udělat znovu.“
4. `python3 "<složka skillu>/scripts/kontrola/cast.py" vystupy "<plán>"`
5. Do chatu 3 až 5 řádků: možnost 1, hlavní 🏆 nabídka s cenou a kde začneš (1. krok plánu). Pod ně věty ze `zpravy.md`. Nic jiného.

## 7. Bez spouštění kódu
Pošli plán do chatu podle částí 1 až 5 a pod něj závěrečné věty bez řádku o složce.
