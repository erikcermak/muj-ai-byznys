# Hluboký výzkum: 8 kroků a co se opravdu prodává

Část 1 platí pro každý blok V0 až V8. Část 2 je blok V0: kdo už podobnou věcí opravdu vydělává. Co je důkaz ceny, firmy a citace, říká `vyzkum.md`.

## Cíl

Člověk do plánu dá měsíce života. Proto čti a přemýšlej tak důkladně, jako bys do toho dával vlastní úspory. Rychlá odpověď z 5 stránek je tu chyba, i když zní dobře. Hledání mají ale strop asi 60 na plán (`vyzkum.md`), proto každé musí přinést nové stránky.

# Část 1: 8 kroků každého bloku

Kroky jdou po sobě a každý stojí na tom, co přinesl předchozí. Kroky 1, 2, 5, 6 a 7 se dějí v přemýšlení a člověku se nepíšou.

1. **Zadání.** Sepiš všechna fakta o člověku, která blok mění: co umí, co dokázal, koho zná, kdo ho sleduje, jazyk, trh, hodiny, peníze, technika, co nechce. Z nich napiš 3 až 5 otázek, na které musí blok odpovědět, a u každé, jaký údaj by ji rozhodl.
2. **Slova.** Napiš tolik hledání, kolik bloku dává podíl ve `vyzkum.md`, žádná 2 stejná jen s jiným pořadím slov. Pokryj co nejvíc ze 6 směrů:
   - jazyk trhu, potom angličtina, potom ještě 1 jazyk (slovensky, německy, polsky)
   - slova kupujícího (čím si stěžuje, co chce mít hotové)
   - slova prodejce (název produktu, balíček, ceník)
   - typ stránky (tržiště, recenze, případová studie, výsledky firmy, rozhovor)
   - užší skupina a širší skupina, než kterou má člověk
   - opak: „nefunguje“, „zklamání“, „vrácení peněz“, „quit“, „failed“, „refund“
3. **1. vlna.** Pošli asi polovinu hledání bloku najednou v 1 kroku, ne po jednom.
4. **Stránky.** Z výsledků vyber nejmíň 10 stránek z aspoň 6 různých webů a otevři je najednou po 5 až 8. Výpis hledání není důkaz. Stránku, která se neotevře, nahraď jinou s týmž údajem, ne svou pamětí.
5. **Zápis.** Každý fakt, který bereš (kdo, co přesně prodává, komu, za kolik, jaký důkaz, rok, odkaz), najdi na stránce přes `stranka.py --najdi` (`vyzkum.md`, „Jak důkaz zapsat“). Řádek do `evidence.jsonl` zapíše skript sám. Co stránka neříká, nech prázdné. 2 stránky, které si odporují, polož vedle sebe a rozhodni, které věřit a proč.
6. **Díry a 2. vlna.** Projdi otázky z kroku 1: která nemá odpověď ze 2 nezávislých webů? Z otevřených stránek vyber nová slova, jména produktů a tržišť, která neznáš z kroku 2. Pošli zbytek hledání bloku najednou a otevři aspoň 5 dalších stránek. Co chybí potom, doplň podle Náhradních cest ve `vyzkum.md`.
7. **Protiútok.** Vezmi svůj nejlepší závěr a zkus ho vyvrátit: co by muselo platit, aby byl špatně? Je důkaz z jiného trhu, starý, od prodejce, nebo od někoho se 100× větším publikem? Pošli aspoň 1 hledání proti němu. Když závěr padne, vrať se ke kroku 2.
8. **Závěr.** Co z toho plyne právě pro tohoto člověka: 1 doporučení, 2 důvody s odkazem, 1 slabina. Pak teprve piš karty.

U V6, V7, náhradního kandidáta a 1. vlny zbylých 2 oborů stačí kroky 1 až 5 a v kroku 4 aspoň 3 stránky. U V8 a hlavního oboru se kroky 6 a 7 nikdy nevynechávají.

# Část 2: Blok V0, co se opravdu prodává

