# Styly obrázků z generátoru (jen v Claude Code)

Každý obrázek z generátoru má vypadat jako ukázka od špičkového UX/UI designéra a produktového fotografa. Proto ukázka v `brief.json` (`obrazky-claude-code.md`, část 2) dostane `look`: hotový layout s kompozicí, kamerou, světlem a typografií. `scene` pak jen řekne, co v něm je (téma obálky, fotka podniku, co je na obrazovce), anglicky, 1 až 2 věty. Look sám kreslí rám, pozadí a světlo, tak je do `scene` nepiš.

## 1. Který look k čemu
| Produkt | Look | `ratio` | Co dát do `areas` |
|---|---|---|---|
| e-book, průvodce, playbook | `kniha-obalka` | 16:9, 3:2 | nadpis, podnadpis, název na obálce, části balíčku |
| balíček více dokumentů | `kniha-balicek` | 16:9, 3:2 | název každého dokumentu + 1 řádek pod ním |
| ukázka stránek uvnitř | `kniha-stranky` | 16:9, 3:2 | nadpis, nadpis každé stránky, popisek pod ní |
| tištěná kniha, katalog, report | `kniha-otevrena` | 4:3, 3:2, 1:1 | název na obálce, obsah 3 až 5 bodů, nadpis stránky |
| pracovní sešit, checklist | `kniha-na-stole` | 4:3, 4:5, 1:1 | název, podnadpis |
| web, landing page | `web-hero-foto`, `web-split`, `web-bold` | 16:9, 3:2 | menu 3 až 4 slova, nadpis, 1 věta, 2 tlačítka |
| web nebo aplikace na monitoru | `web-monitor` | 4:3, 1:1 | texty obrazovky |
| aplikace, CRM, přehled čísel | `app-svetly`, `app-tmavy` | 16:9, 3:2, 4:3 | názvy karet a čísla jen z plánu |
| obraz, plakát, fotka na zeď | `obraz-svetly` | 4:3, 3:2 | nic, nebo 1 štítek |
| | `obraz-obyvak` | 4:5, 3:4 | |
| | `obraz-detail` | 1:1, 4:5 | |
| chatbot, AI asistent v mobilu | `chat-mobil` | 2:3, 9:16, 4:5 | název, bubliny, výsledná karta |
| chat na webu | `chat-okno` | 4:3, 1:1 | bubliny, pole pro zprávu |
| AI nástroj, agent (web) | `agent-landing` | 4:3, 16:9 | menu, nadpis ve 2 řádcích, 1 věta, text v poli |
| AI nástroj, agent (aplikace) | `agent-pracovna` | 16:9, 3:2 | menu, nadpis, kroky, 4 rychlé akce |
| balíček a cena | `balicek-karta` | 4:5, 1:1 | nic, skript ho složí z `offer` |
| balíček s fotkou | `balicek-foto` | 4:5 | nic, skript ho složí z `offer` |
| hero webu na notebooku | `web-notebook` | 16:9, 3:2 | menu, nadpis, 1 věta, tlačítko |
| hero webu na mobilu | `web-mobil` | 4:5, 3:4, 9:16 | `screen_from` `web-notebook` |
| fotka do hero `web.html` (na přání) | `foto-hero` | 16:9, 3:2 | nic, nadpis dá web |
| 1 část nabídky | `nabidka-cast` | 3:2, 16:9, 4:5 | název části doslova, nejvýš 12 slov, `kind` part s `item` |
| příspěvky na sociální sítě (profil) | `prispevky-mrizka` | 4:5, 9:16 | název profilu, 1 řádek bio, nadpisy dlaždic |
| 1 hotový příspěvek v mobilu | `prispevek-mobil` | 4:5, 9:16 | název účtu, nadpis příspěvku, 1 řádek popisku |
| reklama do příspěvků | `reklama-feed` | 4:5, 1:1 | nadpis s 1 až 2 zvýrazněnými slovy, 2 až 3 řádky přínosu, štítek, tlačítko, nejvýš 24 slov mimo obrazovku |
| reklama do Story a Reels | `reklama-pribeh` | 9:16 | jen nadpis a štítek, tlačítko přidá aplikace, nejvýš 14 slov mimo obrazovku |
| karta kolotoče | `karusel-slide` | 4:5, 1:1 | 1 myšlenka na kartu, nejvýš 16 slov mimo obrazovku |

