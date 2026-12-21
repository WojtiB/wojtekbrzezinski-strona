# Iteracja 3.1 — warstwa redakcyjna, dane i funkcje

Prototyp: `prototyp/index.html` (spis stron), strona: `prototyp/pl/index.html`, wersja angielska: `prototyp/en/index.html`.
Podgląd bez pobierania: https://raw.githack.com/WojtiB/wojtekbrzezinski-strona/projekt-graficzny/design/iteracja-3.1/prototyp/index.html
Zrzuty: `zrzuty/`. Generator prototypu i testy: `narzedzia/`. Iteracja 3 została bez zmian (`../iteracja-3`).

Bez nowej iteracji graficznej: paleta B, Instrument Serif/Sans, zaakceptowany układ.

## Jedno źródło danych

Wszystkie strony powstają z plików w `content/` i `data/articles.json` (w tej gałęzi):

| plik | zawartość |
|---|---|
| `content/pages.yml` | teksty stron (zdanie pod nazwiskiem, afiliacje, „Czym się zajmuję”, O mnie, wstępy, Nauka, Wystąpienia z tematami, Audio i wideo, Kontakt), wyróżniona pozycja strony głównej |
| `content/bios.yml` | cztery biogramy prasowe, zdjęcia prasowe z autorami, zasady wykorzystania zdjęć |
| `content/books.yml` | trzy książki: tytuł, podtytuł, opis (katalog = 1. akapit, podstrona = całość), wydania (data, ISBN, strony), recenzje/wywiady/spotkania/fragment/powiązane — sekcje ukryte, dopóki puste |
| `content/translations.yml` | przekłady (osobno od książek) |
| `content/teaching.yml` | kursy (strona kursu, gdy `page: true`), szkolenia/rady/jury |
| `content/research.yml` | zainteresowania, wykształcenie, języki, **projekty i publikacje naukowe (puste listy — sekcje ukryte)** |
| `content/talks.yml` | wystąpienia; przyszłe trafiają do „Najbliższych” i „Teraz i wkrótce”; data może być miesiącem (`2027-03`) |
| `content/media.yml` | cykle autorskie (podstrony), gościnne wystąpienia medialne |
| `content/experience.yml`, `awards.yml`, `fellowships.yml` | przebieg pracy, nagrody (z nominacjami), stypendia osobno |
| `data/articles.json` | archiwum tekstów: `coauthors`, `guests`, `interviewees`, `series`, `episode`, `lang`, `date`, `imported`, `kind`, `topics`; tłumaczenia tytułów i streszczenia EN, rozmówcy i pełny tekst w innym języku — w `content/overrides.yml` (`title_en`, `lead_en`, `interviewees`, `alt_lang_url`) |

Przygotowane na później (bez przebudowy): osobna zakładka badań (osobne kategorie danych), publikacje naukowe i projekty (`research.yml`), nowe książki i wydania (`editions`), strony kolejnych kursów, nowy podcast (`media.yml` → `series`), automatyczne uzupełnianie archiwum (importer).

## Zmiany względem iteracji 3

**Treść**
- Wszystkie teksty z dokumentu redakcyjnego wstawione bez przeredagowania (PL i EN), cztery biogramy do skopiowania i pobrania (.txt).
- Usunięte z widoku czytelnika: znaczniki „przykład”, komunikaty o imporcie, datach, miniaturach, ORCID, zniknięciu sekcji, mechanizmie strony; wzmianki o Zoomie; formularz.
- Puste sekcje są ukrywane (sprawdzone testem na okrojonych danych).
- Strona każdego tekstu: tytuł oryginalny, lead (gdy jest), data, redakcja, autorzy, tematy, cykl, „Przeczytaj cały tekst w …” / „Read the original article in …”, teksty z cyklu i na podobny temat. EN: tytuł angielski, gdy jest tłumaczenie, oznaczenie „In Polish”.
- Każda książka ma własną podstronę; tytuły i podtytuły wyłącznie po polsku także w wersji EN.

