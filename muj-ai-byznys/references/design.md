# Design obrázků a ukázek

Platí pro ukázku v praxi, balíček, zprávu „Název a ukázka“, reklamy a příspěvky. Co na nich je, jaká slova a kolik ukázek, říká `ukazky.md`. U jednoduchého grafu platí jen písmo, barvy a kontrast, bez scény a zařízení. Cíl je produktový snímek od profesionálního UX/UI designéra, jaký firma dá na svůj web nebo do reklamy. Nikdy návrhový list (logo v rámečcích, vzorky barev, seznam písem) ani drátěný model z šedých krabic. Když máš k dispozici skill na design (třeba `frontend-design`), přečti ho taky.

## 1. Nejdřív směr
Před kódem si urči (nepiš to do odpovědi):
- **Pro koho:** obor a klienti z plánu. Salon je jemný a pečující, advokátka klidná a vážná, restaurace chutná a večerní, stavebník pevný a poctivý.
- **1 pocit** jedním slovem („péče“, „chuť“, „klid“, „jistota“). Písmo, barvy i scéna ho podpoří.
- **1 hlavní věc**, kterou oko uvidí první: výsledek z věty nabídky, cena, nebo zpráva v chatu.

## 2. Tři směry (jen u „Název a ukázka“)
- **S vlastním webem** (`znacka-z-webu.md`) je jen 1 směr: barvy, písmo a název z webu vyhrají nad stylem, ze stylu ber jen tvary, komponenty a ikony.
- Každý směr je 1 styl z katalogu `scripts/obrazky-styly-*.json`. Barvy, písma, tvary, komponenty a ikony si nevymýšlej, ber je odtud.
- Vyber 3 jasně odlišné styly podle pocitu a klientů z plánu (pole `sedi` a `feel`), ne podle názvu oboru. Aspoň 1 je světlý a aspoň 1 se od ostatních liší kompozicí.
- Každý směr má malý štítek „Směr 1“, `nazev` stylu a 1 větu, komu se hodí. Doporučený je první.
- Všechny 3 pod sebou v 1 artefaktu, ne v záložkách. Každý je 1 celý snímek přes celou šířku, vysoký asi 1 obrazovku.
- Aby se vešly do 1 odpovědi, napiš 1 společný základ CSS a u každého směru jen jeho proměnné a pár pravidel. Žádné opakované bloky kódu.
- Mimo 3 směry (ukázka, balíček, reklama) ber 1 styl, který člověk vybral, jinak první doporučený.

## 3. Snímek, ne formulář
- **Scéna:** pozadí přes celou šířku jako pódium: tmavá barva s měkkou září (`radial-gradient`), nebo sytá barva oboru, nebo teplý papír. Na ní text a zařízení.
- **Kompozice:** vlevo velký nadpis s výsledkem, vpravo snímek produktu (část 7). Zařízení zabírají aspoň polovinu šířky scény (notebook 620 až 760 px). Věci se překrývají a mají hloubku: velký měkký stín `0 40px 80px -24px rgb(0 0 0/.45)`, obálky a papíry natočené o 3 až 6°. Text a snímek jsou 2 sloupce mřížky (`grid-template-columns: 5fr 7fr`) a nic nesahá do sloupce textu. Překryvy jen uvnitř sloupce snímku: mobil a plovoucí karta leží navrchu a přesahují nejvýš o čtvrtinu své šířky, nikdy přes text, tlačítko ani pole pro psaní.
- **Kontrast měřítek:** 1 věc obří, zbytek tichý. Nadpis scény `clamp(40px, 6vw, 84px)`, text 17 až 19 px, štítky 11 až 12 px velkými písmeny s `letter-spacing: .16em`.
- **Obrazovky ukazují, co klient kupuje** (část 7), se skutečným textem, u webu celou stránku s navigací, názvem firmy, nadpisem, tlačítkem a obrázky. Žádná prázdná plocha s 1 nadpisem.
- **Příspěvek s balíčkem a nabídkou** je plochý: bez rámečků, obrysů a obrysových tlačítek, garance jako plná pilulka v barvě akcentu.
- **Části balíčku jako předměty:** každá karta nese malý náhled svého obsahu, poznatelný na první pohled: kalendář s dny a tématy, příspěvek s obrázkem a textem, bublina chatu, graf. Nestačí ikona a text ani řada barevných čtverců.
- Logo, ikony a barvy nemají vlastní sekce. Místo loga stojí název firmy písmem nadpisů v navigaci a na obálce, v avataru jeho 1. písmeno. Ikony patří k částem balíčku a barvy do všeho.
- Hodně vzduchu: odsazení scény 64 až 120 px na počítači, 24 px na mobilu.

