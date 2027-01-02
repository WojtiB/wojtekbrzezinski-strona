#!/usr/bin/env python3
"""
Automatyczne uzupełnianie dorobku.

Źródła (konfiguracja w content/sources.yml):
  • Tygodnik Powszechny — strona autorska /autor/<slug> (TP nie ma kanału RSS autora,
    więc skrypt czyta listę tekstów, a dla nowych pozycji pobiera metadane artykułu:
    og:title, og:description, og:image, article:published_time, autorów, numer wydania).
  • Dowolne kanały RSS/Atom (Substack, autor w WordPressie, inne redakcje).
  • ORCID — publiczne API, lista prac naukowych -> data/orcid.json

Użycie:
  python scripts/update.py             # tryb przyrostowy (codziennie)
  python scripts/update.py --full      # pełne przejście po wszystkich stronach autora TP
  python scripts/update.py --refresh   # ponowne pobranie metadanych wszystkich tekstów TP
  python scripts/update.py --add URL [--outlet "Nazwa"] [--secondary]   # dopisz pojedynczy tekst
"""
import argparse
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import (DATA, ROOT, assign_ids, atomic_write_json, clean_people, find_moved,  # noqa: E402
                    load_articles, load_yaml, norm_url, save_articles)

UA = "Mozilla/5.0 (compatible; portfolio-updater/1.0; +https://wojtekbrzezinski.pl)"
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "pl,en;q=0.8"})
PAUSE = 1.0  # sekundy między zapytaniami do jednej redakcji — grzecznie


def get(url, **kw):
    for attempt in range(3):
        try:
            r = S.get(url, timeout=30, **kw)
            if r.status_code == 200:
                return r
            print(f"  ! {r.status_code} {url}")
            if r.status_code in (403, 404, 410):
                return None
        except requests.RequestException as e:
            print(f"  ! {e.__class__.__name__} {url}")
        time.sleep(2 * (attempt + 1))
    return None


def iso_date(s):
    if not s:
        return None
    s = s.strip()
    for fn in (lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")),
               lambda x: datetime.strptime(x, "%Y-%m-%dT%H:%M:%S%z"),
               parsedate_to_datetime):
        try:
            return fn(s).date().isoformat()
        except Exception:  # noqa: BLE001
            pass
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s) or re.search(r"(\d{2})\.(\d{2})\.(\d{4})", s)
    if m:
        g = m.groups()
        return f"{g[0]}-{g[1]}-{g[2]}" if len(g[0]) == 4 else f"{g[2]}-{g[1]}-{g[0]}"
    return None


# ---------------------------------------------------------------- Tygodnik Powszechny

TP_BASE = "https://www.tygodnikpowszechny.pl"
TP_SKIP = re.compile(r"^/(autor|nr-\d|kraj$|swiat$|nauka$|kultura$|archiwum|user|search|tag|rss|newsletter|prenumerata)")


def tp_list_page(author_url, page):
    r = get(f"{author_url}?page={page}")
    if not r:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    # Każda pozycja listy to tytuł w <h3> z linkiem. Bierzemy tylko z głównej treści strony.
    main = soup.find("main") or soup
    for h in main.select("h3 a[href], h2 a[href]"):
        href = h.get("href", "")
        path = href.replace(TP_BASE, "")
        if not path.startswith("/") or TP_SKIP.match(path) or len(path) < 12:
            continue
        url = norm_url(TP_BASE + path)
        block = h.find_parent(["article", "li", "div"])
        people, label = [], None
        if block:
            people = [a.get_text(" ", strip=True) for a in block.select('a[href*="/autor/"]')]
            txt = block.get_text(" ", strip=True)
            if "Materiał partnera" in txt or "Materiał promocyjny" in txt:
                label = "sponsored"
        if url not in [o["url"] for o in out]:
            out.append({"url": url, "title": h.get_text(" ", strip=True), "people": clean_people(people), "label": label})
    return out