**Sprostowania faktów (punkt 2) — wprowadzone w danych, nie tylko w widoku**
- „Krzemowa kompania” (mała litera), wydawca Strefy: Oficyna 4eM; bez tłumaczeń tytułów.
- „Horyzont zdarzeń”: twórca i prowadzący — usunięte „szef”, „showrunner”, „kierowanie zespołem”, lata 2008–2021 przy programie (to okres zatrudnienia).
- Halabarda (nie Złota) — PL i EN.
- Academia PAN: wyłączona z importu (`sources.yml`), `outlets.yml: listing: none`; zostaje w biogramach i afiliacjach. „redaktor (umowa)” → „redaktor portalu”.
- MIT/Harvard: zajęcia jako wolny słuchacz opisane w stypendium KSJ, nie w wykształceniu. Stypendium KSJ — osobna sekcja „Stypendia”.
- W danych i na stronie nie ma „Strefy cyberwojny 2.0”, „O co chodzi z tą nauką?”, „Człowiek 2.0” (sprawdzone wyszukiwaniem w całym repozytorium).
- Jesienna Szkoła usunięta (przeniesiona); „Wiosenna Szkoła Dziennikarstwa o Nauce”, marzec 2027 — w zapowiedziach.
- Nominacja Grand Press 2024 uzupełniona o kategorię i tytuł z archiwum Fundacji Grand Press.

**Funkcje**
- Archiwum: wyszukiwarka, rok, redakcja, rodzaj, współautorstwo, tematy (EN także język tytułu); wartości filtrów z danych; „Wyczyść filtry”; filtry zapisywane w adresie URL (np. `teksty.html?topic=ai`); na telefonie widoczna wyszukiwarka, reszta w rozwijanym panelu.
- Współautorzy wyświetlani z danych (nie zakładamy Agaty Kaźmierskiej); w podcastach — goście.
- Teksty bez daty na końcu archiwum, nie na początku.
- Importer (`scripts/update.py`): rozdziela współautorów, gości, cykl, odcinek, datę importu.
- Zdjęcia prasowe w pełnej rozdzielczości z autorami i zasadami wykorzystania; biogramy .txt.
- RSS z tekstów z datą.

## Brakujące materiały

1. Aktualny wykaz kursów i sylabusy (zwłaszcza: czy istnieje kurs o AI w pracy dziennikarzy, wymieniony w tekście „Dydaktyka”; opis i okres „Digital Disinformation”; opisy kursów Professional Standards vs. Propaganda Agents, warsztatu audio storytellingu i warsztatu researchu).
2. Dane bibliograficzne „Co to będzie?” i „Strefy cyberwojny”: data wydania, ISBN, liczba stron.
3. Recenzje, wywiady o książkach, spotkania autorskie, fragmenty (sekcje gotowe, ukryte do czasu uzupełnienia).
4. „Horyzont zdarzeń”: okres emisji, ewentualne wybrane odcinki lub materiały wideo, grafika programu.
5. „Miłego antropocenu!”: okres (początek), linki do platform (Spotify, Apple Podcasts, YouTube), jeśli istnieją.
6. Gościnne wystąpienia w radiu i telewizji (sekcja ukryta, dopóki pusta).
7. Szczegóły Wiosennej Szkoły Dziennikarstwa o Nauce (daty, miejsce, rola).
8. Angielskie tytuły i streszczenia tekstów — obecnie 6 tytułów (`content/overrides.yml`).
9. Zasady wykorzystania zdjęć prasowych — w `content/bios.yml` jest proponowane brzmienie do akceptacji.

## Dane archiwum (stan 21.12.2026)

Pełny import uruchomiony w GitHub Actions (workflow `dane-projekt.yml`, tylko gałąź projektowa): **528 tekstów (w tym 21 odcinków podcastu), wszystkie z datą publikacji, 512 z leadem**: Tygodnik Powszechny 514, Tygodnik Interii 8, TVN24 Premium 4, Logo 2 (pozostałe 8 z Logo to ukryte poradniki); bez materiałów sponsorowanych. Wykryty i naprawiony błąd importera: strona autorska Tygodnika Interii podsuwała teksty innych autorów (29 pozycji) — importer odrzuca teraz teksty, których autorem w metadanych nie jestem. Naprawione kodowanie tytułów TVN24. Odcinki „Miłego antropocenu!” #1–21 z gośćmi (według strony cyklu w TP).