## 4. Písmo z Google Fonts
Jen pro HTML artefakt v chatu. Přehled (`report.py`) a nakreslené obrázky (`obrazky.py --kresli svg`) mají písma ve skriptu a nic z internetu nenačítají.
- Písma ber z `fonts` stylu: 1. na nadpisy, 2. na text. Do `<head>` dej `<link href="https://fonts.googleapis.com/css2?family=…&display=swap" rel="stylesheet">` a vždy zálohu: `"Fraunces", Georgia, serif`.
- Váhu, velká písmena a řádkování nadpisů řídí `type` stylu. Jinak mají nadpisy řádkování 1,0 až 1,1, `text-wrap: balance`, ať žádné slovo nezůstane samo na řádku.
- Ceny a čísla mají `font-variant-numeric: tabular-nums`.

## 5. Barvy, tvary a ikony ze stylu
- Barvy jen z `colors` stylu (s vlastním webem z webu, část 2) jako proměnné: `--bg` canvas, `--card` surface, `--ink`, `--muted`, `--line`, `--accent`. Žádná jiná barva, ani přechod do barvy mimo ně.
- Rohy, stíny a čáry podle `shape`, typické prvky podle `components` (třeba plovoucí karty, pilulky, mřížka teček, záře).
- Ikony: 1 moderní sada obrysových ikon jako vložené SVG, mřížka 24 px, tah 1,5 px, kulaté konce, jednoduché geometrické tvary jako v dnešních AI aplikacích; barvu a podklad určuje `icons`. Žádné emoji, kliparty ani 3D ikony.
- Na barevném tlačítku a štítku bílý text, černý jen na velmi světlé barvě (třeba žluté); 4,5 : 1 platí pro běžný text.

## 6. Obrázky nakresli
Obrázky z internetu artefakt zablokuje, šedý obdélník s nápisem „Foto“ vypadá levně. Proto:
- **Ilustrace oboru** jako vložené SVG z jednoduchých tvarů v barvách směru: talíř s jídlem a sklenkou, lahvička krému a květ, klíče a dům, nářadí.
- **„Fotka“** jako vrstvy přechodů (`radial-gradient` + `linear-gradient`) a na nich velký SVG předmět přes půlku plochy (lahvička, ruka s nehty, talíř), ne malá ikona uprostřed.
- **Každý obrázek jiný:** příspěvky salonu ukazují různá ošetření, jídla restaurace různé talíře. Nikdy 1 tvar zopakovaný všude.
- **Data v UI:** skutečné časy, ceny, názvy částí a služeb z plánu, malý SVG graf.
- **Ikony** jsou vložené SVG, všechny v 1 stylu (obrys 1,75, `stroke="currentColor"`). Emoji do obrázku nedávej.
- **Logo** kresli jen na přání: značka z 1 až 2 tvarů jako SVG a název písmem nadpisů podle `web-a-logo.md`, část 2. S vlastním webem logo nekresli, soubor loga z webu tu otevřít nejde.

## 7. Jak vypadá produkt
Snímek ukazuje 🏆 produkt tak, jak ho klient drží, používá nebo vidí. Tohle jsou vymyšlené příklady, ne pevný seznam: produkt, který tu není, ukaž podle stejné myšlenky. Vše kresli v CSS a SVG, fotky ne.
- **E-book, příručka, šablony:** 3D obálka (poměr 3 : 4, `perspective` a `rotateY(-18deg)`, hřbet jako stín `linear-gradient(90deg, rgb(0 0 0/.25), transparent 8%)`, název písmem nadpisů, název firmy dole) a za ní otevřená stránka s nadpisem kapitoly, odstavci a 1 zvýrazněným tipem.
- **Web:** notebook a přes jeho roh mobil, na obou tatáž stránka.
- **Videokurz:** přehrávač 16 : 9 s kresleným záběrem lekce, tlačítkem ▶, časovou osou a názvem lekce, vedle seznam lekcí s miniaturami, délkou a ✓ u hotových.
- **Chatbot:** mobil s webem té firmy (hlavička, kresba oboru) a přes něj okno chatu.
- **Zpráva, audit, analýza:** 2 až 3 stránky A4 přes sebe na stole, natočené, na horní stránce nadpis, 1 zvýrazněné zjištění, malý graf a číslo strany.
- **Aplikace, přehled pro majitele:** notebook s postranním menu, 3 až 4 velká čísla se změnou z plánu, SVG graf a krátká tabulka.
- **Hlasový asistent:** mobil s obrazovkou hovoru (firma, délka hovoru, zvuková vlna z pruhů) a vedle karta s přepisem a výsledkem („Termín zapsán: čt 14:00“).
- **Automatizace:** postup zleva doprava: spouštěč ➜ 2 až 4 kroky jako karty s ikonou ➜ výsledek, spojené čarou v SVG, a vedle oznámení „Hotovo“ s ušetřeným časem.
- **Služba bez obrazovky** (správa sítí, školení, reklama): to, co klient uvidí, třeba mřížka příspěvků, slide ze školení nebo reklama v telefonu.
- **Věc na zeď nebo do ruky** (obraz, plakát, hrnek): v prostředí, kam patří, ve skutečné velikosti vedle nábytku, s měkkým stínem a detailem materiálu.
- **Reklama a příspěvek:** mobil s neutrálním příspěvkem: avatar s 1. písmenem názvu, název, u reklamy „Sponzorováno“, text, obrázek 4 : 5 nebo na výšku 9 : 16, pod ním nadpis a tlačítko. V samotné reklamě žádná loga sociálních sítí, název a logo platformy smí stát jen nad rámečkem.
- **Kolotoč** (jen na přání): karty 4 : 5 vedle sebe v řádku s `scroll-snap-type: x mandatory`, další karta kousek vykukuje.