def tp_article_meta(url):
    r = get(url)
    if not r:
        return {}
    soup = BeautifulSoup(r.text, "html.parser")

    def meta(*names):
        for n in names:
            el = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n})
            if el and el.get("content"):
                return el["content"].strip()
        return None

    data = {
        "title": meta("og:title", "twitter:title"),
        "lead": meta("og:description", "description", "twitter:description"),
        "image": meta("og:image", "twitter:image"),
        "date": iso_date(meta("article:published_time", "dcterms.date", "date")),
    }
    # Autorzy: najpierw JSON-LD, potem linki /autor/ w nagłówku artykułu
    people = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(s.string or "{}")
        except Exception:  # noqa: BLE001
            continue
        for node in (j.get("@graph") or [j]) if isinstance(j, dict) else j:
            au = node.get("author") if isinstance(node, dict) else None
            if au:
                for a in au if isinstance(au, list) else [au]:
                    if isinstance(a, dict) and a.get("name"):
                        people.append(a["name"])
            if not data["date"] and isinstance(node, dict) and node.get("datePublished"):
                data["date"] = iso_date(node["datePublished"])
    if not people:
        art = soup.find("article") or soup
        people = [a.get_text(" ", strip=True) for a in art.select('a[href*="/autor/"]')][:6]
    data["people"] = clean_people(people)
    text = soup.get_text(" ", strip=True)
    m = re.search(r"Nr\s+(\d{1,2}/\d{4})", text)
    data["issue"] = m.group(1) if m else None
    if "Materiał partnera" in text[:4000] or "Materiał promocyjny" in text[:4000]:
        data["kind"] = "sponsored"
    return {k: v for k, v in data.items() if v}


def update_tp(cfg, items, full=False, refresh=False):
    author_url = cfg["author_url"].rstrip("/")
    by_url = {norm_url(a["url"]): a for a in items}
    added = 0
    max_pages = int(cfg.get("max_pages", 30))
    for page in range(max_pages):
        rows = tp_list_page(author_url, page)
        time.sleep(PAUSE)
        if not rows:
            break
        new_here = 0
        for row in rows:
            if row["url"] in by_url:
                continue
            new_here += 1
            a = {"url": row["url"], "title": row["title"], "outlet": "Tygodnik Powszechny", "date": None,
                 "lead": None, "image": None, "issue": None, "people": row["people"],
                 "kind": row["label"] or ("podcast" if "Miłego antropocenu" in row["title"] else "article"),
                 "lang": "pl", "source": "tp", "needs_refresh": True}
            items.append(a)
            by_url[row["url"]] = a
            added += 1
        print(f"TP strona {page}: {len(rows)} pozycji, nowych {new_here}")
        if not full and new_here == 0:
            break  # w trybie przyrostowym kończymy na pierwszej stronie bez nowości

    # Uzupełnianie metadanych
    todo = [a for a in items if a.get("source") == "tp" and (refresh or a.get("needs_refresh") or not a.get("date"))]
    limit = int(cfg.get("refresh_per_run", 150))
    for a in todo[:limit]:
        m = tp_article_meta(a["url"])
        time.sleep(PAUSE)
        if not m:
            continue
        for k in ("title", "lead", "image", "date", "issue"):
            if m.get(k):
                a[k] = m[k]
        if m.get("people"):
            a["people"] = m["people"]
        if m.get("kind") == "sponsored":
            a["kind"] = "sponsored"
        a["needs_refresh"] = False
        print(f"  ✓ {a['date']} {a['title'][:70]}")
    return added


# ---------------------------------------------------------------- RSS / Atom

def update_feed(cfg, items):
    r = get(cfg["url"])
    if not r:
        return 0
    root = ET.fromstring(r.content)
    ns = {"atom": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/",
          "dc": "http://purl.org/dc/elements/1.1/"}
    entries = root.findall(".//item") or root.findall(".//atom:entry", ns)
    by_url = {norm_url(a["url"]) for a in items}
    added = 0
    must = [w.lower() for w in cfg.get("author_contains", [])]
    for e in entries:
        def t(tag):
            el = e.find(tag, ns)
            return (el.text or "").strip() if el is not None and el.text else None
        link = t("link")
        if not link:
            el = e.find("atom:link", ns)
            link = el.get("href") if el is not None else None
        if not link or norm_url(link) in by_url:
            continue
        author = (t("dc:creator") or t("author") or t("atom:author/atom:name") or "").lower()
        if must and not any(m in author for m in must):
            continue
        desc = t("description") or t("atom:summary") or ""
        desc = BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)[:300] or None
        img = None
        enc = e.find("enclosure")
        if enc is not None and (enc.get("type") or "").startswith("image"):
            img = enc.get("url")
        items.append({
            "url": norm_url(link), "title": t("title") or t("atom:title"), "outlet": cfg["outlet"],
            "date": iso_date(t("pubDate") or t("atom:published") or t("atom:updated") or t("dc:date")),
            "lead": desc, "image": img, "issue": None, "people": [], "kind": cfg.get("kind", "article"),
            "lang": cfg.get("lang", "pl"), "source": cfg["id"], "needs_refresh": False,
        })
        by_url.add(norm_url(link))
        added += 1
    print(f"{cfg['outlet']}: nowych {added}")
    return added