## Testy (Chromium, Playwright, kroje Instrument)

- **Szerokości 320, 390, 768, 1024, 1440 px** — 33 strony (wszystkie strony główne i podstrony PL/EN, przykładowe strony tekstów, spis, system): brak poziomego przewijania, brak błędów JS, brak niedziałających odsyłaczy wewnętrznych. Jedyne zgłoszenia to zdjęcia prasowe ładowane leniwie (`loading="lazy"`) w chwili pomiaru — pobierają się poprawnie (test pobierania).
- **Testy funkcjonalne** (`narzedzia/test_funkcje.py`) — 24/24: filtry z adresu URL, aktualizacja adresu, „Wyczyść filtry”, wyszukiwanie bez polskich znaków, komunikat przy braku wyników, lata z danych, teksty bez daty nie na początku, przełącznik PL↔EN na stronie tekstu, „In Polish”, pobieranie biogramów i zdjęć, kopiowanie biogramu, „Przejdź do treści”, widoczny fokus, menu mobilne (fokus, Esc), zwijany panel filtrów, rozwinięcie panelu przy aktywnych filtrach z adresu.
- **Brakujące dane**: generator uruchomiony na okrojonych danych (bez wystąpień, kursów bez harmonogramu, książek bez wydań, tekstów bez dat i tematów) — wszystkie puste sekcje ukryte, bez nagłówków bez treści.
- **Kontrast** (WCAG 2.1): tekst 15,0:1, pomocniczy 6,1:1 (5,4:1 na polu), odsyłacze 7,8:1, bordo 8,2:1, na zieleni: tekst 10,6:1, pomocniczy 7,0:1, mosiądz 7,4:1.
- Niewykonane: Safari/iOS, czytniki ekranu. Miniatura nagrania z YouTube nie ładuje się w środowisku testowym (blokada sieci) — strona pokazuje wtedy ciemne pole z przyciskiem odtwarzania.

## Fakty do potwierdzenia

