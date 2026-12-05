# Krátké texty: obrázky, reklamy, příspěvky a web

Platí pro každý krátký text, který kupující uvidí: nadpisy na obrázcích, tlačítka, texty reklam, příspěvky, karusel a prodejní stránku. Obecný styl je v `styl.md`, tady je jen to, co platí navíc. Když se `ukazky.md` v textu reklamy nebo v tlačítku liší, platí tenhle soubor.

## 1. Pro všechny krátké texty
- Každý text je krátká celá věta nebo otázka se slovesem, žádné heslo z podstatných jmen.
- 1 myšlenka na větu a na řádek obrázku. Známá věc stojí na začátku věty, nová a důležitá na konci.
- Mluv o tom, co kupující získá, slovy jeho oboru: čas, den, počet, věc. Ne „řešení“, „efektivita“, „potenciál“.
- Každé číslo je z plánu: částky, dny, počty i procenta.
- V celé sadě buď jen vykání, nebo jen tykání. S vlastním webem člověka platí tón jeho webu i v garanci (`znacka-z-webu.md`), bez webu vykej.
- Bez rodu: „Pomůžu vám“, ne „Rád vám pomůžu“. „Nestíháte telefon?“, ne „Jste přetížený?“. „Mám hotovo“, ne „Udělal jsem“.
- Nepředpokládej, co kupující má nebo dělá. Popiš situaci, kterou zná. U firmy je to situace jejích zákazníků.
- Nikdy SMS, WhatsApp, vrácení peněz, hvězdičky, hodnocení, „spokojení zákazníci“, počty klientů, jména lidí ani značky. Žádné chvály s „nej“: „nejlepší“, „nejrychlejší“, „nejlevnější“, „nejmodernější“. Potvrzení chodí e-mailem.
- Jediná výjimka: na obrázku možnosti (část 5) smí být 5 hvězdiček ★ bez čísla a počtu a recenze z přínosů plánu, recenzent jen iniciála („M.“). Hlídá to `obrazky_texty`, režim `plocha`.
- Žádné pomlčky. Číslice, uvozovky „…“, 9 900 Kč, 5 %, 19. 7. Vykřičník nejvýš 1 na celou reklamu.
- „spravovat“ a „správa“, nikdy „hlídat“.

## 2. Typy textů

**Nadpis na obrázku** (`areas`, role `headline`): nejvýš 6 slov. Řekne výsledek pro kupujícího nebo jeho problém číslo 1, celou větou nebo otázkou. Nový údaj na konec.
Špatně: „Výsledek? Plný diář.“ ➜ Dobře: „Rezervace přijdou i v neděli večer.“

**Tlačítko:** `cta` u reklamy i příspěvku je vždy „Další informace“ (SK „Ďalšie informácie“). Jiné tlačítko na webu nebo v ukázce má 1 až 3 slova, začíná slovesem v infinitivu a říká, co se stane. Všechna tlačítka jedné stránky mají stejný tvar.
Špatně: „Klikněte zde“ ➜ Dobře: „Napsat e-mail“

**Čeština ve všech textech na obrázcích i v textech k nim:** piš jako Čech, který mluví s kupujícím.
- Celé věty s přirozeným slovosledem. Nic nezhušťuj, aby nevypadl kontext: „Termín v servisu si zarezervujete 1 kliknutím“, ne „Termín na klik“.
- Názvy nabídky a jejích částí musí být srozumitelné i bez plánu: řeknou, co to je a co to udělá.
- Než text zapíšeš, přečti každou větu tak, jak by zněla nahlas, a zkontroluj tvary: shodu podmětu s přísudkem („kolik hovorů vám uteklo“, ne „utekl“), pády po číslovkách a předložkách, rod a vid sloves.
- Pak každý text projdi podle skillu humanizer, pokud ho máš. Vyhoď fráze, které by Čech neřekl.

