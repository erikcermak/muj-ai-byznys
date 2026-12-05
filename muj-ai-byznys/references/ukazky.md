# Ukázky produktu, balíček, reklamy a příspěvky

Tento soubor říká, co ukázat a jaká slova na ukázce budou. Platí pro ukázky nakreslené podle `design.md` i pro obrázky z generátoru (`obrazky-claude-code.md`). Jak to nakreslit, říká `design.md`.

## 1. Kdo se dívá
Každá ukázka má 1 diváka:
- **Zákazník** (`zakaznik`) produkt používá. U služby pro firmu jsou to její zákazníci, třeba host, který píše chatbotovi restaurace. U produktu pro lidi je to ten, kdo ho čte, sleduje, pověsí na zeď nebo používá.
- **Kupující** (`kupujici`) se rozhoduje a platí. U služby je to majitel firmy, u produktu pro lidi zákazník před koupí.

Ukázka pro zákazníka ukazuje jen produkt v akci, bez ceny a nabídky, protože zákazník firmy nic nekupuje. Balíček, reklamy a příspěvky jsou pro kupujícího a nesou nabídku: výsledek, garanci, bonus, cenu a omezení.

## 2. Co ukázat
Každá ukázka je 1 chvíle, kdy se divák s produktem potká. Produkt je hotová věc, kterou nabídka prodává (v plánu řádek „Hotová věc“), a ukázka ji ukáže tak, jak ji divák opravdu uvidí: video jako náhled nebo přehrávač, dokument jako obálku nebo stránky, službu jako to, co klient dostane (chat na webu, ranní přehled, fotku hotové práce). Obrazovku ukaž jen u věci, kterou divák vidí na obrazovce, a vždy jen 1 obrazovku. Vyber chvíle, které by profesionální UX/UI designér dal do prezentace právě tohoto produktu, podle oboru a 🏆 nabídky. Žádné 2 ukázky neukazují stejnou chvíli. Tohle jsou vymyšlené příklady, ne pevný seznam:
- chatbot pro restaurace ➜ okno chatu na webu restaurace v mobilu · mobil na stole u večeře s hotovou rezervací · e-mail majiteli „Nová rezervace“
- e-book pro rodiče malých dětí ➜ obálka na kuchyňském stole s hrnkem · čtení v mobilu v tramvaji · vytištěný seznam na lednici
- obraz na zeď ➜ obraz v rámu nad pohovkou v obýváku · detail plátna a rámu · obraz zabalený jako dárek
- automatizace pro účetní kancelář ➜ ranní souhrn pro majitele s ušetřenými hodinami · kroky automatizace za sebou · stav před a po
- hlasový asistent pro servis ➜ hovor v mobilu · přepis hovoru se zapsaným termínem
- videokurz ➜ lekce v přehrávači na notebooku · seznam lekcí v mobilu
- videa na kanálu ➜ náhled videa s velkým nadpisem · video v přehrávači v mobilu · stránka kanálu s řadou náhledů
- web ➜ notebook a mobil s celou stránkou · web otevřený v prostředí oboru

Produkt, který mluví nebo jedná (chatbot, agent, hlasový asistent, automatizace), dostane animovanou ukázku (část 4).

## 3. Odkud jsou slova a čísla
Každé slovo a číslo je z plánu, nebo běžný údaj ze všedního dne: čas, den, datum, počet osob, název služby nebo jídla. Na ukázce je skutečný a celý text, žádné šedé čáry ani „lorem ipsum“ místo něj.

| Na ukázce | Z plánu |
|---|---|
| nadpis, háček reklamy (první věta, která čtenáře zastaví) | 🏆 věta nabídky a 🎯 Výsledek |
| části a jejich hodnoty | 📦 Části a tabulka „Balíček a cena“ |
| bonus | 🎁 Bonus |
| garance | 🛡️ Garance i s podmínkou (`texty-obrazku.md`, část 2) |
| omezení | ⏳ Omezení |
| cena | 💰 Tvoje cena |
| výzva a dárek | 🧲 Dárek k prvnímu oslovení |
| rozhovor zákazníka s produktem | problém číslo 1 z „Moji klienti“ a to, co dělají části |
| název | v plánu název 🏆 nabídky, po plánu název firmy z otázky 0, jinak doporučený |

