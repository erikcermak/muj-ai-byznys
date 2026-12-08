"""The short page's fixed words (menu, map, way cards, buttons) in Czech and Slovak: `slova(jazyk) -> dict`, an unknown
language reads Czech. Wording = the approved page (Kombi2); no sentence here belongs to 1 person's plan.

A value is a string, or the 3 plural forms for `pocet(n, formy)`. `%s`/`%d` takes the number or the name. The sections
under the cards keep their own words in kratce_slova_dole.py and take the buttons (cta_*, konzultace), the arrows
(zpet, dal) and the zoom words (zoom, zoom_velky, zavrit) from here.
"""
CS = {
    "jazyk": "cs",
    "nadpis": "Čím budeš vydělávat s AI",
    # header: the page's own sections in page order
    "znacka": "AI Tvůrci", "domu": "Na začátek stránky", "menu": "Části stránky",
    "nav": {"moznosti": "%d %s", "nabidky": "Nabídky", "reklamy": "Reklamy", "zakaznici": "Zákazníci",
            "nastroje": "Appky", "start": "Jak začneš", "dotazy": "Dotazy"},
    "moznosti": ("možnost", "možnosti", "možností"),
    # buttons
    "cta": "Chci začít vydělávat s AI", "cta_karta": "Vytvořit produkt s AI", "cta_nabidka": "Prodat první nabídku s AI",
    "cta_zakaznici": "Najít první zákazníky s AI", "konzultace": "Konzultace zdarma",
    "zpet": "Předchozí", "dal": "Další", "z": "z",
    # pictures
    "zoom": "Zvětšit obrázek", "zoom_velky": "Zvětšený obrázek", "zavrit": "Zavřít obrázek",
    # hero and map
    "uvod": "Máš %d %s na míru.", "uvod_mapa": "Čím víc vpravo, tím víc vyděláš. Čím víc nahoře, tím víc se musíš naučit.",
    "navod": "Částka s plusem je to, co ti zaplatí 1 klient. Klikni na možnost a zjistíš o ní víc.",
    "hero_cta": "Vyber si 1 možnost. V komunitě AI Tvůrci se naučíš, jak ji vytvořit a prodat.",
    "osa_y": "Znalosti", "osa_x": "Výdělek",
    "pole": {"odlozit": ("Odložit", "Musíš se víc učit a vyděláš méně"),
             "velky": ("Velký projekt", "Musíš se víc učit, vyděláš víc"),
             "maly": ("Malý přivýdělek", "Zvládneš hned, vyděláš méně"),
             "zacni": ("Začni hned", "Zvládneš hned a vyděláš víc")},
    "volba": "tvoje volba",
    "resi": "Řeší:", "cela": "Celá karta možnosti %d",
    # ways
    "h_moznosti": "%d %s, jak s AI vydělávat",
    "p_moznosti": "Seřazené od toho, s čím začneš hned, po větší výdělek později.",
    "seznam": "Seznam možností",
    "od_klienta": "od 1 klienta", "z_prodeje": "z 1 prodeje", "prvni": "první peníze %s",
    "plati": "1 klient ti zaplatí", "plati_podil": "Z 1 prodeje dostaneš",
    "plati_tip": "ti zaplatí 1 klient", "plati_tip_podil": "dostaneš z 1 prodeje",
    "kdy": "První peníze", "narocnost": "Náročnost", "potencial": "Potenciál",
    "nejlip": "Tady začneš nejlíp: %s", "tvoje": "Tvoje volba: %s",
    "jak": "Jak na tom vyděláš:",
    "z_nabidky": "Je to cena %s níž.", "nabidky_pro": "Nabídky níž jsou pro možnost %d.", "nabidky_x": "nabídky %s", "plati_se": ("Nabídka %s se platí %s.", "Nabídky %s se platí %s."),
    "problem": "Jaký problém to řeší", "osloveni": "Jak oslovíš ideálního zákazníka",
    "jezdec": "Kolik jich měsíčně prodáš?", "soucet": "Klienti ti zaplatí",
    "jezdec_pozn": "Posuň jezdec a uvidíš, kolik si můžeš vydělat. Jsou to tržby před náklady a daněmi, ne garance.",
    "prinos": "Co z toho má tvůj zákazník",
    "rozbal": "Rozbalit celou kartu", "sbal": "Sbalit kartu",
    "karta_cta": "Tohle se v komunitě AI Tvůrci naučíš vytvořit a prodat.",
}
SK = {
    "jazyk": "sk",
    "nadpis": "Čím budeš zarábať s AI",
    "znacka": "AI Tvůrci", "domu": "Na začiatok stránky", "menu": "Časti stránky",
    "nav": {"moznosti": "%d %s", "nabidky": "Ponuky", "reklamy": "Reklamy", "zakaznici": "Zákazníci",
            "nastroje": "Appky", "start": "Ako začneš", "dotazy": "Otázky"},
    "moznosti": ("možnosť", "možnosti", "možností"),
    "cta": "Chcem začať zarábať s AI", "cta_karta": "Vytvoriť produkt s AI", "cta_nabidka": "Predať prvú ponuku s AI",
    "cta_zakaznici": "Nájsť prvých zákazníkov s AI", "konzultace": "Konzultácia zadarmo",
    "zpet": "Predchádzajúca", "dal": "Ďalšia", "z": "z",
    "zoom": "Zväčšiť obrázok", "zoom_velky": "Zväčšený obrázok", "zavrit": "Zavrieť obrázok",
    "uvod": "Máš %d %s na mieru.", "uvod_mapa": "Čím viac vpravo, tým viac zarobíš. Čím vyššie, tým viac sa musíš učiť.",
    "navod": "Suma s plusom je to, čo ti zaplatí 1 klient. Klikni na možnosť a zistíš o nej viac.",
    "hero_cta": "Vyber si 1 možnosť. V komunite AI Tvůrci sa naučíš, ako ju vytvoriť a predať.",
    "osa_y": "Znalosti", "osa_x": "Zárobok",
    "pole": {"odlozit": ("Odložiť", "Musíš sa viac učiť a zarobíš menej"),
             "velky": ("Veľký projekt", "Musíš sa viac učiť, zarobíš viac"),
             "maly": ("Malý privýrobok", "Zvládneš hneď, zarobíš menej"),
             "zacni": ("Začni hneď", "Zvládneš hneď a zarobíš viac")},
    "volba": "tvoja voľba",
    "resi": "Rieši:", "cela": "Celá karta možnosti %d",
    "h_moznosti": "%d %s, ako s AI zarábať",
    "p_moznosti": "Zoradené od toho, s čím začneš hneď, po väčší zárobok neskôr.",
    "seznam": "Zoznam možností",
    "od_klienta": "od 1 klienta", "z_prodeje": "z 1 predaja", "prvni": "prvé peniaze %s",
    "plati": "1 klient ti zaplatí", "plati_podil": "Z 1 predaja dostaneš",
    "plati_tip": "ti zaplatí 1 klient", "plati_tip_podil": "dostaneš z 1 predaja",
    "kdy": "Prvé peniaze", "narocnost": "Náročnosť", "potencial": "Potenciál",
    "nejlip": "Tu začneš najlepšie: %s", "tvoje": "Tvoja voľba: %s",
    "jak": "Ako na tom zarobíš:",
    "z_nabidky": "Je to cena %s nižšie.", "nabidky_pro": "Ponuky nižšie sú pre možnosť %d.", "nabidky_x": "ponuky %s", "plati_se": ("Ponuka %s sa platí %s.", "Ponuky %s sa platia %s."),
    "problem": "Aký problém to rieši", "osloveni": "Ako oslovíš ideálneho zákazníka",
    "jezdec": "Koľko ich mesačne predáš?", "soucet": "Klienti ti zaplatia",
    "jezdec_pozn": "Posuň jazdec a uvidíš, koľko si môžeš zarobiť. Sú to tržby pred nákladmi a daňami, nie garancia.",
    "prinos": "Čo z toho má tvoj zákazník",
    "rozbal": "Rozbaliť celú kartu", "sbal": "Zbaliť kartu",
    "karta_cta": "Toto sa v komunite AI Tvůrci naučíš vytvoriť a predať.",
}


def slova(jazyk="cs"):
    return SK if jazyk == "sk" else CS


def pocet(n, formy):
    """The plural form of a count: 1 možnost, 2–4 možnosti, else možností."""
    return formy[0 if n == 1 else 1 if 2 <= n <= 4 else 2]
