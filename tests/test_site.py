#!/usr/bin/env python3
"""Testy generatora produkcyjnego i trwałości adresów (bez przeglądarki).

python tests/test_site.py            — pełny zestaw na kopii repozytorium
Sprawdza: wewnętrzne linki, canonical i wzajemne hreflang, mapę strony, RSS, JSON-LD, noindex w podglądzie,
podgląd pod ścieżką repozytorium, determinizm budowy, stabilność lastmod i guid, trwałość slugów i id
(zmiana tytułu, zmiana adresu źródła, kolizje, dawne slugi → przekierowania), daty wydarzeń RRRR / RRRR-MM.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RES = []


def check(name, cond, detail=""):
    RES.append((name, bool(cond)))
    print(("OK   " if cond else "FAIL ") + name + (f" — {str(detail)[:300]}" if detail and not cond else ""))


def copy_repo(tmp):
    for d in ("scripts", "content", "data", "static"):
        shutil.copytree(REPO / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))


def build(tmp, out, **env):
    # testy nie dziedziczą ustawień podglądu z workflow (PREVIEW, BASE_PATH, SITE_ORIGIN, LASTMOD_WRITE)
    base = {k: v for k, v in os.environ.items() if k not in ("PREVIEW", "BASE_PATH", "SITE_ORIGIN", "LASTMOD_WRITE", "GITHUB_SHA")}
    e = dict(base, PYTHONPATH="", PROTO_TODAY=env.pop("today", "2026-12-21"), **env)
    r = subprocess.run([sys.executable, str(tmp / "scripts/build.py"), str(out)], env=e, capture_output=True, text=True, cwd=tmp)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    return r.stdout


def pages(out):
    return {str(p.relative_to(out)): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def links_ok(out, base):
    bad = []
    for rel, h in pages(out).items():
        for m in re.finditer(r'(?:href|src)="([^"#?]+)', h):
            u = m.group(1)
            if not u.startswith(base) or u.startswith("//"):
                continue
            p = out / u[len(base):]
            if u.endswith("/"):
                p = p / "index.html"
            if not p.exists():
                bad.append((rel, u))
    return bad


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        copy_repo(tmp)
        prod, prod2, prev = tmp / "dist", tmp / "dist2", tmp / "preview"
        print(build(tmp, prod, SITE_ORIGIN="https://wojtekbrzezinski.pl", BASE_PATH="/").strip())
        P = pages(prod)

        # --- Academia PAN: tylko zweryfikowane autorstwo
        sys.path.insert(0, str(tmp / "scripts"))
        from common import is_visible, visibility_rules
        rules = visibility_rules()
        academy = [a for a in json.loads((tmp / "data/articles.json").read_text()) if a.get("outlet") == "Academia PAN"]
        verified = [a for a in academy if a.get("authorship_verified") is True]
        check("Academia PAN: podpisane publikacje widoczne, niezweryfikowane ukryte", bool(verified) and all(is_visible(a, rules) and not is_visible(dict(a, authorship_verified=False), rules) for a in verified))
        sys.path.pop(0)
        for lang, page_path in (("pl", "teksty/index.html"), ("en", "en/writing/index.html")):
            match = re.search(r'src="/(assets/teksty-' + lang + r'-[0-9a-f]{16}\.js)"', P[page_path])
            data_file = prod / match.group(1) if match else None
            payload = data_file.read_text() if data_file and data_file.exists() else ""
            check(f"Academia PAN {lang}: wersjonowany indeks zawiera wszystkie podpisane teksty",
                  bool(payload) and all(a["slug"] in payload for a in verified))

        # --- linki, pliki
        bad = links_ok(prod, "/")
        check("produkcja: wszystkie wewnętrzne linki i zasoby istnieją", not bad, bad[:5])
        check("produkcja: PL w korzeniu, EN pod /en/", (prod / "teksty/index.html").exists() and (prod / "en/writing/index.html").exists()
              and not (prod / "pl").exists())
        check("produkcja: CNAME, robots z mapą strony, 404, .nojekyll", (prod / "CNAME").read_text().strip() == "wojtekbrzezinski.pl"
              and "Sitemap: https://wojtekbrzezinski.pl/sitemap.xml" in (prod / "robots.txt").read_text()
              and (prod / "404.html").exists() and (prod / ".nojekyll").exists())
        check("produkcja: brak noindex na stronach", not any('content="noindex, nofollow"' in h for r, h in P.items() if r != "404.html"))
        check("produkcja: brak śladów prototypu i Google Fonts", not any("Prototyp" in h or "fonts.googleapis" in h for h in P.values()))

        # --- język gościnnych wystąpień
        av_pl, av_en = P["audio-i-wideo/index.html"], P["en/audio-video/index.html"]
        for video in ("rwkiafIyan0", "YrLRfgWqELw"):
            url = f"https://www.youtube.com/watch?v={video}"
            needle = f'href="{url}"'
            pl_row = next((row for row in av_pl.split('<div class="dated">') if needle in row), "")
            en_row = next((row for row in av_en.split('<div class="dated">') if needle in row), "")
            check(f"TVP World {video}: PL i EN, prawidłowy język",
                  f'{needle} lang="en"' in pl_row and "Po angielsku" in pl_row
                  and needle in en_row and "In English" in en_row and "In Polish" not in en_row)

        # --- canonical i hreflang
        probs = []
        for rel, h in P.items():
            if rel == "404.html" or "http-equiv=\"refresh\"" in h:
                continue
            can = re.search(r'<link rel="canonical" href="([^"]+)"', h)
            hl = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', h))
            want = "https://wojtekbrzezinski.pl/" + rel[:-len("index.html")]
            if not can or can.group(1) != want:
                probs.append((rel, "canonical", can and can.group(1)))
                continue
            if set(hl) != {"pl", "en", "x-default"} or want not in hl.values():
                probs.append((rel, "hreflang", hl))
                continue
            other = hl["en"] if hl["pl"] == want else hl["pl"]
            o = P.get(other.replace("https://wojtekbrzezinski.pl/", "") + "index.html")
            if not o or f'hreflang="pl" href="{hl["pl"]}"' not in o or f'hreflang="en" href="{hl["en"]}"' not in o:
                probs.append((rel, "hreflang nie wzajemny", other))
        check("canonical = adres strony; hreflang pl/en/x-default wzajemne", not probs, probs[:4])

        # --- JSON-LD
        ld_err, types = [], set()
        for rel, h in P.items():
            for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
                try:
                    for x in json.loads(m.group(1)):
                        types.add(x["@type"])
                except Exception as ex:  # noqa: BLE001
                    ld_err.append((rel, str(ex)))
        check("JSON-LD poprawny", not ld_err, ld_err[:3])
        check("JSON-LD: Person, Book, WebPage, CreativeWork", {"Person", "Book", "WebPage", "CreativeWork"} <= types, types)

        # --- mapa strony
        sm = ET.parse(prod / "sitemap.xml").getroot()
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [u.find("s:loc", ns).text for u in sm.findall("s:url", ns)]
        missing = [l for l in locs if not (prod / l.replace("https://wojtekbrzezinski.pl/", "") / "index.html").exists()]
        check("mapa strony: poprawny XML, wszystkie adresy istnieją", locs and not missing, missing[:3])
        check("mapa strony: obie wersje językowe", any("/en/writing/" in l for l in locs) and any("/teksty/" in l for l in locs))

        # --- RSS
        for f in ("feed.xml", "en/feed.xml"):
            ch = ET.parse(prod / f).getroot().find("channel")
            g = [i.find("guid").text for i in ch.findall("item")]
            check(f"RSS {f}: poprawny XML, unikalne guid", g and len(g) == len(set(g)))

        # --- determinizm i lastmod
        lm1 = json.loads((tmp / "data/lastmod.json").read_text())
        build(tmp, prod2, SITE_ORIGIN="https://wojtekbrzezinski.pl", BASE_PATH="/")
        diff = [r for r, h in pages(prod2).items() if P.get(r) != h]
        check("ta sama wersja danych → identyczna strona", not diff, diff[:3])
        build(tmp, prod2, SITE_ORIGIN="https://wojtekbrzezinski.pl", BASE_PATH="/", today="2027-01-20")
        lm2 = json.loads((tmp / "data/lastmod.json").read_text())
        changed = [k for k in lm1 if lm1[k] != lm2.get(k)]
        check("przebudowa po miesiącu: lastmod tekstów bez zmian", not any(k.startswith("teksty/") for k in changed), changed[:5])
        check("lastmod zmienia się tylko dla stron z nową treścią (np. „Teraz i wkrótce”)", set(changed) <= {"", "en/", "wystapienia/", "en/speaking/",
              "nauka/", "en/research-teaching/"}, changed)

        # --- podgląd pod ścieżką repozytorium
        build(tmp, prev, SITE_ORIGIN="https://wojtib.github.io", BASE_PATH="/wojtekbrzezinski-strona/", PREVIEW="1", LASTMOD_WRITE="0")
        PV = pages(prev)
        bad = links_ok(prev, "/wojtekbrzezinski-strona/")
        check("podgląd: linki pod /wojtekbrzezinski-strona/ działają", not bad, bad[:5])
        check("podgląd: noindex wszędzie, robots blokuje, bez CNAME", all("noindex" in h for h in PV.values())
              and "Disallow: /" in (prev / "robots.txt").read_text() and not (prev / "CNAME").exists())
        check("podgląd: lastmod niezależny od adresu podglądu", json.loads((tmp / "data/lastmod.json").read_text()) == lm2)

        # --- trwałość adresów
        sys.path.insert(0, str(tmp / "scripts"))
        import common  # noqa: E402
        arts = json.loads((tmp / "data/articles.json").read_text())
        a0 = next(a for a in arts if "tygodnikpowszechny" in a["url"] and a.get("lead"))
        old_slug, old_id, old_title = a0["slug"], a0["id"], a0["title"]
        a0["title"] = "Zupełnie nowy tytuł po zmianie w redakcji"
        # zmiana adresu źródła: nowy wpis z importu z tym samym tytułem i datą
        a1 = next(a for a in arts if a is not a0 and a.get("date") and a.get("title"))
        moved = {"url": a1["url"] + "-nowy-adres", "title": a1["title"], "date": a1["date"], "outlet": a1["outlet"], "lead": a1.get("lead")}
        hit = common.find_moved(arts, moved)
        check("zmiana adresu źródła rozpoznana (redakcja + tytuł + data)", hit is a1)
        # kolizja: dwa nowe teksty o identycznym tytule
        arts.append({"url": "https://example.org/x1", "title": old_title, "date": "2026-12-20", "outlet": "Tygodnik Powszechny", "kind": "article", "lang": "pl"})
        arts.append({"url": "https://example.org/x2", "title": old_title, "date": "2026-12-21", "outlet": "Tygodnik Powszechny", "kind": "article", "lang": "pl"})
        common.assign_ids(arts)
        x1, x2 = arts[-2], arts[-1]
        check("zmiana tytułu nie zmienia sluga ani id", a0["slug"] == old_slug and a0["id"] == old_id)
        check("kolizja slugów: kolejne sufiksy -2, -3", x1["slug"] != old_slug and x2["slug"] != x1["slug"]
              and x1["slug"].startswith(old_slug) and x2["slug"].startswith(old_slug), (x1["slug"], x2["slug"]))
        # ręczna zmiana sluga z aliasem → przekierowanie
        a0["slug_aliases"] = [old_slug]
        a0["slug"] = old_slug + "-poprawiony"
        common.atomic_write_json(tmp / "data/articles.json", arts)
        common.ARTICLES = tmp / "data/articles.json"
        build(tmp, prod2, SITE_ORIGIN="https://wojtekbrzezinski.pl", BASE_PATH="/", LASTMOD_WRITE="0")
        rp = prod2 / "teksty" / old_slug / "index.html"
        ok_redirect = rp.exists() and f'href="https://wojtekbrzezinski.pl/teksty/{old_slug}-poprawiony/"' in rp.read_text() and "http-equiv" in rp.read_text()
        check("dawny slug → strona przekierowania (meta refresh + canonical)", ok_redirect)
        check("dawny slug → przekierowanie także w EN", (prod2 / "en/writing" / old_slug / "index.html").exists())
        g_old = ET.parse(prod / "feed.xml").getroot().find("channel").findall("item")
        g_new = ET.parse(prod2 / "feed.xml").getroot().find("channel").findall("item")
        gid = {i.find("guid").text for i in g_old}
        check("RSS: guid stały mimo zmiany tytułu i sluga", f"tag:wojtekbrzezinski.pl,2026:{old_id}" in {i.find("guid").text for i in g_new}
              or f"tag:wojtekbrzezinski.pl,2026:{old_id}" not in gid)
        # zapis chroniony przed utratą danych
        try:
            common.save_articles(arts[: len(arts) // 2])
            check("zapis archiwum odrzuca utratę >2% pozycji", False)
        except common.DataLossError:
            check("zapis archiwum odrzuca utratę >2% pozycji", True)
        # brak id → budowa zatrzymana
        bad = json.loads((tmp / "data/articles.json").read_text())
        bad[0].pop("slug")
        (tmp / "data/articles.json").write_text(json.dumps(bad, ensure_ascii=False))
        e = dict({k: v for k, v in os.environ.items() if k not in ("PREVIEW", "BASE_PATH", "SITE_ORIGIN")}, PYTHONPATH="", LASTMOD_WRITE="0")
        r = subprocess.run([sys.executable, str(tmp / "scripts/build.py"), str(tmp / "x")], env=e, capture_output=True, text=True)
        check("brak trwałego sluga zatrzymuje budowę", r.returncode != 0 and "slug" in (r.stdout + r.stderr))

        # --- daty wydarzeń RRRR / RRRR-MM
        import yaml
        talks = yaml.safe_load((tmp / "content/talks.yml").read_text())
        talks += [{"date": "2027", "type": "talk", "title": "Test rok", "event": "E", "place": "P"},
                  {"date": "2027-01", "type": "talk", "title": "Test miesiąc", "event": "E", "place": "P"}]
        (tmp / "content/talks.yml").write_text(yaml.safe_dump(talks, allow_unicode=True))
        (tmp / "data/articles.json").write_text(json.dumps(arts, ensure_ascii=False))
        build(tmp, prod2, SITE_ORIGIN="https://wojtekbrzezinski.pl", BASE_PATH="/", LASTMOD_WRITE="0", today="2027-01-20")
        sp = (prod2 / "wystapienia/index.html").read_text()
        up = sp.split('id="najblizsze"')[1].split("</section>")[0] if 'id="najblizsze"' in sp else ""
        check("„2027-01” 20 stycznia nadal w najbliższych; „2027” też", "Test miesiąc" in up and "Test rok" in up, up[:200])

    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} testów generatora zaliczonych")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