**Text reklamy a příspěvku** (`primary_text`): krátké řádky, každý nejvýš 60 znaků, mezi bloky 1 prázdný řádek. Delší větu rozděl na 2 řádky. V Claude Code větu „Ilustrace vytvořená AI.“ nepiš, skript ji přidá; v claude.ai ji napiš jako poslední řádek.
1. Háček: otevřená otázka na chvíli, kterou kupující zná z práce nebo ze svého dne. Začni třeba „Znáte ten pocit, když…?“, „Kolikrát se vám stalo, že…?“ nebo „Co kdyby…?“. Popiš problém číslo 1 jeho slovy a konkrétní chvíli, ne obecně „neefektivní komunikaci“.
2. 1 řádek, co ho to stojí, a 1 řádek, co se změní. Slib jen to, co nabídka dělá.
3. Co dostane: 2 až 4 odrážky s ✅, v nich části a bonusy z nabídky doslova.
4. 💰 cena, 🛡️ garance a ⏳ omezení, každé jako vlastní blok. Garance začne „🛡️ Garance:“ (SK „🛡️ Garancia:“) a nese slib, čísla a podmínku z karty nabídky („Platí, když …“), zkráceně smí, každá podmínka v ní zůstane. Oslovuje kupujícího jako celá sada; totéž je v `offer.guarantee`. Na obrázek reklamy dej radši cenu, garance s podmínkou se tam nevejde. Cena ze 2 částí jmenuje obě: „N Kč jednorázově za nastavení a M Kč měsíčně za údržbu“. Emoji je jen na 1. řádku bloku, další řádky bloku jsou bez něj.
Každá reklama a příspěvek jedné nabídky má jiný háček: jiná chvíle, jiná otázka. Příspěvek `promo` má místo odrážek 1 tip, který kupující může udělat ještě dnes.
Špatně: „Zákazníci se objednají sami.“ nebo „Ztrácíte rezervace kvůli neefektivní komunikaci?“ ➜ Dobře:
```
Znáte ten pocit, když vám v pátek v 10 večer
napíše host, jestli máte volný stůl,
a nikdo mu neodpoví?

Ráno už má host stůl zarezervovaný jinde.
S chatbotem na webu dostane odpověď hned.

✅ Chatbot na webu, který odpoví i v noci
✅ Host si stůl zarezervuje přímo v chatu

💰 9 900 Kč

🛡️ Garance: když chatbota nespustím do 14 dnů,
první měsíc správy neplatíte.
Platí, když do 3 dnů pošlete ceník a otevírací dobu.
```

**Nadpis reklamy na obrázku:** řekne obyčejnými slovy, co to je a pro koho, třeba „Online objednávky pro autoservisy“. Pod ním cena nebo garance z nabídky. Text na barevném tlačítku nebo štítku je bílý, černý jen na velmi světlé barvě, třeba žluté.

**Nadpis pod reklamou** (`headline`): nejvýš 40 znaků. Výsledek nebo název nabídky z plánu jako krátká věta. Neopakuje 1. větu textu.
Špatně: „Zvednutý telefon pro restauraci“ ➜ Dobře: „Telefon v restauraci zvedne AI“

**Slide karuselu:** 1 slide je 1 krok v pořadí problém ➜ co produkt udělá ➜ části a bonus ➜ garance a omezení ➜ cena. Nadpis nejvýš 8 slov, pod ním nejvýš 1 věta. Nadpisy všech slidů mají stejný tvar, třeba všechny jako oznamovací věta.
Špatně: „Problém. Řešení. Výsledek.“ ➜ Dobře: „Hosté píšou, když už nikdo neodpovídá.“