1. **TVN24**: CV z 2023 r. — „2021–obecnie”, CV z 2026 r. — „2021–2024”. Na stronie: 2021–2024.
2. **Academia PAN**: CV z 2026 r. podaje start „maj 2025”; na stronie „od 2025”.
3. **Studia magisterskie**: CV 2023 — Collegium Civitas, MSc 2023–obecnie; CV 2026 — Civitas University 2023–2025. Nazwa uczelni na dyplomie (Collegium Civitas czy Uniwersytet Civitas) i rok ukończenia.
4. **Angielskie nazwy instytucji**: AON — CV: „National Defense University”, biogram EN: „National Defence Academy”; Civitas — „Civitas University” czy „Collegium Civitas”.
5. **Zielona Gruszka**: CV 2023 — Stowarzyszenie Dziennikarzy Polskich, CV 2026 — SDRP (Stowarzyszenie Dziennikarzy RP).
6. **Grand Press 2023**: kategoria Digital and Technology potwierdzona w biogramie TP i obu CV; w archiwum Fundacji Grand Press nie udało się odczytać roku 2023 (strona ucięta). Nominacja 2024 potwierdzona w archiwum (kategoria Dziennikarstwo specjalistyczne i nowe formy dziennikarstwa).
7. **Książki**: „Krzemowa kompania” — dane z Portu (premiera 26.08.2026, ISBN 978-83-68380-56-9, 336 s.); CV 2026 ma nieaktualny podtytuł „Jak skolonizował nas Big Tech”. „Co to będzie?” i „Strefy cyberwojny” — brak daty wydania, ISBN, stron; wydawca „Strefy”: Oficyna 4eM (dokument redakcyjny) vs „Wydawnictwo 4eM” (CV).
8. **KSJ Science Editing Handbook**: status publikacji przekładu i zakres roli (CV 2026: pełny przekład, 2026, za zgodą KSJ; brak publicznego adresu).
9. **Kursy**: aktualny wykaz. „Media a nauka” (UJ) — nazwa z programu; w kalendarzu „Nauka a Media”, w profilu „Nauka i media”. Czy publikować współprowadzącego (Tomasz Aleksandrowicz), formę (30 h, 5 ECTS) i daty bloków (6–27.10.2026)? „Digital Disinformation” — okres (od którego semestru).
10. **„Horyzont zdarzeń”**: okres emisji (CV podaje tylko zatrudnienie w Polsat News 2008–2021).
11. **„Miłego antropocenu!”**: odcinki z dat importu: #1 — 11.12.2023, #21 — 6.06.2025 (okres „do 2025” zgodny). Strona TP podaje finansowanie z programu „Społeczna Odpowiedzialność Nauki II” — dodane; inni współtwórcy — brak danych.
12. **Wiosenna Szkoła Dziennikarstwa o Nauce**: daty, miejsce, organizator (przyjęłam: z Uniwersytetem Civitas), Twoja rola.
13. **Zdjęcia prasowe**: zgoda autorów (Rafał Meszka, Grażyna Makara) na udostępnianie do pobrania; brzmienie zasad wykorzystania (`content/bios.yml`).
14. **Adres kontaktowy** wojtek@wojtekbrzezinski.pl — skrzynka jeszcze nie działa (konfiguracja w nazwa.pl).
15. **Współautorzy w archiwum**: importer bierze autorów z metadanych TP. Część osób może być rozmówcami (np. Juan Luis Arsuaga, Michał Sikorski, Jan Zalasiewicz) — do oznaczenia w `overrides.yml` jako `interviewees`.
16. **Frontiers** (rada doradcza od 2023) — czy nadal aktualne.

## Do rozwiązania przed wdrożeniem

1. **Przeniesienie szablonów do generatora produkcyjnego** (`scripts/build.py`, `templates/`): prototyp ma już działać na tych samych danych; w tej gałęzi `site.yml` nie zawiera już biogramów (są w `bios.yml`), więc stary generator wymaga przepisania przed scaleniem z `main`.
2. **Codzienny workflow na `main` kończy się błędem**, bo GitHub Pages nie jest włączony (Settings → Pages → GitHub Actions) — do włączenia przy wdrożeniu albo wstrzymania harmonogramu do tego czasu.
3. **Domena i poczta w nazwa.pl** (rekordy DNS dla GitHub Pages + MX dla skrzynki).
4. **Kroje z Google Fonts** — przy wdrożeniu warto hostować je lokalnie (RODO, szybkość).
5. **Miniatura YouTube** ładowana z serwerów Google — jak wyżej, można zapisać lokalnie.
6. **Grafika „Miłego antropocenu!”** pobrana ze strony TP — do potwierdzenia, czy można jej używać na stronie.
7. Proponuję zostawić `dane-projekt.yml` tylko w gałęzi projektowej i usunąć przed scaleniem.

## Poprawki po przeglądzie (21.12.2026)

