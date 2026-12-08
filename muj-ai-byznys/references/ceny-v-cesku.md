# Ceny v Česku

Viděno: 4. 12. 2026. Ceníky českých prodejců práce: jen vlastní ceník prodejce nebo jeho nabídka na tržišti (firmy.cz, jaudelam.cz, Slevomat). Žádné články, odhady ani ceny nástrojů. Skript čte každý řádek tabulek (`ceny_trhu.py`), sloupec „Cena“ je vždy v 1 z tvarů níž.

## Kdy tabulku použiješ
- Kupec je v Česku: „Kolik ti zaplatí 1 klient“ je z této tabulky, nebo z české stránky, kterou teď otevřeš přes `stranka.py --najdi --trh cz`. Kupec na Slovensku: `ceny-na-slovensku.md` a `--trh sk`.
- Cena z USA nebo jiné země, ani přepočtená, není cena pro českého kupce. Patří jen do „Za kolik to prodávají jiní“ se zemí a bez přepočtu: „V USA: 300 $ měsíčně“. Za částkou tam stojí „za měsíc“, „za kus“, „za zakázku“ nebo počet („za N popisů“), stejně, jak platí tvůj kupec.
- Řádek „Kolik ti zaplatí 1 klient“ patří na každou kartu způsobu, v Rychlém i Úplném plánu; „Příklad“ z něj spočítá skript. Má 1 ze 3 tvarů:
  - služba z tabulky: `- **Kolik ti zaplatí 1 klient:** Google profil firmy, správa · Česko`, částku, odkaz a datum doplní skript;
  - otevřená česká stránka: `- **Kolik ti zaplatí 1 klient:** 990 až 1 600 Kč měsíčně · Česko · firma <odkaz>`, prodejce je jednotlivec, firma, agentura nebo tržiště a částka stojí ve větě, kterou `--najdi` uložil, datum doplní skript;
  - bez zdroje: `- **Kolik ti zaplatí 1 klient:** 1 500 Kč měsíčně · Česko · odhad, protože kupec přichází o 6 000 Kč měsíčně`.
- Trh piš přesně „Česko“ nebo „Slovensko“. Kupec v cizině je jen u způsobu přes tržiště: pak jeho země (USA, Velká Británie, Německo, Rakousko) a cena v její měně s přepočtem za každou částkou: `300 $ (asi 7 000 Kč) měsíčně · USA · tržiště <odkaz>`. Karta s cizím trhem má i řádek `- **Druh výdělku:** <kdo> · <za co> · tržiště`, i když je to karta 2 až 10.
- Platí ti agentura, která tvou práci prodá svému klientovi: cena od agentury je cena koncového klienta, agentura ti dá míň. Dej řádek tabulky nebo stránku z trhu kupce, kde prodává jednotlivec nebo firma, nikdy agentura, jinak odhad z toho, o co agentura přichází, a na kartu řádek `- **Druh výdělku:** agentura · <za co> · <kudy>`, i když je to karta 2 až 10. Cenu od agentury skript bez řádku „Druh výdělku“ nevezme.
- Odhad (1 pravidlo, hlídá ho skript): dej nejvýš ⅓ toho, o co kupec měsíčně přichází. Měsíční cena i nastavení rozložené na 12 měsíců, jednorázová cena za 1. rok nejvýš 4× měsíční ztráta, cena za kus nejvýš ⅓ měsíční ztráty.
- Tvar jako „Cena“ nabídky: `N Kč jednorázově za nastavení a M Kč měsíčně za údržbu` (nastavení vyšší než měsíční částka je stavba, tedy aspoň její 3×; nikdy skoro stejné jako měsíčně), `N Kč měsíčně`, `N Kč jednorázově` nebo `N Kč za kus` (i za fotku, článek, video, hodinu, půl dne, den). Rozmezí smíš („2 000 až 4 500 Kč měsíčně“), začátečník bere spodní polovinu.
- Stejná práce jako tvoje nabídka A až C: dej cenu té nabídky.
- „od“ je spodní hranice. Reklamy: cena za správu, rozpočet na reklamu platí firma zvlášť. DPH podle prodejce.
- Služba, která tu není: hledej českou stránku, jinak odhad podle pravidla výš. Cena nástroje nebo aplikace (předplatné programu) ani článek či kalkulačka o cenách nejsou cena tvé práce.

