# Wdrożenie strony — gałąź `wdrozenie`

Stan na 21.12.2026. Gałąź `wdrozenie` zawiera wersję produkcyjną zaakceptowanej iteracji 3.1. **Nic nie zostało opublikowane; domena nie jest przełączona.** Etapy oznaczone **[akceptacja]** wymagają zgody Wojtka.

## 1. Co jest w gałęzi

| Element | Plik |
|---|---|
| Generator produkcyjny (wygląd i treści 1:1 z iteracji 3.1) | `scripts/build.py` → `dist/` |
| Style, skrypt archiwum, kroje pisma (z własnej domeny), zdjęcia, okładki | `static/` |
| Import (TP, TVN24, Tygodnik Interii, Substack, ręczne linki) | `scripts/update.py` |
| Tłumaczenie nowych tekstów (GitHub Models, darmowy limit) | `scripts/translate_en.py` |
| Trwałe id i slugi | `scripts/ids.py`, `common.assign_ids` |
| Jedna reguła widoczności (importer, translator, generator, RSS, mapa strony) | `common.is_visible` |
| Walidacja danych przed publikacją | `scripts/validate.py` |
| Raport przebiegu (także częściowe awarie) | `scripts/report.py`, `data/import_report.json`, `data/translate_report.json` |
| Testy | `tests/test_translate.py`, `tests/test_site.py`, `tests/test_browser.py` |
| Codzienny workflow | `.github/workflows/update.yml` |
| Jednorazowy test API tłumacza | `.github/workflows/test-tlumacza.yml` |

Usunięte: stary generator z szablonami Jinja (`templates/`), workflow `dane-projekt.yml` (służył tylko prototypowi). Prototyp zostaje w `design/iteracja-3.1/` do porównań.

## 2. Adresy

- PL w korzeniu: `/`, `/o-mnie/`, `/teksty/`, `/teksty/<slug>/`, `/ksiazki/<slug>/`, `/nauka/`, `/wystapienia/`, `/audio-i-wideo/<cykl>/`, `/kontakt/`.
- EN pod `/en/`: `/en/about/`, `/en/writing/<slug>/`, `/en/books/<slug>/`, `/en/research-teaching/`, `/en/speaking/`, `/en/audio-video/<series>/`, `/en/contact/`.
- **Trwałe id** (`p-` + skrót adresu źródła) i **slug** zapisane raz w `data/articles.json`. Zmiana tytułu w redakcji nie zmienia adresu. Kolizje: `-2`, `-3`… (najstarszy tekst bez sufiksu).
- **Zmiana adresu źródła** (redakcja przeniosła tekst): importer rozpoznaje ten sam tekst po redakcji, tytule i dacie, przenosi stary adres do `url_aliases`, id i slug zostają.
- **Zmiana sluga ręcznie:** nowy slug w polu `slug`, stary dopisany do `slug_aliases` → generator tworzy w starym miejscu stronę przekierowania (PL i EN).
- **Inne przekierowania:** `content/redirects.yml` (lista `- { from: stara/sciezka, to: nowa/sciezka }`).
- **Przekierowania na GitHub Pages to strony HTML** z `<meta http-equiv="refresh">`, `rel=canonical` i przekierowaniem w JavaScripcie. GitHub Pages nie wysyła prawdziwych odpowiedzi HTTP 301 — dla wyszukiwarek to słabszy sygnał niż 301, ale wystarczający przy małej liczbie starych adresów.
- Podgląd działa pod ścieżką repozytorium (`BASE_PATH=/wojtekbrzezinski-strona/`), produkcja w korzeniu (`BASE_PATH=/`) — ten sam kod, zmienne repozytorium.

## 3. SEO, mapa strony, RSS

