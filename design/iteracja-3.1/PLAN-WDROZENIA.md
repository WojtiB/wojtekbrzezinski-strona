# Plan przeniesienia iteracji 3.1 do wersji produkcyjnej

> **Aktualizacja 21.12.2026:** plan wykonany w gałęzi `wdrozenie` — stan, testy, DNS, poczta i procedura wycofania: `docs/WDROZENIE.md`. Poniżej pierwotny plan.

Stan na 21.12.2026. Nic z tego planu nie zostało jeszcze wykonane na `main` ani na domenie. Każdy etap oznaczony **[akceptacja]** wymaga zgody Wojtka przed przejściem dalej.

## 0. Punkt wyjścia

- **Domena `wojtekbrzezinski.pl`** wskazuje dziś na Journo Portfolio, które zwraca stronę „Domain Suspended” (HTTP 404). Strona na `wojtekbrzezinski.journoportfolio.com` to pojedyncza strona z linkami do zewnętrznych tekstów i plikiem CV (PDF na serwerach Journo Portfolio).
- **Istniejące adresy pod domeną:** w praktyce tylko `/`. Jedyne adresy, które mogą być w wyszukiwarkach lub w czyichś linkach, to strona główna i — jeśli kiedyś działała — wcześniejsza strona na Netlify. Przed przełączeniem trzeba to sprawdzić w Google Search Console (punkt 5.1).
- **Gałąź `main`:** stary generator (`scripts/build.py` + `templates/`), który nigdy nie został opublikowany (GitHub Pages nie jest włączony, codzienny workflow kończy się błędem). Importer (`scripts/update.py`) jest wspólny i już poprawiony w gałęzi projektowej.
- **Gałąź `projekt-graficzny`:** zaakceptowany prototyp 3.1 (`design/iteracja-3.1/narzedzia/build.py`, `prototyp/style.css`, `prototyp/app.js`) działający na tych samych danych (`content/`, `data/`).

## 1. Struktura adresów (ustalić raz i nie zmieniać)

| Strona | PL | EN |
|---|---|---|
| Start | `/` (polski) | `/en/` |
| O mnie | `/o-mnie/` | `/en/about/` |
| Teksty | `/teksty/` | `/en/writing/` |
| Pojedynczy tekst | `/teksty/<slug>/` | `/en/writing/<slug>/` |
| Książki | `/ksiazki/`, `/ksiazki/<slug>/` | `/en/books/`, `/en/books/<slug>/` |
| Nauka | `/nauka/` | `/en/research-teaching/` |
| Wystąpienia | `/wystapienia/` | `/en/speaking/` |
| Audio i wideo | `/audio-i-wideo/`, `/audio-i-wideo/<cykl>/` | `/en/audio-video/`, `/en/audio-video/<series>/` |
| Kontakt | `/kontakt/` | `/en/contact/` |

**Zdecydowane (21.12.2026):** polska wersja w korzeniu (`/teksty/`), angielska pod `/en/`.

Zasady trwałości adresów:
- **Slug tekstu zapisuje się w `data/articles.json` przy imporcie i nigdy się nie przelicza.** Dziś prototyp liczy slug z tytułu przy każdej budowie — zmiana tytułu w TP zmieniłaby adres. To pierwsza zmiana w kodzie przy przenoszeniu.
- Adresy bez `.html` (katalog + `index.html`), z ukośnikiem na końcu.
- Usunięte lub przemianowane strony dostają przekierowanie (plik `redirects.yml` → generator tworzy w starym miejscu stronę z `<meta http-equiv="refresh">` i `rel=canonical`; GitHub Pages nie obsługuje przekierowań serwerowych).
- `404.html` z wyszukiwarką tekstów i linkami do głównych działów.
- Plik CV: stały adres `/cv.pdf` (i `/en/cv.pdf`), jeśli CV ma być na stronie.

## 2. Przeniesienie kodu

1. Nowa gałąź `wdrozenie` od `main`; scalenie z niej zmian z `projekt-graficzny` (dane, importer, workflow).
2. `design/iteracja-3.1/narzedzia/build.py` → `scripts/build.py` (z adresami z punktu 1, stałymi slugami, wyjściem do `dist/`). `prototyp/style.css`, `prototyp/app.js`, `prototyp/assets/` → `static/`.
3. Usunięcie starych szablonów (`templates/`), pasków „Prototyp · iteracja 3.1”, spisu stron i strony „System projektowy” z wyjścia produkcyjnego (zostają w `design/`).
4. Usunięcie workflow `dane-projekt.yml` (służył tylko gałęzi projektowej).
5. Testy z `design/iteracja-3.1/narzedzia/` (szerokości, funkcje, brak danych) przeniesione do `tests/` i uruchamiane w CI przed każdą publikacją.

## 3. Automatyczne aktualizowanie archiwum

Jeden workflow GitHub Actions, codziennie rano (i ręcznie na żądanie):