## Weby a Google
| Služba | Cena | Odkazy | Poznámka |
|---|---|---|---|
| Web na klíč, tržiště | 4 000 až 7 000 Kč jednorázově | https://www.jaudelam.cz/betypi/navrhnu-a-vytvorim-prehledny-web-ve-wordpressu-podle-vasi-znacky-268907 | doména a hosting zvlášť |
| Web na klíč, malé studio | 9 000 až 15 000 Kč jednorázově | https://www.firmy.cz/sluzby/nabidka/tvorba-webovych-stranek-na-miru-13324364-886 | doména a hosting zvlášť |
| Správa webu | 250 až 400 Kč měsíčně | https://www.jaudelam.cz/tdesign/sprava-webu-wordpress-257490 · https://peknyweb.cz/optimalizace/ | aktualizace a drobné úpravy |
| Google profil firmy, nastavení | 500 až 2 000 Kč jednorázově | https://www.firmy.cz/sluzby/nabidka/optimalizace-firemniho-profilu-na-google-13693901-74117 · https://digitalsolution.marketing/firemni-profil-google/ | s focením a auditem až 6 800 Kč |
| Google profil firmy, správa | 990 až 1 600 Kč měsíčně | https://www.zatkovic.cz/sprava-google-my-business/ · https://digitalsolution.marketing/firemni-profil-google/ | příspěvky, odpovědi na recenze |

## Obsah, fotky a reklamy
| Služba | Cena | Odkazy | Poznámka |
|---|---|---|---|
| Příspěvky na Facebook a Instagram, jednotlivec | 2 000 až 4 500 Kč měsíčně | https://www.jaudelam.cz/vipsocial/sprava-socialnich-siti-igfb-232081 · https://www.jaudelam.cz/miamia2525/profi-sprava-socialnich-siti-ig-fb-263688 | |
| Příspěvky na Facebook a Instagram, agentura | 7 000 až 15 000 Kč měsíčně | https://www.firmy.cz/sluzby/nabidka/sprava-socialnich-siti-a-reklamnich-kampani-13729914-94832 | |
| Správa reklam Meta nebo Google | 2 200 až 10 000 Kč měsíčně | https://www.jaudelam.cz/bulbova/profesionalni-reklama-na-facebooku-246230 · https://www.firmy.cz/sluzby/nabidka/sprava-google-ads-pro-firmy-a-e-shopy-425780-127133 | bez rozpočtu na reklamu |
| Úprava fotek nemovitostí | 45 až 100 Kč za fotku | https://www.rephotoedit.com/ · http://www.fotografrealit.cz/ | |
| Virtuální zařízení pokoje | 750 až 1 000 Kč za fotku | https://www.rephotoedit.com/ · http://www.fotografrealit.cz/ | |
| Focení bytu s úpravou | 1 800 až 3 000 Kč jednorázově | https://www.rephotoedit.com/ · http://www.fotografrealit.cz/ | |
| Střih krátkého videa | 265 Kč za video | https://www.firmy.cz/sluzby/nabidka/reklamni-video-pro-meta-a-tiktok-14002944-127958 | 1 zdroj |
| Natočené reklamní video | od 9 900 Kč jednorázově | https://www.firmy.cz/sluzby/nabidka/reklamni-video-pro-meta-a-tiktok-14002944-127958 | |
| Balíček 3 až 5 krátkých videí | 12 000 až 20 000 Kč jednorázově | https://www.firmy.cz/sluzby/nabidka/balicek-3-5-reklamnich-videi-pro-socialni-site-14077742-125474 | |
| Reklamní video s AI | 2 690 Kč za video | https://videntix.cz/cenik | 1 890 Kč za kus při 10 videích, Videntix |
| Články na web | 130 až 400 Kč za článek | https://www.jaudelam.cz/jolik68/napisu-clanky-na-web-ktere-privedou-klienty-zpet-255220 · https://www.jaudelam.cz/adelmarketing/napisu-originalni-blogovy-clanek-pro-vas-web-ci-jine-potreby-214100 | nebo za 1 stranu textu |
| Newsletter a e-maily zákazníkům | 600 Kč za newsletter | https://www.jaudelam.cz/ppetrava/vytvorim-profesionalni-newsletter-ktery-oslovi-vase-zakazniky-261889 | asi, 1 zdroj |