# ---------------------------------------------------------------- dowolny artykuł (metadane z og:/JSON-LD)

def interia_author_verified(meta):
    """Only explicit authors of the article, never names in recommendations."""
    import unicodedata
    def normalise(name):
        return " ".join(unicodedata.normalize("NFKC", name).casefold().split())
    return any(normalise(name) in {"wojciech brzeziński", "wojciech brzezinski",
                                   "wojtek brzeziński", "wojtek brzezinski"}
               for name in meta.get("article_authors", []) if isinstance(name, str))


def generic_meta(url):
    r = get(url)
    if not r:
        return {}
    soup = BeautifulSoup(r.content, "html.parser")  # bajty: bs4 sam rozpozna kodowanie (TVN24)

    def meta(*names):
        for n in names:
            el = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n})
            if el and el.get("content"):
                return el["content"].strip()
        return None

    d = {"title": meta("og:title", "twitter:title"), "lead": meta("og:description", "description"),
         "image": meta("og:image"), "date": iso_date(meta("article:published_time", "date", "dcterms.date")),
         "outlet": meta("og:site_name")}
    people = []
    article_authors = []
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(sc.string or "{}")
        except Exception:  # noqa: BLE001
            continue
        nodes = j if isinstance(j, list) else (j.get("@graph") or [j])
        for n in nodes:
            if not isinstance(n, dict):
                continue
            if not d["date"] and n.get("datePublished"):
                d["date"] = iso_date(n["datePublished"])
            if not d["title"] and n.get("headline"):
                d["title"] = n["headline"]
            au = n.get("author")
            types = n.get("@type", [])
            types = [types] if isinstance(types, str) else types
            if isinstance(types, list) and any(t in ("Article", "NewsArticle", "ReportageNewsArticle", "BlogPosting") for t in types):
                # Require the node to describe this article, not a recommended one.
                node_url = n.get("url") or n.get("mainEntityOfPage") or n.get("@id")
                if isinstance(node_url, dict):
                    node_url = node_url.get("@id") or node_url.get("url")
                if isinstance(node_url, str) and norm_url(node_url) == norm_url(url):
                    for author in (au if isinstance(au, list) else [au]):
                        if isinstance(author, dict) and isinstance(author.get("name"), str):
                            article_authors.append(author["name"])
                        elif isinstance(author, str):
                            article_authors.append(author)
            for a in (au if isinstance(au, list) else [au] if au else []):
                if isinstance(a, dict) and a.get("name"):
                    people.append(a["name"].split(" - ")[0])
    if not d["title"] and soup.title:
        d["title"] = soup.title.get_text(strip=True)
    if d["title"]:
        d["title"] = re.sub(r"\s+[-|–]\s+(TVN24|Tygodnik w INTERIA\.PL|Zielona w INTERIA\.PL|INTERIA\.PL).*$", "", d["title"])
    d["article_authors"] = article_authors
    d["authors_raw"] = people
    d["people"] = clean_people(people)
    return {k: v for k, v in d.items() if v}


def new_item(url, outlet, listing="main", source="import", lang="pl"):
    return {"url": norm_url(url), "title": url, "outlet": outlet, "date": None, "lead": None, "image": None,
            "issue": None, "people": [], "kind": "article", "lang": lang, "source": source,
            "listing": listing, "needs_refresh": True}


def update_queue(items):
    """content/to_import.txt: jeden link w wierszu, opcjonalnie: URL | Redakcja | main/secondary"""
    p = ROOT / "content" / "to_import.txt"
    if not p.exists():
        return
    have = {norm_url(a["url"]) for a in items}
    added = 0
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("|")]
        url = norm_url(parts[0])
        if url in have:
            continue
        outlet = parts[1] if len(parts) > 1 and parts[1] else ""
        listing = parts[2] if len(parts) > 2 and parts[2] else "main"
        items.append(new_item(url, outlet, listing))
        have.add(url)
        added += 1
    print(f"Kolejka linków: nowych {added}")