- Částky opiš přesně tak, jak stojí v ceníku, i s mezerami a měnou. Jinou částku, slevu, „od“ ani rozpětí nepiš, protože kupující by pak čekal jinou cenu, než uslyší.
- Když plán garanci nemá, řádek s garancí vynech.
- Potvrzení a připomínky v ukázce chodí e-mailem. SMS, WhatsApp ani Messenger nikde, protože plán počítá jen s e-mailem.
- Jména lidí, hvězdičky, recenze, reference, počty klientů ani „nejlepší“ na ukázku nepatří, protože by to byly vymyšlené důkazy. Místo jména ukaž čas a počet osob („pá 19:00 · 4 osoby“). Skutečné značky ani loga cizích firem a sociálních sítí ne. Vymyšlený název má jen produkt nebo firma člověka, firmu klienta pojmenuj oborem („Restaurace“).
- Uvozovky „…“, žádné pomlčky. V textu pro kupujícího buď jen vykání, nebo jen tykání. Bot i texty mluví bez rodu („Pomůžu vám“, ne „Rád vám pomůžu“).

## 4. Animovaná ukázka
Je pro produkt, který mluví nebo jedná. Ukazuje ho v akci tak, jak ho uvidí zákazník.
- **Chatbot nebo agent:** rozhovor 4 až 6 zpráv. Zákazník se ptá na svůj problém číslo 1. Bot v 1. zprávě řekne, že je AI, nabídne 2 až 3 konkrétní možnosti (časy, termíny, služby z plánu), zákazník si 1 vybere a bot ji potvrdí a napíše, že potvrzení přijde e-mailem. Nahoře název a „AI asistent · online“, dole 2 až 3 tlačítka rychlé volby a pole „Napište zprávu…“.
- **Hlasový asistent:** obrazovka hovoru se zvukovou vlnou, přepis přibývá po řádcích, na konci karta se zapsaným termínem.
- **Automatizace:** kroky se rozsvítí jeden po druhém, na konci oznámení „Hotovo“ s tím, co majitel nemusel udělat.
- Jak se to hýbe, říká `design.md`, část 9: jen CSS, bez JavaScriptu.
- Na claude.ai ji pošli jako HTML artefakt. V Claude Code ji navíc ulož do souboru a cestu dej do briefu jako `demo_html` (`obrazky-claude-code.md`).

## 5. Balíček
Hodnotu 🏆 balíčku ukaž jako 1 čistý, jasný a profesionální obrázek pro kupujícího, který jde číst i na mobilu. Kde stojí a jaká fakta nese, říká `vzory-plan.md`, „Balíček a cena“. O počtu karet, barvách a náladě rozhodni podle téhle nabídky, oboru a klientů. Vymyšlené příklady:
- pekárna, web s objednávkami: teplé světlé barvy, 3 karty částí, bez měsíční části
- advokátní kancelář, AI asistent: tmavě modrá a bílá, střídmé písmo, karta nastavení a pod ní „A k tomu každý měsíc“ (SK „A k tomu každý mesiac“) se správou
- e-book pro rodiče malých dětí: pastelové barvy, obálky částí vedle sebe a cena pod nimi