## Chatboti a automatizace
| Služba | Cena | Odkazy | Poznámka |
|---|---|---|---|
| Chatbot na web | 5 000 až 15 000 Kč jednorázově za nastavení a 390 až 1 490 Kč měsíčně za údržbu | https://www.rpcore.cz/chatbot · https://www.firmy.cz/sluzby/nabidka/agent-lead-ai-chatbot-pro-ziskavani-zakazniku-13981953-121316 | |
| Automatizace 1 procesu | 5 000 až 25 000 Kč jednorázově | https://www.firmy.cz/sluzby/nabidka/automatizace-procesu-13884325-107931 · https://kodo.cz/sluzby/cenik | |
| Správa automatizací | 3 500 až 5 000 Kč měsíčně | https://kodo.cz/sluzby/cenik · https://www.firmy.cz/sluzby/nabidka/firemni-automatizace-it-outsourcing-13030501-129682 | |
| Automatizace po hodinách | 500 až 1 000 Kč za hodinu | https://www.firmy.cz/sluzby/nabidka/firemni-automatizace-it-outsourcing-13030501-129682 | |
| Odpovědi a třídění poptávek | 5 000 až 15 000 Kč jednorázově | https://fpolacek.cz/ai-automatizace/ · https://www.firmy.cz/sluzby/nabidka/automatizace-procesu-13884325-107931 | jako 1 automatizace |
| Zpracování faktur | od 25 000 Kč jednorázově | https://kodo.cz/sluzby/cenik | 1 zdroj |
| Hlasový asistent na telefon | 7 400 až 10 000 Kč jednorázově za nastavení a 1 300 až 3 300 Kč měsíčně za údržbu | https://www.datastorm.cz/sluzby/ai-telefonni-asistent · https://www.fayn.cz/firmy/ai-voicebot | |
| Automatické cenové nabídky | od 39 900 Kč jednorázově | https://kodo.cz/sluzby/automatizace/cenovy-asistent | včetně 1. roku provozu, 1 zdroj |
| Chatbot na web pro obec do 10 000 obyvatel | od 10 000 Kč jednorázově za nastavení a 3 500 Kč měsíčně za údržbu | https://hypedigitaly.ai/chatbot | bez DPH, HypeDigitaly; je to cena chatbota, u AI agenta a hlasového asistenta to dodej |
| Chatbot na web pro kraj nebo větší město | od 150 000 Kč jednorázově za nastavení a 5 000 Kč měsíčně za údržbu | https://hypedigitaly.ai/chatbot | bez DPH, HypeDigitaly |
| AI chatbot na web kraje nebo města, hotové zakázky | 125 000 až 210 000 Kč jednorázově | https://hypedigitaly.ai/blog/pripadova-studie-5-kraju-cr | případová studie HypeDigitaly: Kraj Vysočina 210 000 Kč (od ledna 2025), Královéhradecký kraj 210 000 Kč (od května 2025), Ústecký kraj 200 000 Kč (od září 2024), Litoměřice 160 000 Kč a Teplice 125 000 Kč (obě od ledna 2025) |
| Větší AI agent | 45 000 až 50 000 Kč jednorázově | https://alphasolutions.cz/sluzby/ · https://www.firmy.cz/sluzby/nabidka/vyvoj-ai-agentu-a-asistentu-1303768-129568 | |