def refresh_generic(items, limit=200):
    todo = [a for a in items if a.get("source") not in ("tp",) and a.get("needs_refresh")]
    for a in todo[:limit]:
        m = generic_meta(a["url"])
        time.sleep(PAUSE)
        if not m:
            continue
        for k in ("title", "lead", "image", "date"):
            if m.get(k) and (k != "title" or a.get("title") in (None, a["url"]) or a.get("source") == "import"):
                a[k] = m[k]
        if m.get("people"):
            a["people"] = m["people"]
        # strony autorskie redakcji (np. Interia) potrafią linkować teksty innych autorów:
        # odrzucamy tekst, jeśli strona podaje autorów, a wśród nich nie ma mnie
        raw = m.get("authors_raw") or []
        if a.get("source") not in ("import", "tp") and raw and not any("brzezi" in x.lower() for x in raw):
            a["_reject"] = True
            print(f"  ✗ inny autor ({', '.join(raw)}): {str(a.get('title'))[:60]}")
            continue
        if not a.get("outlet") and m.get("outlet"):
            a["outlet"] = m["outlet"]
        a["needs_refresh"] = False
        print(f"  ✓ {a.get('date')} {a.get('outlet')}: {str(a.get('title'))[:60]}")


# ---------------------------------------------------------------- dowolna strona autorska (HTML lub renderowana JS)

def page_html(url, render=False):
    if not render:
        r = get(url)
        return r.text if r else ""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  ! render: js wymaga: pip install playwright && playwright install chromium")
        return ""
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(user_agent=UA)
        pg.goto(url, wait_until="networkidle", timeout=60000)
        for _ in range(4):  # doczytanie list ładowanych przy przewijaniu
            pg.mouse.wheel(0, 6000)
            pg.wait_for_timeout(800)
        html = pg.content()
        b.close()
        return html