- Każda strona: `<title>`, `meta description`, `rel=canonical` (pełny adres strony), wzajemne `hreflang` pl/en/x-default, Open Graph, Twitter Card, link do RSS.
- JSON-LD: `WebPage` na każdej stronie; `Person` na stronie głównej i „O mnie” (`sameAs`: LinkedIn, Substack, ORCID, strona autora TP); `Book` (ISBN, wydawca, data, okładka) na stronach książek; `CreativeWork` / `PodcastEpisode` na stronach tekstów — z adresem oryginału w redakcji, bez udawania pełnej publikacji.
- `sitemap.xml`: wszystkie strony obu wersji z `xhtml:link` do drugiej wersji. **`lastmod` zmienia się tylko wtedy, gdy zmieniła się treść strony** (odcisk w `data/lastmod.json`; zmiana adresu podglądu i roku w stopce nie liczy się jako zmiana).
- RSS: `feed.xml` (PL) i `en/feed.xml` (angielskie tytuły i streszczenia), 50 najnowszych pozycji; `guid` = trwałe id publikacji (`tag:wojtekbrzezinski.pl,2026:p-…`) — nie zmienia się przy zmianie tytułu, sluga ani adresu; `lastBuildDate` = data najnowszej pozycji (nie data budowy).
- `robots.txt` z adresem mapy strony; w podglądzie `Disallow: /` i `noindex` na każdej stronie.
- Kroje pisma z własnej domeny (bez żądań do Google Fonts).
- Do zrobienia później: miniatura nagrania z YouTube nadal ładuje się z serwerów Google (`img.youtube.com`).

## 4. Codzienny workflow (`update.yml`)

1. Import — awaria jednego źródła nie przerywa przebiegu, trafia do raportu. Zapis archiwum jest atomowy i **odmawia zapisu, jeśli zniknęłoby ponad 2% dotychczasowych pozycji**.
2. Tłumaczenie nowych tekstów (GitHub Models, darmowy limit, token Actions). Błędy API, zły JSON, limit — raport, bez przerywania.
3. Trwałe id i slugi dla nowych pozycji.
4. Walidacja danych (duplikaty id/slugów/adresów, typy pól, daty, liczba widocznych publikacji, poprawność YAML) — błąd = brak publikacji.
5. Budowa `dist/`.
6. Testy przed publikacją: `test_site.py` (linki, canonical/hreflang, JSON-LD, mapa strony, RSS, trwałość adresów, determinizm, lastmod) i `test_browser.py` (5 szerokości, błędy JS, archiwum, przełącznik języka, menu, 404). Błąd = brak publikacji; zostaje poprzednia wersja strony.
7. Zapis zmienionych danych w repozytorium (commit bota).
8. `dist/build.json` z SHA commita danych — opublikowana strona odpowiada dokładnie tej wersji danych.
9. Raport w podsumowaniu przebiegu (źródła ✅/❌, tłumaczenia, ostrzeżenia `::warning`).
10. Publikacja artefaktu na GitHub Pages.

`concurrency: strona` — dwa przebiegi nigdy nie działają jednocześnie.

## 5. Wycofanie wdrożenia

- **Strona do poprzedniej wersji:** Actions → „Aktualizacja i publikacja” → Run workflow → `rollback_ref` = SHA commita, z którego ma być zbudowana strona (np. z `build.json` poprzedniej wersji albo z historii `data/`). Przebieg pomija import i tłumaczenie, buduje, testuje i publikuje tę wersję.
- **Błędne dane:** `git revert` commita bota „Dane: aktualizacja …” → workflow sam opublikuje stronę.
- **Domena:** cofnięcie rekordów DNS (punkt 6) przywraca poprzedni stan; przed przełączeniem domena wskazuje na nieaktywne Journo Portfolio, więc nie ma czego tracić.
- **Całkowite wstrzymanie:** Actions → workflow → Disable workflow (strona zostaje w ostatniej wersji) albo Settings → Pages → Unpublish.

## 6. DNS i domena (nazwa.pl) — **[akceptacja]**

Kolejność:
1. **Podgląd:** scalenie `wdrozenie` do `main` **[akceptacja]**, Settings → Pages → Source: *GitHub Actions*, uruchomienie workflow. Strona pod `https://wojtib.github.io/wojtekbrzezinski-strona/` z `noindex`.
2. **Weryfikacja domeny w GitHubie:** GitHub → Settings (konto) → Pages → Add a domain → `wojtekbrzezinski.pl` → GitHub poda rekord TXT `_github-pages-challenge-wojtib` — dodać go w panelu nazwa.pl (Domeny → Strefa DNS).
3. **Odpięcie domeny w Journo Portfolio** (ustawienia domeny w Journo Portfolio).
4. **Rekordy w nazwa.pl** (strefa DNS `wojtekbrzezinski.pl`):
   - A `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - AAAA `@` → `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
   - CNAME `www` → `wojtib.github.io` (bez nazwy repozytorium)
   - usunąć dotychczasowe rekordy A/CNAME wskazujące na Journo Portfolio (nie ruszać rekordów MX/TXT poczty).