## 6. Reklamy
Reklamy na Facebook a Instagram jsou ukázka pro kupujícího, jak může nabídka vypadat. Do kroků plánu placenou reklamu nepřidávej, cesty ke klientům zůstávají ty z „Kde najdu klienty“.
- **Do příspěvků, 4 : 5:** produkt v akci jako v části 2, nahoře háček nejvýš 6 slov, dole 1 řádek s garancí nebo omezením.
- **Do příběhů, 9 : 16:** totéž na výšku, bez tlačítka. Text dej jen do prostředních 60 % výšky: horních 15 % zabere název účtu, dolních 25 % tlačítko.
- **Kolotoč** (jen na přání), **3 až 5 karet 4 : 5:** každá karta ukazuje 1 krok: problém ➜ co produkt udělá ➜ části a bonus ➜ garance a omezení ➜ cena a výzva.
- **Text k reklamě:** text nad obrázkem, nadpis pod obrázkem nejvýš 40 znaků a tlačítko „Další informace“ (SK „Ďalšie informácie“) podle `texty-obrazku.md`. Výzva vede na web nebo e-mail.
- Text každé reklamy i příspěvku končí větou „Ilustrace vytvořená AI.“ (SK „Ilustrácia vytvorená AI.“), protože obrázek udělala AI a lidé to mají poznat.
- Rámeček je neutrální: avatar s 1. písmenem názvu (v galerii Claude Code logo z webu), název firmy a „Sponzorováno“ (SK „Sponzorované“), žádná loga sítí.

## 7. Příspěvky
Příspěvky jsou na vlastní profil člověka: 2 s celou nabídkou a cenou (karta balíčku a balíček s fotkou) a 1 promo. Když nabídka v plánu má řádek „Dárek“, promo ukazuje ten dárek se slovem „zdarma“, nikdy „0 Kč“. Každý má 1 obrázek 4 : 5 a text: háček, 1 užitečná věc pro kupujícího, nabídka s garancí a omezením a výzva. Každý má jiné téma, třeba problém a jak ho produkt vyřeší, co je v balíčku, jak to funguje krok za krokem. Když „Prvních 30 dní“ má plán příspěvků, témata ber z něj. Výsledky klientů ani čísla, která plán nemá, nepiš.

## 8. Kontrola před odesláním
- [ ] Každá ukázka má 1 diváka a 1 chvíli, žádná se neopakuje.
- [ ] Ukázky pro zákazníka jsou bez ceny, balíček, reklamy a příspěvky nesou nabídku z plánu.
- [ ] Každá částka je z ceníku znak po znaku, garance i s podmínkou z plánu.
- [ ] Bot v 1. zprávě řekne, že je AI. Potvrzení chodí e-mailem.
- [ ] Na ukázce je celý skutečný text, žádné jméno člověka, hodnocení ani skutečná značka.
- [ ] Text reklam a příspěvků končí větou „Ilustrace vytvořená AI.“
- [ ] Česky nebo slovensky podle člověka, číslice, uvozovky „…“, bez pomlček.

## 9. Výchozí sada
Stejná na claude.ai i v Claude Code: na claude.ai ji nakreslíš pro 🏆 nabídku hlavního oboru, v Claude Code ji generátor udělá pro každou nabídku. Logo, kolotoč, celý web a části nabídky jen na přání člověka.

| Ukázka | Kolik | Kde |
|---|---|---|
| chvíle produktu pro zákazníka | 1, animovaná, když produkt mluví nebo jedná | v plánu pod 📱 |
| balíček | 1 | nakreslený v plánu pod 💳 Platba, nikdy až po plánu |
| ukázka hotové věci z plánu (video, web, report, chat…), část 2 | 2 | po plánu, looky podle `styly-obrazku.md`, část 2 |
| příspěvek s celou nabídkou a cenou | 2 | po plánu, looky `balicek-karta` a `balicek-foto` |
| promo příspěvek (s řádkem „Dárek“ ukazuje dárek) | 1 | po plánu, look `karusel-slide` |
| reklama do příspěvků 4 : 5 | 2 různé varianty | po plánu |
| reklama do příběhů 9 : 16 | 1 | po plánu |
| GIF | 1 na nabídku, zoom na balíček | jen v Claude Code, z obrázků generátoru (`obrazky-claude-code.md`) |

V Claude Code udělá generátor pro každou ze 3 nabídek (obory A, B, C) 8 obrázků: 2 ukázky jejího produktu, 3 příspěvky s nabídkou, 2 reklamy do příspěvků a 1 do příběhů. Každý obrázek je 1 věc v klidné kompozici, nikdy koláž ani víc obrazovek. Galerie ukáže reklamy v rámečku Facebooku, Instagramu, Story a Reels a příspěvky na Facebooku a Instagramu.
