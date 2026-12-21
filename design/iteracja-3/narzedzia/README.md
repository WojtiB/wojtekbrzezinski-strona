# Narzędzia prototypu

- `build_prototyp.py REPO OUT` — generuje 24 strony prototypu z `content/*.yml` i `data/articles.json` (np. `python3 build_prototyp.py . design/iteracja-3/prototyp` z katalogu głównego repozytorium). Style i skrypty: `prototyp/style.css`, `prototyp/app.js`.
- `test_szerokosci.py KATALOG ZRZUTY STRONY SZEROKOŚCI PALETA` — Playwright: zrzuty, poziome przewijanie, błędy JS, obrazy, odsyłacze. Kroje Instrument podawane lokalnie (ścieżka w skrypcie).
- `test_interakcji.py` — uruchamiany z katalogu `prototyp/`: filtry archiwum, menu, paleta, przełącznik języka.

Wymagania: Python 3, PyYAML, Playwright (Chromium).