5. **Repozytorium:** Settings → Pages → Custom domain: `wojtekbrzezinski.pl`; zmienne Actions: `SITE_ORIGIN=https://wojtekbrzezinski.pl`, `BASE_PATH=/`, `PREVIEW=0`; uruchomić workflow (generator utworzy plik `CNAME`). Po wystawieniu certyfikatu: **Enforce HTTPS** (do 24 godzin).
6. **Google Search Console:** dodać domenę (weryfikacja rekordem TXT w nazwa.pl), zgłosić `https://wojtekbrzezinski.pl/sitemap.xml`, po tygodniu przejrzeć błędy 404 i dopisać brakujące przekierowania do `content/redirects.yml`.

Adresy IP i rekordy według dokumentacji GitHub Pages („Managing a custom domain for your GitHub Pages site”), stan z 12.11.2026 — sprawdzić ponownie w dniu przełączenia.

## 7. Poczta `wojtek@wojtekbrzezinski.pl`

Strona na GitHub Pages nie obsługuje poczty — potrzebna jest osobna usługa. Rekordy poczty (MX, SPF, DKIM) nie kolidują z rekordami strony.

Do decyzji **[akceptacja]**:
- **A. Poczta w nazwa.pl** — jeśli domena ma tam pakiet z pocztą: panel nazwa.pl → Poczta → utworzenie skrzynki; nazwa.pl sama ustawia MX. Pełna skrzynka (odbiór i wysyłka), zwykle płatna.
- **B. Bezpłatne przekierowanie na Gmail** (np. Forward Email w darmowym planie: tylko przekazywanie przychodzących, bez wysyłki z tego adresu). Wysyłanie z `wojtek@…` wymagałoby serwera SMTP — w darmowym wariancie odpowiada się z Gmaila.
- **C. Google Workspace / inny dostawca** — pełna skrzynka, płatna.

Po wyborze, w strefie DNS nazwa.pl:
- MX — według instrukcji wybranej usługi;
- TXT `@` SPF, np. `v=spf1 include:<serwer dostawcy> ~all` (dokładną wartość podaje dostawca; tylko jeden rekord SPF);
- DKIM — rekord TXT/CNAME podany przez dostawcę;
- TXT `_dmarc` → `v=DMARC1; p=none; rua=mailto:wojtek@wojtekbrzezinski.pl` (na początek tylko raporty).

Test: wysłać wiadomość z innego konta, sprawdzić nagłówki (SPF/DKIM `pass`). **Dopóki skrzynka nie działa, adres na stronie nie powinien trafić do produkcji.**

## 8. Wyniki testów (21.12.2026, lokalnie)

- `tests/test_translate.py` — 24/24 (atrapa API: błąd 500, zły JSON, limit 429, częściowa odpowiedź z błędnymi typami i obcym id, zbyt duże zapytanie 413 z dzieleniem paczek, zmiana oryginału, niekompletne tłumaczenie, ręczne puste `lead_en`, ukryte poradniki Logo, materiały sponsorowane, brak tokenu).
- `tests/test_site.py` — 27/27 (linki, canonical, hreflang, JSON-LD, mapa strony, RSS, determinizm, lastmod, podgląd pod ścieżką repozytorium, trwałość id/slugów przy zmianie tytułu, adresu źródła, kolizjach, aliasach; ochrona przed utratą danych; daty RRRR i RRRR-MM).
- `tests/test_browser.py` — 24/24 na podglądzie pod `/wojtekbrzezinski-strona/`.
- Rzeczywisty test API GitHub Models: workflow `test-tlumacza.yml` (wynik w `reports/` na gałęzi `wdrozenie`).