def update_author_page(cfg, items):
    pat = re.compile(cfg["link_pattern"])
    have = {norm_url(a["url"]) for a in items}
    added = 0
    pages = cfg.get("pages") or [cfg["url"]]
    for url in pages:
        soup = BeautifulSoup(page_html(url, cfg.get("render") == "js"), "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("/"):
                href = re.match(r"https?://[^/]+", url).group(0) + href
            u = norm_url(href)
            if not pat.search(u) or u in have:
                continue
            it = new_item(u, cfg["outlet"], cfg.get("listing", "main"), source=cfg["id"], lang=cfg.get("lang", "pl"))
            t = a.get_text(" ", strip=True)
            if len(t) > 15:
                it["title"] = t
            if cfg["id"] == "tygodnik-interia":
                m = generic_meta(u)
                time.sleep(PAUSE)
                if not interia_author_verified(m):
                    print(f"  ! Interia: do ręcznej weryfikacji autorstwa: {u}")
                    continue
                for k in ("title", "lead", "image", "date", "people"):
                    if m.get(k):
                        it[k] = m[k]
                it["authorship_verified"] = True
                it["needs_refresh"] = False
            items.append(it)
            have.add(u)
            added += 1
        time.sleep(PAUSE)
    print(f"{cfg['outlet']}: nowych {added}")


# ---------------------------------------------------------------- ORCID

def update_orcid(orcid):
    r = get(f"https://pub.orcid.org/v3.0/{orcid}/works", headers={"Accept": "application/json"})
    if not r:
        return
    works = []
    for g in r.json().get("group", []):
        s = (g.get("work-summary") or [{}])[0]
        title = (((s.get("title") or {}).get("title") or {}).get("value"))
        pd = s.get("publication-date") or {}
        year = ((pd.get("year") or {}).get("value"))
        journal = ((s.get("journal-title") or {}) or {}).get("value")
        url = ((s.get("url") or {}) or {}).get("value")
        doi = None
        for ext in ((s.get("external-ids") or {}).get("external-id") or []):
            if ext.get("external-id-type") == "doi":
                doi = ext.get("external-id-value")
        if doi and not url:
            url = f"https://doi.org/{doi}"
        works.append({"title": title, "year": year, "venue": journal, "type": s.get("type"), "url": url, "doi": doi})
    works.sort(key=lambda w: w.get("year") or "", reverse=True)
    (DATA / "orcid.json").write_text(json.dumps(works, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ORCID: {len(works)} prac")


# ---------------------------------------------------------------- porządkowanie metadanych

# Cykl rozpoznawany tylko po jawnym oznaczeniu redakcji: tytuł zaczynający się od „Algorytmy demokracji”
# albo lead zaczynający się od „WybierAI” (TP oznacza tak odcinki cyklu).
SERIES_RULES = [
    (re.compile(r"^Algorytmy demokracji( 2023)?\s*[:.]"), re.compile(r"^WybierAI\b", re.I), "WybierAI: algorytmy demokracji"),
]
SERIES_EPISODE = re.compile(r"\bodc\.\s*(\d+)", re.I)
EPISODE = re.compile(r"\s*\[(Miłego antropocenu!) #(\d+)\]\s*$|^(Miłego antropocenu!) \(#(\d+)\)\s*")


def enrich(items):
    """Rozdziela metadane: współautorzy / goście / cykl / odcinek / data importu.
    Pole people zostaje dla zgodności wstecz. Rozmówców (interviewees) i tłumaczenia
    tytułów wpisuje się ręcznie w content/overrides.yml."""
    today = datetime.now(timezone.utc).date().isoformat()
    for a in items:
        a.setdefault("lang", "pl")
        a.setdefault("imported", today)
        title = a.get("title") or ""
        m = EPISODE.search(title)
        if m or a.get("kind") == "podcast":
            a["kind"] = "podcast"
            if m:
                a["series"], a["episode"] = (m.group(1) or m.group(3)), int(m.group(2) or m.group(4))
            a["guests"] = list(a.get("people") or [])
            a["coauthors"] = []
        else:
            a["coauthors"] = list(a.get("people") or [])
            a.setdefault("guests", [])
        lead = a.get("lead") or ""
        for rx_title, rx_lead, name in SERIES_RULES:
            if rx_title.search(title) or rx_lead.search(lead):
                a["series"] = name
                m_ep = SERIES_EPISODE.search(lead[:60])
                if m_ep and not a.get("episode"):
                    a["episode"] = int(m_ep.group(1))


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--add", metavar="URL", help="dopisz pojedynczy tekst (trafia też do content/to_import.txt)")
    ap.add_argument("--outlet", default="")
    ap.add_argument("--secondary", action="store_true", help="poza głównym feedem")
    args = ap.parse_args()

    if args.add:
        q = ROOT / "content" / "to_import.txt"
        line = f"{args.add.strip()} | {args.outlet} | {'secondary' if args.secondary else 'main'}"
        with open(q, "a", encoding="utf-8") as f:
            f.write(("\n" if q.exists() and not q.read_text(encoding="utf-8").endswith("\n") else "") + line + "\n")
        print("Dopisano do kolejki:", line)

    cfg = load_yaml("sources.yml") or {}
    items = load_articles()
    before = len(items)
    report = {"started": datetime.now(timezone.utc).isoformat(timespec="minutes"), "sources": [], "errors": 0}

    def run(name, fn, *a, **kw):
        """Awaria jednego źródła nie przerywa importu ani nie kasuje danych — trafia do raportu."""
        n0 = len(items)
        try:
            fn(*a, **kw)
            report["sources"].append({"source": name, "ok": True, "new": len(items) - n0})
        except Exception as ex:  # noqa: BLE001
            report["errors"] += 1
            report["sources"].append({"source": name, "ok": False, "error": f"{type(ex).__name__}: {ex}"[:300]})
            print(f"BŁĄD źródła {name}: {ex}", file=sys.stderr)

    if cfg.get("tygodnik_powszechny", {}).get("enabled", True):
        run("tygodnik_powszechny", update_tp, cfg["tygodnik_powszechny"], items, full=args.full, refresh=args.refresh)
    for feed in cfg.get("feeds", []) or []:
        if feed.get("enabled", True):
            run(feed.get("id", feed.get("url")), update_feed, feed, items)
    for page in cfg.get("author_pages", []) or []:
        if page.get("enabled", True):
            run(page.get("id", page.get("url")), update_author_page, page, items)
    run("to_import", update_queue, items)
    run("refresh_generic", refresh_generic, items)
    items[:] = [a for a in items if not a.get("_reject")]
    if cfg.get("orcid"):
        run("orcid", update_orcid, cfg["orcid"])

    enrich(items)
    # Teksty, które redakcja przeniosła pod nowy adres: zachowują id i slug, stary adres → url_aliases.
    moved = 0
    for a in [x for x in items if not x.get("id")]:
        old = find_moved([x for x in items if x.get("id") and x is not a], a)
        if old:
            old.setdefault("url_aliases", []).append(old["url"])
            old["url"] = a["url"]
            for k in ("title", "lead", "image", "date"):
                if a.get(k):
                    old[k] = a[k]
            items.remove(a)
            moved += 1
    new_ids = assign_ids(items)
    save_articles(items)          # odmawia zapisu przy podejrzanym ubytku danych (DataLossError)
    report.update({"finished": datetime.now(timezone.utc).isoformat(timespec="minutes"), "count": len(items),
                   "added": len(items) - before, "new_ids": new_ids, "moved": moved})
    atomic_write_json(DATA / "import_report.json", report)
    stamp = {"updated": report["finished"], "count": len(items)}
    (DATA / "status.json").write_text(json.dumps(stamp) + "\n", encoding="utf-8")
    print(f"Razem: {len(items)} (+{len(items) - before}); błędy źródeł: {report['errors']}")


if __name__ == "__main__":
    main()