- Strona główna: trzeci rząd afiliacji (KSJ@MIT · Grand Press 2023 · Prix CIRCOM Regional 2006); podpis „fot. Rafał Meszka” pod zdjęciem (podpisy zdjęć brane z `bios.yml` na wszystkich stronach); w „Czym się zajmuję” bez zdania o pisaniu z Agatą.
- O mnie: usunięty ostatni akapit (PL i EN). Nagrody: nominacja Pióro Nadziei 2023 (Amnesty International, długa lista, z Agatą Kaźmierską).
- Teksty: wstęp mówi, że to wybór większych tekstów. TP podpisuje rozmówców jak współautorów — generator traktuje jako współautorkę tylko Agatę Kaźmierską (`CO_AUTHORS`), pozostałe osoby z podpisu pokazuje jako „Rozmówca/Rozmówcy”; korekta pojedynczych tekstów w `overrides.yml` (`coauthors`).
- Nauka: bez osobnych stron kursów i bez dat zajęć; opisy kursów w wykazie na stronie „Nauka”.
- Wystąpienia: 9 nowych pozycji (Forcepoint, Tygodnik Trzeciego Wieku, „Kraków — wspólnota kultury”, Hevelianum, Cyber-Wawer, Ada and the Engine, Kongres Nauka i Media, YESI, techBrainers) z rolą. Nagranie: tylko 3-minutowa relacja TP z debaty krakowskiej; dla pozostałych nie znalazłam nagrań.
- Audio i wideo: logo „Horyzontu zdarzeń”; „Gościnnie w mediach” — 15 audycji (TOK FM ×9, Radio dla Ciebie ×5, Czwórka ×1), linki do odcinków.
- Tytuły tekstów w wersji EN: zawsze oryginalny (polski) tytuł; jeśli w `overrides.yml` jest `title_en`, pokazuje się pod nim kursywą jako tłumaczenie (wcześniej 6 tekstów miało tytuł zastąpiony tłumaczeniem, a reszta nie). Filtr języka w EN: „with English summary”.
- Angielskie tytuły i streszczenia dla wszystkich 528 tekstów (504 z leadem) w `data/articles_en.json`: tłumaczenia maszynowe (Claude) z polskich tytułów i leadów, British English, do przejrzenia. W wersji EN: oryginalny tytuł + tłumaczenie kursywą, na stronie tekstu angielskie streszczenie. `overrides.yml` (`title_en`, `lead_en`) ma pierwszeństwo. Nowe teksty z importu nie mają jeszcze tłumaczenia — przed wdrożeniem trzeba dodać krok tłumaczenia do importera (np. przez API z kluczem w sekretach repozytorium). Filtr „Language” w EN usunięty (wszystkie teksty mają angielski opis).
- Archiwum: przy każdym tekście „współautorstwo” (tylko Agata Kaźmierska) i osobno „rozmówca/rozmówcy”.

---

# Przegląd przed wdrożeniem (21.12.2026, po akceptacji kierunku)

Ta sekcja zastępuje wcześniejsze listy „Brakujące materiały” i „Fakty do potwierdzenia”. Plan wdrożenia: `PLAN-WDROZENIA.md`.

## Zmiany

1. **„Teraz i wkrótce”** liczy się od daty budowy strony (wcześniej stała data 21.12.2026): zapowiedzi do roku naprzód, minione wystąpienia najwyżej 45 dni i najwyżej dwa (`NOW_PAST_DAYS`, `NOW_PAST_MAX` w generatorze). Debata w Sejmie (7.09.2026) już z tej sekcji wypadła; zostaje w „Wystąpieniach” i w „Nagraniach”. Kursy w tej sekcji — tylko z bieżącego roku akademickiego.
2. **Stopnie akademickie w EN:** „Master's degree in International Relations”, „Bachelor's degree in Cybersecurity”, „Master's degree in Journalism and Social Communication” (zamiast MSc/BSc/MA); „second-cycle (Master's) programme” w opisie kursu UJ.
3. **Dydaktyka:** pole `years` (lata akademickie) — generator sam dzieli kursy na bieżący rok (od 1 października), planowane i wcześniejsze. Bieżący rok 2026/27, semestr zimowy: „Digital Disinformation” (Uniwersytet Civitas) i „Media a nauka” (UJ — nazwa z programu studiów). Trzy pozostałe kursy Civitas są w „Inne kursy”, dopóki nie wiadomo, które były, a które będą. Osobne sekcje: „Szkolenia i warsztaty” (z `talks.yml`, `type: workshop`, oraz `training` z `kind: workshop`) i „Rady i jury” (Frontiers, FameLab).
4. **Klasyfikacja tekstów:** pole `genre` (artykuł, wywiad, reportaż, analiza, komentarz, felieton, recenzja, poradnik) — wpisywane w `overrides.yml` albo przez importer tylko wtedy, gdy źródło podaje formę wprost. Etykieta w nagłówku tekstu i filtr „Forma” pojawiają się dopiero, gdy choć jeden tekst ma formę. Żaden istniejący tekst nie został sklasyfikowany.
5. **Filtr języka (app.js):** filtruje po języku publikacji (`lang`), a nie po obecności angielskiego tytułu; pole wyboru pokazuje się tylko, gdy w archiwum są publikacje w co najmniej dwóch językach (dziś wszystkie są po polsku, więc filtra nie ma).
6. **TOK FM, 14.06.2026:** tytuł „Najpotężniejszy indywiduum na świecie. Źródła władzy i fenomenu Elona Muska” jest dosłownie taki w źródle (nagłówek, tytuł strony, metadane) — błąd gramatyczny jest po stronie TOK FM; tytuł zostawiony bez zmian.
7. **Gościnne wystąpienia w EN:** oryginalne tytuły + krótkie angielskie objaśnienie tematu (`about_en` w `media.yml`); dwa objaśnienia oparte na opisach odcinków w TOK FM (tytuł o Trybunale dotyczy w rzeczywistości wycieków danych medycznych, big techów i algorytmów; „Z piekarnika do zamrażarki” — topnienia lodowców w Arktyce).

