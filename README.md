# wojtekbrzezinski.pl — strona autorska (PL/EN)

> **Stan (21.12.2026):** wersja produkcyjna zaakceptowanej iteracji 3.1 — generator `scripts/build.py`, dane w `content/` i `data/`,
> testy w `tests/`. Aktualny opis wdrożenia, adresów, SEO, workflow, DNS, poczty i wycofania: **`docs/WDROZENIE.md`**.
> Domena nie jest jeszcze przełączona; codzienny workflow uruchamia się tylko ręcznie (Actions → „Aktualizacja i publikacja” → Run workflow).
> Poniższy opis dotyczy w części wcześniejszej wersji generatora.

Statyczna strona do samodzielnego hostowania, która sama dopisuje nowe teksty.
Nie ma bazy danych ani serwera aplikacji: Python generuje gotowy HTML do katalogu `dist/`.

## Dlaczego nie Journo Portfolio

- **Import się zepsuł.** Ostatni zaimportowany tekst jest z 24.03.2025, a strona autorska TP ma dziś 11 stron (ok. 500 pozycji). TP (Drupal) nie ma kanału RSS dla autora. Jest tylko ogólny `rss.xml` całego serwisu, więc import oparty na kanale nie ma się do czego podpiąć.
- **Jedna strona, jedna lista.** Nie ma miejsca na dydaktykę, badania, wystąpienia, projekty ani książki. Nie ma też wersji angielskiej.
- **Brak filtrów.** Nie da się szukać po temacie, roku ani współautorce. Brak danych strukturalnych dla wyszukiwarek, a do tego `meta robots: nofollow`.

## Co jest w nowej stronie

| Sekcja | PL | EN | Źródło treści |
|---|---|---|---|
| Start | `/pl/` | `/en/` | wszystko |
| Teksty (filtry: temat, redakcja, rok, z Agatą, wyszukiwarka) | `/pl/teksty/` | `/en/writing/` | **automat** + `content/publications_manual.yml` |
| Książki | `/pl/ksiazki/` | `/en/books/` | `content/books.yml` |
| Nauka i dydaktyka (zajęcia, zainteresowania, wykształcenie, nagrody, **prace z ORCID**) | `/pl/nauka/` | `/en/academic/` | `teaching.yml`, `research.yml`, `awards.yml`, **automat ORCID** |
| Wystąpienia (najbliższe/wcześniejsze, tematy dla organizatorów) | `/pl/wystapienia/` | `/en/speaking/` | `talks.yml` |
| Projekty | `/pl/projekty/` | `/en/projects/` | `projects.yml` |
| O mnie + notka do druku z przyciskiem „Kopiuj” | `/pl/o-mnie/` | `/en/about/` | `site.yml` |

Strona ma też `feed.xml` (RSS z całego dorobku), `sitemap.xml`, znaczniki `hreflang` i dane strukturalne Person (JSON-LD). Wybór wersji językowej działa automatycznie według języka przeglądarki.

## Automatyczny import (`scripts/update.py`)

1. **Tygodnik Powszechny.** Skrypt czyta `/autor/wojciech-brzezinski-139?page=N` i zatrzymuje się na pierwszej stronie bez nowości. Dla każdego nowego tekstu pobiera z artykułu `og:title`, `og:description`, `og:image`, `article:published_time`, autorów i numer wydania. Materiały partnerskie i promocyjne rozpoznaje sam i domyślnie ukrywa.
2. **Kanały RSS** (`content/sources.yml`). Substack jest już włączony. Jest też gotowy wpis na kanał autora w WordPressie (np. Academia PAN): uzupełnij adres i ustaw `enabled: true`.
3. **ORCID.** Publiczne API, wynik trafia do `data/orcid.json` i na stronę „Nauka”.

Tematy (AI, Big Tech, dezinformacja, cyber, kosmos, klimat, nauka, polityka) przypisują się same na podstawie słów kluczowych. Reguły są w `scripts/common.py`. Ręczne poprawki wpisujesz w `content/overrides.yml`: wyróżnienie, ukrycie, angielski tytuł lub zmiana tematów. Automat ich nie nadpisuje.

`data/articles.json` zawiera już ok. 100 tekstów z dwóch pierwszych stron listy TP i z Journo Portfolio. Daty i leady uzupełni pierwsze uruchomienie importu. Całe archiwum pobierzesz jednorazowo poleceniem `--full`.

## Dopisywanie innych źródeł

Masz cztery sposoby, od najprostszego:

1. **Pojedynczy link z GitHuba.** Actions → „Dodaj tekst” → Run workflow → wklej adres. Opcjonalnie podaj redakcję i zaznacz „poza głównym feedem”. Skrypt sam pobierze tytuł, lead, datę i zdjęcie, a strona opublikuje się sama.
2. **Lista linków.** Dopisz je w `content/to_import.txt`, po jednym w wierszu: `adres | Redakcja | main`. Przy następnym przebiegu każdy link zostanie pobrany i uzupełniony. Lokalnie to samo robi `python scripts/update.py --add ADRES --outlet "Redakcja"`.
3. **Strona autorska redakcji** (`author_pages` w `content/sources.yml`). Podajesz adres strony autora i wzorzec linków, które są twoimi tekstami. Dla stron budowanych w JavaScripcie (TVN24, Interia) wpisz `render: js`. Są już skonfigurowane TVN24 Premium i Tygodnik Interii.
4. **Kanał RSS** (`feeds` w `sources.yml`): Substack, WordPress i każda redakcja, która ma kanał autora.

**Główny feed a współprace.** Każde źródło, link i redakcja ma ustawienie `listing`. `main` oznacza, że teksty trafiają na listę i na stronę główną. `secondary` oznacza, że nie ma ich na liście, a redakcja pojawia się tylko w sekcji „Redakcje i współprace” (`content/outlets.yml`), z opisem i linkiem do strony autora. Tak jest ustawiona Zielona Interia.

## Uruchomienie lokalne

```bash
pip install -r requirements.txt
python scripts/update.py --full     # pierwszy raz: całe archiwum TP + daty i leady (ok. 10–15 min, z pauzami)
python scripts/build.py
python -m http.server -d dist 8000  # http://localhost:8000
```

## Hosting — wariant A: GitHub Pages (zero kosztów, zero serwera)

1. Załóż prywatne lub publiczne repozytorium i wgraj do niego ten katalog.
2. W repozytorium wejdź w Settings → Pages → Source i wybierz **GitHub Actions**.
3. Otwórz Actions → „Aktualizacja i publikacja” → Run workflow i zaznacz `full`. To pierwszy pełny import.
4. Podłącz domenę `wojtekbrzezinski.pl`: Settings → Pages → Custom domain, a u rejestratora domeny ustaw rekord CNAME lub A według instrukcji GitHuba.

Od tej chwili workflow działa codziennie o 6:17. Pobiera nowe teksty, zapisuje je w repozytorium (masz historię zmian) i publikuje stronę. Edycja dowolnego pliku w `content/` publikuje stronę od razu.

## Hosting — wariant B: Netlify + panel edycji

Netlify buduje stronę według `netlify.toml`. Panel `/admin` (Decap CMS) pozwala dodawać wystąpienia i teksty spoza automatu z przeglądarki. Wymaga włączenia Netlify Identity i Git Gateway. Codzienny import nadal robi GitHub Actions: w workflow usuń wtedy kroki `upload-pages-artifact` i `deploy`, bo commit z nowymi danymi sam uruchomi build na Netlify.

## Hosting — wariant C: własny serwer / VPS / Mac mini

Ustaw cron, np. `17 6 * * *  cd /ścieżka && python3 scripts/update.py && python3 scripts/build.py && rsync -a --delete dist/ /var/www/wojtekbrzezinski.pl/`. Strona to zwykłe pliki, więc wystarczy dowolny nginx lub Caddy.

## Do uzupełnienia przed publikacją

- `content/books.yml` — okładki (np. `static/krzemowa.jpg`, w polu `cover: assets/krzemowa.jpg`) i link do „Krzemowej Kompanii”.
- `content/talks.yml` — dokładna data debaty w Sejmie i kolejne wystąpienia.
- `content/publications_manual.yml` — teksty anglojęzyczne (Poland Today, WBJ) i z innych redakcji.
- `content/overrides.yml` — lista „Wybranych tekstów” i ich tytuły po angielsku.

## Uwaga o TP

Import czyta publiczne strony TP raz dziennie, z sekundową pauzą między zapytaniami. Pobiera tylko metadane, nie treść tekstów. Jeśli TP zmieni szablon strony autora, skrypt nic nie zepsuje: po prostu nie znajdzie nowych pozycji. Najtrwalsze rozwiązanie to poprosić redakcję o kanał RSS autora. W Drupalu to kilka minut pracy (widok taksonomii z formatem RSS). Wtedy wystarczy dopisać go w `sources.yml` jako zwykły feed.
