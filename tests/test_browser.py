#!/usr/bin/env python3
"""Test przeglądarkowy zbudowanej strony (Playwright, Chromium).

python tests/test_browser.py DIST [BASE_PATH]
Serwuje DIST pod BASE_PATH (np. /wojtekbrzezinski-strona/ jak podgląd GitHub Pages) i sprawdza:
brak błędów JS, kroje z własnej domeny, brak żądań do zewnętrznych serwerów czcionek, brak poziomego przewijania
(320/390/768/1024/1440), archiwum z filtrami z adresu, przejście do strony tekstu, przełącznik języka, menu mobilne, 404.
"""
import functools
import http.server
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

DIST = Path(sys.argv[1]).resolve()
BASE = "/" + (sys.argv[2] if len(sys.argv) > 2 else "/").strip("/") + "/"
BASE = "/" if BASE == "//" else BASE
RES = []


def check(name, cond, detail=""):
    RES.append((name, bool(cond)))
    print(("OK   " if cond else "FAIL ") + name + (f" — {str(detail)[:300]}" if detail and not cond else ""))


def main():
    root = Path(tempfile.mkdtemp())
    target = root / BASE.strip("/") if BASE != "/" else root / "site"
    if BASE == "/":
        root = DIST
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(DIST, target)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    O = f"http://127.0.0.1:{srv.server_address[1]}{BASE}"

    pages = ["", "o-mnie/", "teksty/", "ksiazki/", "ksiazki/krzemowa-kompania/", "nauka/", "wystapienia/", "audio-i-wideo/",
             "audio-i-wideo/milego-antropocenu/", "kontakt/", "en/", "en/about/", "en/writing/", "en/books/co-to-bedzie/", "en/speaking/"]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in (320, 390, 768, 1024, 1440):
            pg = b.new_page(viewport={"width": w, "height": 900})
            errs, ext = [], []
            pg.on("pageerror", lambda ex: errs.append(str(ex)))
            pg.on("request", lambda r: ext.append(r.url) if "fonts.g" in r.url else None)
            over = []
            for path in pages:
                pg.goto(O + path, wait_until="networkidle")
                if pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"):
                    over.append(path)
            check(f"{w}px: brak poziomego przewijania ({len(pages)} stron)", not over, over)
            check(f"{w}px: brak błędów JavaScript", not errs, errs[:3])
            check(f"{w}px: brak żądań do Google Fonts", not ext, ext[:2])
            if w == 1440:
                fonts = pg.evaluate("Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family)")
                check("kroje Instrument załadowane z własnej domeny", any("Instrument Serif" in f for f in fonts)
                      and any("Instrument Sans" in f for f in fonts), fonts)
            pg.close()

        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda ex: errs.append(str(ex)))
        pg.goto(O + "teksty/?topic=ai", wait_until="networkidle")
        rows = pg.locator(".results .arow").count()
        check("archiwum: lista z filtrem tematu z adresu", rows > 0)
        href = pg.locator(".results .arow a.t").first.get_attribute("href")
        check("archiwum: link do tekstu w formacie /teksty/<slug>/", href and href.startswith(BASE + "teksty/") and href.endswith("/"), href)
        pg.locator(".results .arow a.t").first.click()
        pg.wait_for_load_state("networkidle")
        check("strona tekstu otwiera się z listy", pg.locator("h1.article-title").count() == 1, pg.url)
        pg.locator(".lang-switch a").first.click()
        pg.wait_for_load_state("networkidle")
        check("przełącznik języka: ten sam tekst w EN", "/en/writing/" in pg.url, pg.url)
        pg.goto(O + "en/writing/", wait_until="networkidle")
        check("archiwum EN: lista się renderuje", pg.locator(".results .arow").count() > 0)
        pg.goto(O + "nie-ma-takiej-strony/")
        pg.goto(O + "404.html", wait_until="networkidle")
        check("strona 404 z wyszukiwarką", pg.locator("form[role=search] input[name=q]").count() == 1)
        check("brak błędów JS w scenariuszach", not errs, errs[:3])
        m = b.new_page(viewport={"width": 390, "height": 800})
        m.goto(O, wait_until="networkidle")
        m.locator(".menu-btn").click()
        check("menu mobilne otwiera się", m.locator(".menu-btn").get_attribute("aria-expanded") == "true")
        b.close()
    srv.shutdown()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} testów przeglądarkowych zaliczonych ({O})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
