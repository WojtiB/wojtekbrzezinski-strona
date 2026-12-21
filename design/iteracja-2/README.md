# Strona autorska — makiety, iteracja 2

Statyczne makiety HTML trzech kierunków graficznych strony wojtekbrzezinski.pl. Każdy plik otwiera się samodzielnie w przeglądarce (fonty z Google Fonts, obrazy z `assets/`, style z `css/`). Spis plansz: `index.html`.

To są makiety, nie działająca strona. Działający generator jest w katalogu głównym repozytorium (`scripts/build.py`, `templates/`, `static/`). Wybrany kierunek trzeba będzie przenieść do `templates/` i `static/style.css`.

## Brief (skrót)

- Strona to platforma autorska z sześcioma obszarami: dziennikarstwo, książki, dydaktyka, badania, wystąpienia i konferencje, podcasty i inne formaty. Wspólny mianownik: nauka, technologia, społeczeństwo.
- Identyfikacja to nazwisko „Wojciech Brzeziński”, a pod nim, znacznie mniejsze, stałe zdanie:
  - PL: „Zajmuję się nauką, technologią i tym, jak zmieniają nasze społeczeństwo.”
  - EN: “I explore science, technology, and how they shape our society.”
  - Opcjonalnie drobna linia „Dziennikarz · Autor · Wykładowca”. Każda plansza `*-system.html` pokazuje oba warianty.
- Bez programowych deklaracji, dużych przycisków CTA, liczników osiągnięć, kart, ikon i zaokrągleń. Ton ma być elegancki, dojrzały i przyjazny, bez akademickiej sztywności.
- Strona główna działa jak żywa publikacja: wspólne „Aktualności” (teksty, książki, wystąpienia, projekty badawcze, dydaktyka, podcasty) plus jedna wyróżniona pozycja.
- Odbiorcy: czytelnicy, studenci, redakcje, organizatorzy konferencji, partnerzy badawczy, uczelnie, partnerzy zagraniczni. Pełne wersje PL i EN. Materiały tylko po polsku są oznaczone (`PL` / `PL only` / „in Polish”).

## Zasada nadrzędna dotycząca treści

Nie wymyślać osiągnięć, afiliacji, dat ani projektów badawczych. Wszystko, czego autor nie potwierdził, jest oznaczone przerywaną ramką „przykład” / “sample” (klasa `.sample` + `.tag-sample`). Prawdziwe dane pochodzą z `content/*.yml` i `data/articles.json` w tym repozytorium.

## Kierunki

| | H · Kadr (główny) | B · Laboratorium | Hybryda H+G · Pracownia |
|---|---|---|---|
| Kroje | Instrument Serif + Instrument Sans | Archivo (400–800) | Spectral + IBM Plex Sans |
| Tło / tekst | #EFEDE8 / #1B1A17 | #F6F6F3 / #111111 | #FDFCFA / #1C1C1A, panel #1F3B36 |
| Akcent | oliwka #4B5A24 | kobalt #2140E8 | zieleń linków #1F5249, mosiądz #E3C79A, bordo #7A2E2A |
| Układ | szerokie marginesy, zdjęcie 4:5 obok nazwiska, ciemna stopka ze skrótami dla odbiorców | siatka 12 kolumn, aktualności jako spis (data · rodzaj · tytuł · redakcja), obszary 01–06 | stały panel boczny z nawigacją w grupach: Dorobek / Nauka / Spotkania; ścieżki „Szukasz czegoś konkretnego?” |
| Styl | `css/kadr.css` (klasa `.k`) | `css/lab.css` (klasa `.b`) | `css/pracownia.css` (klasa `.p`) |

Kontrast wszystkich kolorów tekstu sprawdzony wg WCAG 2.1 (AA lub lepiej). Szczegóły są na planszach `*-system.html`.

## Architektura informacji

- Kadr: Teksty · Książki · Nauka (badania + dydaktyka) · Wystąpienia · Podcasty · O mnie | Kontakt · EN
- Laboratorium: Teksty · Książki · Badania · Dydaktyka · Wystąpienia · Podcasty | O mnie · Kontakt · EN
- Pracownia: Dorobek (Teksty, Książki, Podcasty i media) · Nauka (Badania, Dydaktyka) · Spotkania (Wystąpienia, Współpraca) · O mnie · Kontakt · PL/EN

## Plansze w każdym kierunku

strona główna (desktop, 1280 px) · telefon (390 px) · archiwum tekstów · książki · badania lub dydaktyka · wystąpienia i współpraca · system typograficzny i paleta. Jedna podstrona w każdym kierunku jest po angielsku (`*-en.html`).

## Uwagi techniczne

- Makiety mają stałą szerokość (desktop 1280 px, telefon 390 px); to nie jest jeszcze responsywny CSS.
- `assets/portrait-bw.jpg` to wersja czarno-biała zdjęcia z `static/portrait.jpg`.
- Miniatura wideo z Sejmu jest zaślepką. Na stronie będzie pobierana z YouTube (`https://www.youtube.com/watch?v=DCudkozuQns`).