Hledáš lidi a malé firmy v podobné situaci, kteří podobnou věc opravdu prodali, a důkaz, že ji někdo koupil. Cena sama důkaz není: vystavit ceník umí každý.

## Kdy

| Kolo | Kdy | Otázka | Nejmenší důkaz |
|---|---|---|---|
| **1. šířka** | hned po otázkách a větě před výzkumem (`zpravy.md`), před krokem `K01-P07` | Co v jeho situaci lidé prodávají a co se z toho kupuje? | 10 zjištění, aspoň 5 různých typů věcí, aspoň 7 s důkazem A nebo B, aspoň 3 z ČR nebo SR, nebo 1 věta, co tam chybí |
| **2. hloubka** | u kroku `K01-P07` pro 3 nejlepší způsoby a před krokem `K01-P12+P14` pro obory; s vloženým dokumentem hned po kontrole částí | Kdo přesně tuhle věc prodává podobným lidem a čím se liší ti, kterým se to daří? | 8 zjištění téže věci, aspoň 5 s důkazem A nebo B, 3 nejúspěšnější rozebrané, 1 zjištění neúspěchu nebo stížnosti kupujících |

Aspoň polovina zjištění je o prodeji toho, co chce nebo umí člověk. Druhá polovina jsou příbuzné věci, které by ho samy nenapadly.

## Z čeho poskládat hledání

- **Věc:** u lidí šablona, plánovač, e-book, minikurz, kurz, výzva, členství, komunita, aplikace, kalkulačka, předplatné obsahu, tisk na objednávku, živý program. U firem balíček služby, správa, audit, nástroj, školení, hotové řešení pro 1 obor.
- **Člověk:** jeho řemeslo, obor, publikum, životní situace kupujícího.
- **Důkaz:** „sales“, „customers“, „students“, „members“, „reviews“, „bestseller“, „MRR“, „revenue“, „case study“, „how I sold“, „prodáno“, „hodnocení“, „recenze“, „absolventů“, „členů“, „vydělává“, „tržby“, „případová studie“.
- Příklad tvaru: „[věc] for [kupující] reviews“, „[věc] pro [kupující] prodáno“, „how I sold [věc] to [kupující]“, „[řemeslo] online business revenue“, „best selling [věc] [kupující] [rok]“.

## Kde bývá vidět počet kupujících

| Co | Kde hledat | Co tam čteš |
|---|---|---|
| Digitální produkt | stránka produktu na Gumroad, Payhip, Whop, Stan | hodnocení, počet prodejů, cena |
| Komunita a členství | „about“ stránka skupiny na Skool | členové a cena měsíčně |
| Aplikace | App Store, Shopify App Store, AppSumo | počet hodnocení, cena |
| Malý software s tržbami | TrustMRR, Microns, Acquire | tržby z platební brány nebo z prodeje firmy |
| Příběhy zakladatelů | Starter Story, rozhovory v médiích, podcasty s přepisem | co, komu, za kolik a jak začali |
| Český a slovenský produkt | Slevomat, Zľavomat, Startovač, vlastní web s recenzemi | „zakoupilo“, vybraná částka, počet přispěvatelů |
| Služba pro firmy | Clutch, případové studie na webu prodejce, reference se jménem firmy | recenze, jména klientů, výsledek |
| Česká nebo slovenská firma | Finstat, kurzy.cz (rejstřík firem), stránka firmy | tržby za poslední známý rok |

Etsy, Udemy, Fiverr, Upwork, Patreon, Kickstarter, Flippa, Indie Hackers a Superprof se obvykle neotevřou: stejný produkt hledej na webu prodejce nebo v rozhovoru. Reddit a fóra zkus, a když se neotevřou, vezmi recenze programů oboru (G2, Capterra). Najdi konkrétní stránku produktu, titulní strana tržiště nic nedokládá.

## Stupně důkazu