## Poradenství a školení
| Služba | Cena | Odkazy | Poznámka |
|---|---|---|---|
| AI audit malé firmy | 9 900 až 30 000 Kč jednorázově | https://www.novastudios.cz/sluzby/ai-workshop-audit · https://www.firmy.cz/sluzby/nabidka/ai-audit-vcetne-funkcniho-prototypu-ai-reseni-13973739-115764 | nejčastěji asi 15 000 Kč |
| AI konzultace | 2 500 Kč za hodinu | https://www.webotvurci.cz/sluzby/ai-na-miru-pro-vas-byznys/ai-skoleni-a-konzultace/ | asi |
| AI konzultace měsíčně | 6 900 Kč měsíčně | https://alphasolutions.cz/sluzby/ai-office-hours/ | 1 hodina měsíčně a dotazy |
| Školení AI na 1 člověka, online kurz | 350 Kč za kus | https://www.firmy.cz/sluzby/nabidka/ai-v-praxi-kurz-pro-zacatecniky-1-den-13040574-130927 | |
| Školení AI na 1 člověka, živě | 2 900 Kč za den | https://www.firmy.cz/sluzby/nabidka/ai-v-praxi-kurz-pro-zacatecniky-1-den-13040574-130927 | |
| Školení AI ve firmě, půl dne | 8 000 až 25 000 Kč za půl dne | https://www.webotvurci.cz/sluzby/ai-na-miru-pro-vas-byznys/ai-skoleni-a-konzultace/ · https://www.firmy.cz/sluzby/nabidka/kurz-pro-firmy-a-neziskovky-ai-gramotnost-13453091-46659 | |
| Školení AI ve firmě, den | 15 000 až 40 000 Kč za den | https://www.webotvurci.cz/sluzby/ai-na-miru-pro-vas-byznys/ai-skoleni-a-konzultace/ · https://www.firmy.cz/sluzby/nabidka/kurz-pro-firmy-a-neziskovky-ai-gramotnost-13453091-46659 | |

## Produkty, hodiny a provize
| Služba | Cena | Odkazy | Poznámka |
|---|---|---|---|
| Šablona nebo tabulka | 199 až 690 Kč za kus | https://businesscenter.podnikatel.cz/sablony/vyuctovani-pracovni-cesty-vyuctovani-pracovni-cesty-excel · https://tally.so/r/3XLqjV | |
| Online kurz malého tvůrce | 750 až 3 000 Kč za kus | https://www.slevomat.cz/akce/2464364-cukrarsky-online-kurz-dle-vyberu-dort-i-makronky | ve slevě 600 až 2 000 Kč |
| Hodina práce, web | 600 až 800 Kč za hodinu | http://www.tomdesignweb.cz/cenik · https://www.texty-korektury.cz/copywriting-cenik.html · https://trendii.cz/cenik |  |
| Hodina práce, texty | 300 až 600 Kč za hodinu | http://www.tomdesignweb.cz/cenik · https://www.texty-korektury.cz/copywriting-cenik.html · https://trendii.cz/cenik |  |
| Hodina práce, sociální sítě | 800 až 1 400 Kč za hodinu | http://www.tomdesignweb.cz/cenik · https://www.texty-korektury.cz/copywriting-cenik.html · https://trendii.cz/cenik |  |
| Hodina práce, automatizace | 900 Kč za hodinu | http://www.tomdesignweb.cz/cenik · https://www.texty-korektury.cz/copywriting-cenik.html · https://trendii.cz/cenik | asi |
| Provize za doporučení tvorby webů | 800 Kč měsíčně | https://www.websupport.cz/affiliate/ · https://www.mioweb.cz/affiliate/ | za 1 klienta; hosting a weby 5 až 15 % z 1. objednávky |

## Bez české ceny
Tyhle služby český ceník nemají: upomínky a připomínky termínů, žádosti o recenze, mzdy, převod papírů do počítače, e-shop, rezervační web, aplikace na míru, CRM, platba za poptávku, oslovování za firmu, domlouvání schůzek, prodej za provizi pro firmu, placená komunita, YouTube bez obličeje, práce pro agentury. U nich hledej českou stránku, jinak odhad podle pravidla výš.