## Przegląd faktograficzny

Sprawdzone w danych (`content/`, `data/`) i w wygenerowanych stronach obu wersji językowych:

| Sprostowanie | Stan |
|---|---|
| Trzy książki (Strefy cyberwojny 2018, Co to będzie? 2025, Krzemowa kompania 2026), wszystkie z Agatą Kaźmierską | zgodne |
| Brak „Stref cyberwojny 2.0”, „O co chodzi z tą nauką?” | zgodne (0 wystąpień) |
| „Człowiek 2.0” | występuje tylko jako nazwa audycji TOK FM Jana Stradowskiego w „Gościnnie w mediach” (24.11.2018) — nie jako Twój projekt |
| Tytuły książek nieprzetłumaczone w EN | zgodne |
| „Horyzont zdarzeń”: twórca i prowadzący, bez „szefa”/„kierowania zespołem”; zatrudnienie w Polsat News ≠ okres emisji | zgodne |
| „Halabarda” (nie „Złota”), także w EN | zgodne |
| Academia PAN bez automatycznego importu, w afiliacjach i biogramach | zgodne (0 tekstów z Academii w archiwum) |
| Grand Press 2023 Digital and Technology za „WybierAI: algorytmy demokracji”; nominacja 2024; Pióro Nadziei 2023 (długa lista) | zgodne |
| Przekład KSJ Handbook jako przekład, nie czwarta książka | zgodne |
| Współautorka tylko Agata Kaźmierska, pozostali — rozmówcy | zgodne (wyjątki przez `overrides.yml`) |
| Zdjęcia: Rafał Meszka (biurko), Grażyna Makara (postać, jasne tło), bez podpisu (Knight) | zgodne, podpisy na wszystkich stronach |
| Debata w Sejmie 7.09.2026; „Krzemowa kompania” ISBN 978-83-68380-56-9 | zgodne |
| Kontakt tylko e-mail, bez telefonu i formularza | zgodne |
| Jesienna Szkoła usunięta, Wiosenna Szkoła (marzec 2027) w zapowiedziach | zgodne; rola: „jeden z prowadzących” |
| Brak komunikatów technicznych, ORCID-importu, znaczników przykładu | zgodne (poza spisem stron prototypu, który nie wchodzi do produkcji) |