**Sekce prodejní stránky** (`web.html`):
- Hlavní nadpis má nejvýš 8 slov a řekne, pro koho to je a jaký výsledek dostane. Pod ním 1 věta, jak to funguje, a tlačítko.
- Výhody: 2 až 4 body, každý celá věta, která začíná tím, co kupující získá. Nedávej 3 body jen ze zvyku.
- Kroky: očíslované, všechny začínají slovesem ve stejném tvaru („Pošlete“, „Dostanete“, „Schválíte“).
- Nabídka: části, cena, garance a omezení přesně z plánu.
- Časté otázky: napiš je tak, jak se kupující ptá u kafe, a odpověz 1 až 2 větami.
- Patička: název firmy, město z `place`, e-mail jen když je v plánu, 3 odkazy na sekce a věta „Ilustrace vytvořená AI.“ · SK „Ilustrácia vytvorená AI.“ Žádný vymyšlený telefon, adresa, IČO, rok ani „Všechna práva vyhrazena“.

Špatně: „Komplexní AI řešení pro váš byznys“ ➜ Dobře: „Restaurace dostanou rezervace i v noci“
Špatně: „Cena?“ ➜ Dobře: „Kolik to stojí a co je v ceně?“

## 3. Kontrola ve 2 průchodech
Než napíšeš brief, projdi při přemýšlení každý text zvlášť, jako by ho někdo četl nahlas. Člověku kontrolu neukazuj. Po každé opravě oba průchody zopakuj. Skript najde jen slova ze `scripts/obrazky-slova.json`, kontrolu nenahradí.

**1. průchod, přirozená čeština** (navíc k části „Česky jako u kafe“ v `styl.md`):
1. Zpětný test: přelož větu v duchu do angličtiny. Jde to slovo od slova a anglicky to zní přirozeně? Pak je to kalk. Přepiš ji od významu.
2. Kalky a knižní slova ze `styl.md` a navíc „udělá rozdíl“, „na míru vašim potřebám“, „posuňte svůj byznys“, „odemkněte“, „pojďme“, „Tady je, jak“.
3. Řetěz podstatných jmen nahraď slovesem: „Zvýšení počtu rezervací“ ➜ „Rezervací přibude“.
4. Piš „je“ a „má“ místo „představuje“, „nabízí“, „umožňuje“: „Chatbot umožňuje rezervaci“ ➜ „Přes chatbota si host zarezervuje stůl“.
5. Věc nedělá to, co člověk: „Web přináší klienty“ ➜ „Přes web vám napíšou klienti“.
6. Bez divadla: otázka s odpovědí („Výsledek? …“), „Není to X, je to Y“, „Nejde jen o…“, řada útržků („Rychle. Levně. Bez starostí.“), dvojtečka s odhalením („To hlavní: …“), „Upřímně?“, „Znáte to?“, „Zní vám to povědomě?“.
7. Bez falešného nadšení: „revoluční“, „bezkonkurenční“, „jedinečný“, „inovativní“, „komplexní řešení“, „na další úroveň“, „mění pravidla hry“. Místo nich fakt z plánu.
8. „svůj“, „váš“ a „tento“ jen tam, kde bez nich nejde poznat, o co jde.

**2. průchod, smysl reklamy:**
1. Každý řádek je srozumitelný sám o sobě: kdo, co a kdy.
2. 1 myšlenka na větu.
3. Konkrétní čas, den, počet nebo věc z oboru. Věta, která by platila pro jakoukoli firmu, neprojde.
4. Slovosled: známé na začátek, nové na konec.
5. Žádná chvála s „nej“ a žádný slib, který plán nemá.
6. Každá číslice je z plánu. Skript kontroluje jen částky, procenta a „×“, dny a počty ověř sám.
7. Reklama a příspěvek nesou garanci z plánu i s podmínkou (část 2, bod 4) a neslibují víc než plán.
8. Délky z části 2, tlačítko „Další informace“ a v claude.ai na konci „Ilustrace vytvořená AI.“

