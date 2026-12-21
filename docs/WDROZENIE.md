# Wdrożenie strony — gałąź `wdrozenie`

Stan na 21.12.2026. Gałąź `wdrozenie` zawiera wersję produkcyjną zaakceptowanej iteracji 3.1. **Nic nie zostało opublikowane; domena nie jest przełączona.** Etapy oznaczone **[akceptacja]** wymagają zgody Wojtka.

## 0. Stan wdrożenia (21.12.2026)

- **Strona działa pod https://wojtekbrzezinski.pl** (GitHub Pages, workflow „Aktualizacja i publikacja”, zmienne `SITE_ORIGIN=https://wojtekbrzezinski.pl`, `BASE_PATH=/`, `PREVIEW=0`). Domena zweryfikowana na koncie WojtiB (TXT `_github-pages-challenge-WojtiB` — nie usuwać), Enforce HTTPS włączone.
- DNS w nazwa.pl (ręczna konfiguracja): A 185.199.108–111.153, AAAA 2606:50c0:8000–8003::153, CNAME `www` → `wojtib.github.io`, MX `10 mx1.improvmx.com` i `20 mx2.improvmx.com`, TXT `_atproto` (Bluesky — nie usuwać), CAA certum.pl i letsencrypt.org, SPF `v=spf1 mx a ~all`. Usunięto: A 139.59.202.84 i CNAME `www.journoportfolio.com` (Journo Portfolio) oraz MX `server967317.nazwa.pl` (pozostałość po dawnej usłudze — w nazwa.pl nie ma pakietu pocztowego).
- Poczta: **ImprovMX, darmowy plan** — `wojtek@wojtekbrzezinski.pl` przekazywany na prywatny Gmail (adres docelowy tylko w panelu ImprovMX). Wysyłka z adresu na domenie niedostępna w darmowym planie — odpowiedzi idą z Gmaila.
- Automatyczne aktualizacje włączone: codziennie 5:17 UTC, po zmianie `content/`, `static/`, `scripts/`, `tests/` na `main` i po workflow „Dodaj tekst”.
- Do zrobienia: Google Search Console (weryfikacja TXT, zgłoszenie sitemap.xml), test doręczenia poczty.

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

## 8. Wyniki testów (21.12.2026)

Lokalnie, na gałęzi `wdrozenie`:
- `tests/test_translate.py` — **25/25**: atrapa API z błędem 500, niepoprawnym JSON, odpowiedzią „OK” zamiast JSON, limitem 429, częściową odpowiedzią (błędne typy, obcy identyfikator), zbyt dużym zapytaniem 413 (dzielenie paczek), zmianą oryginału (`source_hash`), niekompletnym tłumaczeniem, ręcznym pustym `lead_en`, ukrytymi poradnikami Logo, materiałem sponsorowanym, brakiem tokenu. W każdym scenariuszu awarii poprzednie tłumaczenia zostają nienaruszone.
- `tests/test_site.py` — **27/27**: linki i zasoby, PL w korzeniu / EN pod `/en/`, canonical, wzajemne hreflang, JSON-LD (Person, Book, WebPage, CreativeWork), mapa strony, RSS (unikalne i stałe guid), determinizm budowy, stabilny lastmod (przebudowa po miesiącu nie zmienia lastmod tekstów), podgląd pod `/wojtekbrzezinski-strona/` z noindex, trwałość id i slugów (zmiana tytułu, zmiana adresu źródła, kolizje, dawne slugi → przekierowania PL i EN), odmowa zapisu przy utracie danych, zatrzymanie budowy bez trwałego sluga, daty wydarzeń RRRR i RRRR-MM.
- `tests/test_browser.py` — **24/24** na podglądzie (`/wojtekbrzezinski-strona/`) i **24/24** na wersji produkcyjnej (`/`): 15 stron × 5 szerokości bez poziomego przewijania, bez błędów JS, kroje z własnej domeny, archiwum z filtrem z adresu, przejście do tekstu, przełącznik języka, menu mobilne, 404.
- `scripts/validate.py` — 541 pozycji, 528 widocznych, 0 błędów.

**Rzeczywisty test API w GitHub Actions** (workflow `test-tlumacza.yml`, wynik w `reports/`): **GitHub Models nie działa dla tego konta** — endpoint `models.github.ai/inference/chat/completions` odpowiada `HTTP 200, text/plain, „OK”` zamiast odpowiedzi modelu. Tak samo odpowiada przy zapytaniu curl, oficjalnej akcji `actions/ai-inference@v2.1.1` i bibliotece `openai`, więc to nie błąd skryptu; ten sam objaw opisywały w grudniu 2026 inne repozytoria. Translator rozpoznaje ten przypadek, kończy po jednym zapytaniu, nie zmienia danych i zapisuje przyczynę w raporcie. Nowe teksty pokażą się wtedy w EN z polskim tytułem.