Rozbieżności, których nie rozstrzygam (bez zmian względem poprzedniej listy):
1. TVN24: „2021–obecnie” (CV 2023) vs „2021–2024” (CV 2026). Na stronie: 2021–2024.
2. Academia PAN: start „maj 2025” (CV 2026); na stronie „od 2025”.
3. Studia magisterskie (stosunki międzynarodowe): uczelnia na dyplomie — Collegium Civitas czy Uniwersytet Civitas; na stronie „Uniwersytet Civitas, 2023–2025”.
4. Angielskie nazwy: AON — „National Defense University” (CV) vs „National Defence Academy” (biogram EN); Civitas — „Civitas University” czy „Collegium Civitas”.
5. Zielona Gruszka: SDP (CV 2023) vs SDRP (CV 2026); na stronie SDRP.
6. Grand Press 2023: potwierdzone w biogramie TP i CV, nieodczytane w archiwum Fundacji Grand Press.
7. Wydawca „Stref cyberwojny”: Oficyna 4eM vs „Wydawnictwo 4eM”.
8. „Digital Disinformation” w roku 2025/26 (semestr letni) — przyjęłam, że to poprzednia edycja.

## Brakujące dane i materiały (lista zbiorcza)

**Dydaktyka**
- Trzy kursy Civitas (Professional Standards vs. Propaganda Agents, Warsztat audio storytellingu, Warsztat researchu) — uzupełnione: prowadzone w poprzednim semestrze (2025/26), na stronie we „Wcześniejszych kursach”. Gdy dwa pierwsze wrócą, wystarczy dopisać rok w `years`.
- Ewentualne wcześniejsze kursy (z sylabusów) — dziś na liście tylko te, które znam z danych.

**Książki i przekład**
- „Co to będzie?” i „Strefy cyberwojny”: data wydania, ISBN, liczba stron.
- Recenzje, wywiady, spotkania autorskie, fragmenty do udostępnienia (sekcje są gotowe, ukryte do czasu uzupełnienia).
- Przekład KSJ Science Editing Handbook: status publikacji, rola, adres.

**Audio i wideo**
- „Horyzont zdarzeń”: okres emisji, ewentualnie wybrane odcinki.
- „Miłego antropocenu!”: linki do Spotify / Apple Podcasts / YouTube; zgoda TP na użycie grafiki cyklu.
- Gościnne wystąpienia: decyzja, czy dodać nagrania z YouTube (dwie rozmowy w Sekielski Brothers Studio, „Lepiej nie mówić” #113, Onet Rano, zapowiedzi „Stref cyberwojny” Oficyny 4eM); inne stacje (np. Polskie Radio poza Czwórką, TVN24, radio regionalne).

**Wystąpienia**
- Wiosenna Szkoła Dziennikarstwa o Nauce: daty i miejsce.
- Cyber-Wawer (maj 2024): dokładna data i temat; Konferencja Tygodnika Trzeciego Wieku: temat wystąpienia.
- Nagrania: dla Hevelianum, Forcepoint, YESI, Kongresu Nauka i Media, techBrainers nie znalazłam nagrań — jeśli istnieją, linki.

**Teksty**
- Przegląd tłumaczeń maszynowych tytułów i streszczeń (`data/articles_en.json`).
- Wyjątki od reguły współautorstwa (np. Michał Kuźmiński — dziennikarz TP, dwa wspólne podpisy: współautor czy rozmówca?).
- Decyzja, czy klasyfikować formy tekstów (wywiad, reportaż itd.) — ręcznie albo wcale.
- Teksty spoza automatu (Poland Today, Warsaw Business Journal, inne redakcje) — linki, jeśli mają się znaleźć w archiwum.

**Materiały prasowe i kontakt**
- Zgoda autorów zdjęć na udostępnianie do pobrania i akceptacja brzmienia zasad wykorzystania (`content/bios.yml`).
- Skrzynka `wojtek@wojtekbrzezinski.pl` (nazwa.pl).
- CV do pobrania (PDF) — czy ma być na stronie.

**Wdrożenie** (szczegóły w `PLAN-WDROZENIA.md`)
- Struktura adresów — zdecydowana: polska wersja w korzeniu, angielska pod `/en/`.
- Tłumaczenie nowych tekstów — bezkosztowo przez GitHub Models (`scripts/translate_en.py`), do przetestowania przy wdrożeniu.
- Dostęp do Google Search Console dla domeny (inwentarz starych adresów).