## 4. Slovensky
- Všechny texty celé slovensky. Tlačítko „Ďalšie informácie“, konec „Ilustrácia vytvorená AI.“
- Háček začni třeba „Poznáte ten pocit, keď…?“, „Koľkokrát sa vám stalo, že…?“ alebo „Čo keby…?“.
- „dostať“, nikdy „obdržať“: „Potvrdenie dostanete e-mailom.“
- Účel řekni vedlejší větou nebo „na“, ne „pre“: „pre rezerváciu“ ➜ „ak si chcete rezervovať“.
- „prosím“ a „ľutujeme“ jen tam, kde opravdu prosíš nebo se něco pokazilo.
- Místo „svoj“ často stačí „si“: „Skontrolujte si e-mail.“
- „je“ a „má“ místo „predstavuje“, „poskytuje“, „ponúka“, „prináša“.
- „dáva zmysel“ ➜ „má zmysel“, „na dennej báze“ ➜ „denne“. „Povedzme si to na rovinu“ vynech.
- Číslice a slovo spoj spojovníkem: „3-krát“. Rozsah piš s „až“: „7 až 14 dní“.
- „Nielen…, ale aj“ je normální slovenština, nech ji.

## 5. Obrázky možností: kde výsledek žije
Fotka možnosti ukáže HOTOVÝ výsledek služby tak, jak ho klient opravdu vidí. `python3 "<složka skillu>/scripts/obrazky_moznosti.py" "<plán>" --texty` zapíše `muj-ai-byznys-obrazky/m/obrazovky.json`: u každé možnosti fakta v `z_planu` a místa ✍ DOPLŇ. Vyplň všech 10, s klíčem i bez: podle záznamu se kreslí i fotí. Každá možnost je služba s AI. Proto nejdřív `uvaha`, pak teprve obrázek:
- `uvaha`, 4 krátké odpovědi z `z_planu`, každá nejvýš 25 slov. `co_delas`: co člověk dělá a s jakým AI nástrojem. `vysledek`: co klient dostane. `kde`: kde to klient vidí nebo používá. `obrazek`: jaký obrázek to tedy ukáže. Úvaha se nekreslí, jen vede výběr. „AI fotky bytů“ = fotky upravené AI v inzerátu na portálu, nikdy fotograf s foťákem. „Školení AI“ = lektor u plátna s AI chatem.
- Vyber nejvěrohodnější obrázek: skutečnou obrazovku, nebo chvíli ze života. Obrazovka není výchozí volba.
- `platforma`: skutečná platforma, kde výsledek žije (Airbnb, Sreality, Booking.com, Facebook, Instagram, Google Maps, TikTok…), nebo prázdné. Obrázek pak ukáže její skutečný vzhled i logo. Je jen místo, nikdy prodejce ani partner. Výrobce zařízení (Apple…) nikdy.
- `plocha`: místo nebo chvíle, nejvýš 12 slov („detail inzerátu bytu na Sreality“, „workshop v zasedačce firmy“). Značku smíš jen tu z `platforma`.
- `vzor`: `zivot` = skutečná scéna s lidmi (školení, předání, výsledek v ruce), lidé vymyšlení, nikdy známá osoba. Hotový vzhled obrazovky, když sedí (`fb-prispevek`, `google-profil`, `posta-schranka`, `tabulka-aplikace`…): hlasový asistent `telefon-hovor`, AI agent `agent-tok`, chatbot na webu klienta `chat-web-klient`. U obrazovky smí `plocha` zůstat prázdná. Prázdné = volná obrazovka, ta s `platforma` kreslí tu platformu.
- `scena`: 1 až 2 věty, co je na obrázku, nejvýš 45 slov. Musí ukázat výsledek z `uvaha.vysledek`, ne obecnou ruční práci.
- `texty`: slova na obrázku, každé s `kde` (např. „nadpis inzerátu“, „flipchart“, „přepis volající“, „předmět e-mailu“, „pole trasa“, „tlačítko“; kresba je dá na to místo) a `text` nejvýš 14 slov, celkem nejvýš 40. Bez značek, i bez té z `platforma` (logo nakreslí sama). Fakta jen ze `z_planu`, čísla jen z plánu, místa jako v plánu („v Plzni“), lidé jen jako druh firmy nebo iniciála, jiné firmy nikdy.
Pak `--texty` znovu: chybu oprav, prázdná ✍ nechá kreslit podle druhu možnosti. Obrázek se koupí znovu, jen když se záznam změní.