Díly:
- **Notebook:** tmavý rám 10 px, poloměr 14 px, lišta prohlížeče s adresou (.cz nebo .sk z návrhu názvu), pod obrazovkou tenká základna o 8 % širší.
- **Mobil:** šířka 280 až 340 px, rám 10 px, poloměr 44 px, výřez nahoře, čas a baterie, dole domovská čára.
- **Chat:** nahoře avatar s 1. písmenem názvu, název a „AI asistent · online“, zákazník vpravo v akcentu, bot vlevo ve světlém, u zpráv čas, dole pole „Napište zprávu…“. Bot v 1. větě řekne, že je AI. Pod zprávami 2 až 3 tlačítka rychlé volby.
- Texty česky nebo slovensky, z plánu, nikdy „lorem ipsum“. Žádná jména lidí, hvězdičky, recenze ani skutečné značky (`ukazky.md`, část 3).

## 8. Mobil (390 px)
- Na šířce 390 px se snímek skládá pod sebe: nadpis, pak zařízení. Notebook se zmenší na šířku (`width: 100%`), mobil pod ním vystředěný, bez překrytí. Nadpis 36 až 44 px.
- Nic nepřetéká do strany: scéna `overflow: hidden`, obrázky `max-width: 100%`, natočené věci uvnitř scény.

## 9. Animace
- Jen CSS `@keyframes`, bez JavaScriptu. Hýbe se jen `opacity` a `transform`, ať je pohyb plynulý i v mobilu.
- 1 smyčka trvá 12 až 18 s a všechny zprávy mají stejnou délku (`animation: m3 16s ease-out infinite both`). Každá zpráva má vlastní `@keyframes` s procenty: do svého okamžiku je skrytá, pak za 0,3 s vyjede o 8 px zespodu, zůstane do 92 % a pak vše zmizí a smyčka začne znovu.
- Před zprávou bota se na 1 až 1,5 s ukážou 3 tečky psaní, které se střídavě zvedají. Po poslední zprávě jsou 3 s klidu.
- Stav bez animace je celý rozhovor. `@media (prefers-reduced-motion: reduce) { * { animation: none !important } }`, ať ten, kdo má pohyb vypnutý, vidí všechno najednou.
- Okolí scény se přizpůsobí `@media (prefers-color-scheme: dark)`, barvy scény zůstanou. Kontrast podle části 5 platí v obou režimech.
- Na 390 i 1280 px se celý rozhovor vejde do okna chatu, nic nepřetéká ven.

## 10. Technika
- 1 HTML soubor: `<!doctype html>`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, CSS v `<style>`.
- Z internetu jen Google Fonts, a to jen v artefaktu v chatu (část 4). Obrázky jen SVG, CSS nebo `data:`, ve `web.html` v Claude Code i fotka z generátoru vedle něj (`web-a-logo.md`). JavaScript není potřeba.
- Ikony jen Lucide ze `scripts/ikony-lucide-*.json`, vložené jako SVG (`web-a-logo.md`), nikdy kreslené od ruky.

## 11. Kontrola před odesláním
- [ ] Vypadá to jako snímek z webu hotového produktu, ne jako formulář, tabulka nebo návrhový list?
- [ ] 1 obří věc, zbytek tichý. Nadpis aspoň 3× větší než text.
- [ ] Žádný šedý zástupný obdélník, žádné „Foto“, žádné samostatné vzorky barev.
- [ ] U 3 směrů: liší se na první pohled i černobíle, tedy kompozicí a písmem.
- [ ] Na 390 px nic nepřetéká do strany a vše se čte.
- [ ] Každé slovo a číslo je z plánu podle `ukazky.md`, část 3, bez jmen lidí a hodnocení.
- [ ] Animace jen v CSS a s vypnutým pohybem je vidět celý rozhovor.