| Stupeň | Co to je | Jak to napíšeš |
|---|---|---|
| **A** | počítadlo, které nepíše prodejce: prodané kusy, hodnocení nebo stažení na tržišti, členové placené skupiny, tržby z platební brány, rejstříku nebo tržiště firem | „412 hodnocení“, „tržby 2,1 mil. Kč za 2025 podle Finstat“ |
| **B** | rozhovor v médiu, případová studie se jménem klienta, nebo počet zákazníků, který prodejce sám uvádí | „podle prodejce 1 200 absolventů“, „řekl v rozhovoru pro …“ |
| **C** | jen cena nebo jen nabídka | „prodej nedoložen“ |

- Částku, kterou někdo vydělal, smíš napsat jen se stupněm A nebo B, s odkazem a rokem, a vždy s tím, kdo ji uvádí. Tržby nikdy nepočítej násobením ceny a počtu a nikdy z nich nedělej odhad, kolik vydělá tenhle člověk.
- Stažení a členové zdarma nejsou kupující. Hodnocení bývá míň než kupujících, proto napiš jen počet hodnocení.
- U každého napiš, čím měl prodejce víc než tenhle člověk (publikum, roky, kapitál, angličtina). Kdo má 100× větší publikum, je vzor produktu, ne vzor výsledku.
- Prodejce výdělkových kurzů („vydělej 10 000 $ s AI“) se nepočítá, vydělává na prodeji snu.
- Soukromá jména nepiš, jen značku nebo název produktu. Když je jméno v odkazu, vezmi jiné zjištění.

## Co z kola 1 vezmeš

Tohle projdi v přemýšlení. Tabulku ani tyhle body do zprávy nepiš.

**Co z toho plyne:** 3 věty: co se v jeho situaci kupuje nejvíc, v jaké ceně a co se naopak nekupuje.
**Tabulka „Co se opravdu prodává“:** 10 řádků, sloupce: co to je · komu · cena · důkaz prodeje a stupeň · v čem je podobný tobě a co měl navíc · odkaz a rok.
**Vzorec:** co mají ty s důkazem A společného (výsledek, forma, kupující, cena) a čím se liší od těch bez důkazu.
**Mezery na trhu:** 2 věci, které se prodávají jinde a v ČR nebo SR je nikdo nebo skoro nikdo nenabízí. U každé 1 věta, jestli je to příležitost, nebo znamení, že to tu lidé nekupují, a podle čeho.

Každá z karet 1 až 3 v 10 způsobech pak v „Kdo to už dělá“ uvede 2 zjištění odsud i s důkazem, karty 4 až 10 aspoň 1. „Prodej nedoložen“ piš až po Náhradních cestách ve `vyzkum.md`. Způsob s důkazem A posuň při shodě výš.

## Co z kola 2 vezmeš

Kolo 2 taky projdi jen v přemýšlení.

**Tabulka** 8 zjištění téže věci, stejné sloupce.
**3 vzory:** u každého 4 řádky: co přesně dostane kupující (části, délka, forma) · jak vznikl první prodej, když to zdroj říká, jinak řádek vynech · co kupující chválí nebo na co si stěžují · co z toho převezmeš a co uděláš jinak.
**Nepřebírej:** 1 neúspěch nebo stížnost a co z ní plyne.
**Tvoje věc:** 1 konkrétní produkt nebo služba s názvem. Pro koho, co v ní bude (3 až 5 částí), forma, cenové pásmo podle zjištění, 2 důvody s odkazem a 1 slabina. K ní 2 menší varianty na později.
Pak řádky „Konkrétně“ a „Za kolik to prodávají jiní“ v části „Jak budu vydělávat“ odpovídají tomu, co se prodává. „Na později“ jsou 2 varianty.
Nabídka, cena a první dny berou z těchto vzorů části, formu a cenové pásmo.

## Kdy je hotovo

- Kroky 1 až 8 proběhly, hledání šla v dávkách, ne po jednom.
- Tabulka má předepsaný počet zjištění a každé má odkaz na otevřenou stránku. Co chybí, má řádek podle Náhradních cest ve `vyzkum.md`.
- Aspoň 2 zjištění jsou menší prodejci, ne velké firmy.
- Žádné tržby nejsou spočítané z ceny a počtu. U každé částky je, kdo ji uvádí.
- Doporučení stojí na faktu o člověku a na zjištění, ne na dojmu.