**Stan na 21.12.2026: tłumaczenie działa przez Google Gemini (darmowy plan, bez rozliczeń).** Konfiguracja: sekret `TRANSLATE_API_KEY` (klucz z Google AI Studio, projekt „Strona”), zmienne `TRANSLATE_ENDPOINT=https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` i `TRANSLATE_MODEL=gemini-flash-latest`. Klucz idzie w nagłówku `x-goog-api-key`. Odporność: przy HTTP 500/502/503/504 dwa ponowienia (10 s, 30 s), potem modele zapasowe `gemini-3.5-flash`, `gemini-3.1-flash-lite`, `gemini-3.5-flash-lite` (zmienna `TRANSLATE_FALLBACK_MODELS`); model niedostępny (404) → od razu następny. Przy każdym tłumaczeniu zapisuje się model, który je wykonał (`source: auto:<model>`). Test 21.12: 3/3 teksty przetłumaczone (`gemini-3.5-flash-lite`; `gemini-flash-latest` był przeciążony, `gemini-2.0-flash` wycofany, `gemini-2.5-flash` niedostępny dla nowych kont). Wynik w `reports/translate-api-test.json`. GitHub Models pozostaje domyślnym dostawcą w kodzie, gdy nie ustawiono zmiennych.


## 9. Nierozstrzygnięte fakty

1. ~~TVN24~~ — rozstrzygnięte: 2021–2024.
2. ~~Academia PAN~~ — rozstrzygnięte: od maja 2025 (na stronie „maj 2025–” / „May 2025–”).
3. ~~Studia magisterskie~~ — rozstrzygnięte: dziennikarstwo — Uniwersytet Jagielloński, stosunki międzynarodowe — Uniwersytet Civitas.
4. ~~Angielskie nazwy~~ — rozstrzygnięte: National Defense University (AON), Civitas University.
5. ~~Zielona Gruszka~~ — rozstrzygnięte: nagroda Małopolskiego Oddziału Stowarzyszenia Dziennikarzy RP (SDRP) dla młodych dziennikarzy (Radio Kraków, RMF24).
6. Grand Press 2023: potwierdzone w biogramie TP i CV; w archiwum Fundacji Grand Press nieodczytane — zostaje bez zmian.
7. ~~Wydawca „Stref cyberwojny”~~ — rozstrzygnięte: Oficyna 4eM.
8. **Okresy kursów:**
   - Civitas: uczysz od 2023 (potwierdzone); znane kursy są z lat 2025/26–2026/27 — kursy z lat 2023/24–2024/25 do uzupełnienia, jeśli mają być na stronie.
   - „Digital Disinformation”: 2025/26 (semestr letni, wcześniejsza edycja) i 2026/27 (semestr zimowy) — zgodne z Twoimi informacjami, do potwierdzenia, że edycja letnia 2025/26 to pierwsza.
   - Kurs UJ: nazwa w programie „Media a nauka”, w kalendarzu „Nauka a Media”, w Twoich materiałach „Nauka i media”; na stronie nazwa z programu.
9. Cykl „WybierAI: algorytmy demokracji”: odcinki 2–6 rozpoznane po oznaczeniu redakcji („WybierAI odc. N”); tekst „Algorytmy demokracji 2023. Kto zdecyduje za niezdecydowanych” jest w cyklu, ale bez numeru odcinka w źródle — nie dopisuję numeru 1.

## 10. Brakujące dane i materiały

- Książki: data, ISBN i liczba stron „Co to będzie?” i „Stref cyberwojny”; recenzje, wywiady, spotkania autorskie, fragmenty.
- Przekład KSJ Science Editing Handbook: status publikacji, rola, adres.
- „Horyzont zdarzeń”: okres emisji. „Miłego antropocenu!”: linki do platform; zgoda TP na grafikę cyklu.
- Gościnne wystąpienia: decyzja o nagraniach z YouTube (Sekielski Brothers Studio ×2, „Lepiej nie mówić” #113, Onet Rano, zapowiedzi Oficyny 4eM).
- Wystąpienia: daty Wiosennej Szkoły; data i temat Cyber-Wawer; temat wystąpienia na konferencji Tygodnika Trzeciego Wieku; ewentualne nagrania.
- Teksty: przegląd tłumaczeń maszynowych; wyjątki od reguły współautorstwa (np. Michał Kuźmiński); decyzja o klasyfikacji form; teksty spoza automatu (Poland Today, Warsaw Business Journal).
- Zdjęcia: zgoda autorów potwierdzona; do akceptacji tylko brzmienie zasad wykorzystania (`content/bios.yml`).
- Poczta `wojtek@wojtekbrzezinski.pl` (punkt 7) — przed publikacją adresu.
- Dostęp do Google Search Console (inwentarz starych adresów).