- Look jen z tabulky a `ratio` jen z jeho řádku, jinak skript brief vrátí.
- Služba bez obrazovky (úklid, oprava, kurz naživo): `look` vynech a napiš celou `scene` jako dřív.
- Looky jsou pevné: reklama (`ad`) má `reklama-feed` nebo `reklama-pribeh`, příspěvek (`post`) `karusel-slide` a balíček (`package`) `balicek-karta` nebo `balicek-foto`, jinak skript brief vrátí.

## 2. Sada pro každý plán
- Pro každou nabídku je výchozích 8 obrázků podle `ukazky.md`, část 9. První 2 jsou ukázka hotové věci pro zákazníka (`ukazky.md`, část 2), look podle `product` v `brief.json`:

| `product` | Looky ukázky |
|---|---|
| `web` | `web-notebook`, `web-mobil` |
| `report` | `kniha-stranky`, `kniha-otevrena`, `kniha-obalka`, `kniha-balicek`, `kniha-na-stole` |
| `posts` | `prispevky-mrizka`, `prispevek-mobil` |
| `chat` | `chat-mobil`, `chat-okno` |
| `agent` | `agent-landing`, `agent-pracovna`, `chat-mobil` |
| `app` | `app-svetly`, `app-tmavy`, `web-monitor` |
| `obraz` | `obraz-obyvak`, `obraz-svetly`, `obraz-detail` |
| `video` | looky z `products.video` v `scripts/obrazky-looky-2.json`: náhled videa, přehrávač, stránka kanálu |

- Reklama, příspěvek a část ukážou hotovou věc jako ukázka (`ukazky.md`, část 2). Se zařízením ve `scene` mají na obrazovce řádky ukázky produktu, nebo vlastní `screen` (`obrazky-claude-code.md`, část 2).
- 2 reklamy do příspěvků jsou 2 různé varianty: jiný úhel, jiný nadpis, jiná fotka. Nadpis řekne, co to je a pro koho, a nese cenu nebo garanci.
- Reklama je `kind` ad s `platform_copy` (primary_text, headline, cta „Další informace“). Galerie ji sama ukáže v příspěvku na Facebooku a Instagramu, ve Story a v Reels, se štítkem AI. Rámeček aplikace do `scene` nepiš.
- Na obrázku nejsou ikony ani loga platforem, jen malé fajfky u vypsaných řádků. Logo z vlastního webu člověka (`znacka-z-webu.md`) dá skript do místa pro avatar nebo logo v každém obrázku, sám ho nepiš. Každý štítek a tlačítko má svůj text v `areas`, jinak je to prostý tvar.

## 3. Víc návrhů
- Jen na přání ukaž hlavní produkt ve 2 ukázkách s různým lookem, třeba `kniha-obalka` a `kniha-stranky`, nebo `web-hero-foto` a `web-split`. Člověk si vybere, co se mu líbí.
- Barvy, písmo a komponenty bere look ze `style`, ve `scene` je neměň. K jemnému světlému směru se hodí světlé looky (`app-svetly`, `agent-pracovna`, `web-split`).

## 4. Inspirace od člověka
- Pošle-li člověk obrázek, který se mu líbí, ulož ho vedle `brief.json` a k ukázce dej `"inspiration": "inspirace-1.jpg"`. Generátor z něj vezme kompozici, světlo a rozvržení, ne texty, loga ani fotky. Stojí to asi o 0,05 USD víc.
- Obrázky z webu jako inspiraci sám nestahuj, jsou to cizí díla.
- Krok GIFu, který navazuje na 1. krok, inspiraci nebere, kreslí se podle 1. kroku.

## 5. Chat v pohybu (GIF)
U `chat-mobil` udělej `kroky` ze 3 ukázek se stejnou `scene`, `ratio` i `look`:
1. pozdrav bota s „AI“ a první zpráva zákazníka,
2. totéž + odpověď bota,
3. totéž + výsledná karta (termín, souhrn, cena pro kupujícího).
Každý další krok má všechny bubliny předchozího slovo od slova. Bubliny tak v GIFu naskakují jedna po druhé.

## 6. Texty v looku
- Všechna slova a čísla na obrázku jsou v `areas`, čísla jen z plánu. `scene` říká jen, co na obrázku je, texty a čísla mimo `areas` hlídá skript.
- Ukázka ukazuje hotový stav. Výsledek bez čísla v plánu ukaž větou (třeba „Tuhle splátku zvládnete“), grafem nebo fajfkou.
- `role` piš anglicky podle místa v looku: `headline`, `line`, `subtitle`, `badge`, `button`, `nav item`, `bubble`, `cover title`, `card title`, `caption under page 1`.
- U `kniha-*` je dlouhý text na stránkách drobný a nečitelný, čitelné jsou jen texty z `areas`.
