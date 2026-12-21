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