1. `scripts/update.py` — nowe teksty z TP (strona autora), TVN24 Premium, Tygodnika Interii, Substacka; sprawdzanie autorstwa (odrzuca teksty innych autorów), daty, leady, rozmówcy/goście, cykle.
2. **Tłumaczenie nowych pozycji** — `scripts/translate_en.py` (gotowy w gałęzi projektowej): dla tekstów bez wpisu w `data/articles_en.json` tłumaczy tytuł i lead na angielski przez **GitHub Models** — bezpłatnie, w ramach darmowego limitu, wbudowanym tokenem Actions (w workflow `permissions: models: read`; bez klucza, bez karty). Paczki po 20 tekstów na zapytanie, więc nawet kilkadziesiąt nowych tekstów to kilka zapytań dziennie. Gdy limit się wyczerpie albo usługa nie odpowie, budowa idzie dalej, a nieprzetłumaczone teksty czekają na następny dzień (w EN mają wtedy tylko oryginalny tytuł). Ręczne poprawki w `overrides.yml` mają pierwszeństwo. Skrypt nie był jeszcze uruchomiony na żywym API — pierwszy test przy wdrożeniu.
3. `scripts/build.py` → `dist/`.
4. Testy (punkt 2.5). Błąd testu zatrzymuje publikację; poprzednia wersja strony zostaje.
5. Publikacja na GitHub Pages.
6. Commit zmian w `data/` z opisem, co doszło (żeby było widać w historii).

Codzienna przebudowa jest potrzebna także bez nowych tekstów: od daty budowy zależą „Teraz i wkrótce”, podział wystąpień na najbliższe i wcześniejsze oraz kursy w bieżącym roku akademickim.

Powiadomienia: e-mail z GitHuba przy nieudanym przebiegu (ustawienia konta GitHub → Notifications → Actions).

## 4. SEO i metadane

- Na każdej stronie: własny `<title>` i `meta description`, `rel=canonical`, `hreflang` (pl, en, `x-default`), Open Graph i Twitter Card (obraz: okładka książki, grafika cyklu albo portret).
- Dane strukturalne JSON-LD: `Person` (z `sameAs`: LinkedIn, Substack, ORCID, strona autora TP), `Book` dla każdej książki (ISBN, wydawca, data), `BreadcrumbList`; dla stron tekstów `CreativeWork`/`Article` z `url` oryginału i `isBasedOn` zamiast udawania pełnej publikacji.
- `robots.txt` z adresem mapy strony; prototypy i podglądy z `noindex`.
- Kroje pisma i miniatury YouTube serwowane z własnej domeny (szybkość, RODO; teraz idą z serwerów Google).
- Strony tekstów: oryginalny tytuł w `<h1>`, w wersji EN tłumaczenie jako opis — bez duplikowania treści redakcji.

## 5. Mapa strony, RSS, przekierowania

1. **Inwentarz adresów przed przełączeniem:** Google Search Console dla `wojtekbrzezinski.pl` (weryfikacja przez rekord DNS w nazwa.pl), raport „Strony”, oraz wyszukiwanie `site:wojtekbrzezinski.pl`. Każdy znaleziony stary adres trafia do `redirects.yml`.
2. **`sitemap.xml`** — wszystkie strony w obu językach z `xhtml:link` do wersji językowej i `lastmod`; zgłoszona w Search Console.
3. **RSS** — `feed.xml` (PL, nowe teksty, odcinki, zapowiedzi wystąpień) i `en/feed.xml` (te same pozycje z angielskim tytułem i streszczeniem); `<link rel="alternate">` w nagłówku.
4. Sprawdzenie po publikacji: walidator mapy strony i RSS, test danych strukturalnych Google, Lighthouse (dostępność, SEO, wydajność).

## 6. Kolejność przełączenia

1. **Podgląd** pod adresem GitHub Pages repozytorium (`wojtib.github.io/wojtekbrzezinski-strona/`), z `noindex`. **[akceptacja]**
2. Skrzynka `wojtek@wojtekbrzezinski.pl` w nazwa.pl (rekordy MX) — niezależnie od strony, ale przed publikacją adresu na stronie.
3. Odpięcie domeny w ustawieniach Journo Portfolio.
4. DNS w nazwa.pl: rekordy A/AAAA dla `wojtekbrzezinski.pl` na adresy GitHub Pages, CNAME `www` → `wojtib.github.io`; w repozytorium Settings → Pages → Custom domain + „Enforce HTTPS”. **[akceptacja]**
5. Usunięcie `noindex`, zgłoszenie mapy strony w Search Console.
6. Po tygodniu: przegląd błędów 404 w Search Console i uzupełnienie przekierowań.

## 7. Ryzyka

- Zmiana układu strony autora TP lub Interii psuje import — testy zatrzymają publikację, a raport pokaże, które źródło padło.
- Tłumaczenia maszynowe wymagają przeglądu; poprawki w `content/overrides.yml` (`title_en`, `lead_en`) mają pierwszeństwo i nie są nadpisywane.
- Słabe metadane TP (rozmówcy podpisani jak współautorzy) — reguła: współautorką jest tylko Agata Kaźmierska, wyjątki w `overrides.yml`.
- Strona Polsat Box Go dla „Horyzontu zdarzeń” jest za opłatą i może zmienić adres — link do sprawdzania raz na kwartał.
