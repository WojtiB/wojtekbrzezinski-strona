#!/usr/bin/env python3
"""
Generuje stronę statyczną do katalogu dist/ (wersje /pl/ i /en/).

  python scripts/build.py            # wersja produkcyjna (ładne adresy: /pl/teksty/)
  python scripts/build.py --preview  # linki z jawnym index.html (podgląd bez serwera)
"""
import argparse
import html
import json
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, str(Path(__file__).parent))
from common import (DATA, ROOT, TOPICS, load_articles, load_yaml, norm_url,  # noqa: E402
                    sort_articles, topics_for)

DIST = ROOT / "dist"
LANGS = ["pl", "en"]

# klucz strony -> (slug PL, slug EN, szablon)
PAGES = {
    "home": ("", "", "home.html"),
    "writing": ("teksty", "writing", "writing.html"),
    "books": ("ksiazki", "books", "books.html"),
    "academic": ("nauka", "academic", "academic.html"),
    "speaking": ("wystapienia", "speaking", "speaking.html"),
    "projects": ("projekty", "projects", "projects.html"),
    "about": ("o-mnie", "about", "about.html"),
}

UI = {
    "pl": {
        "home": "Start", "writing": "Teksty", "books": "Książki", "academic": "Nauka i dydaktyka",
        "speaking": "Wystąpienia", "projects": "Projekty", "about": "O mnie",
        "latest": "Najnowsze teksty", "featured": "Wybrane teksty", "all_texts": "Wszystkie teksty",
        "invite": "Zaproś na wystąpienie", "read_more": "Czytaj", "search": "Szukaj w tytułach i leadach",
        "all": "Wszystkie", "outlet": "Redakcja", "year": "Rok", "with_agata": "Z Agatą Kaźmierską",
        "shown": "Pokazano", "of": "z", "no_results": "Brak tekstów dla tych filtrów.", "reset": "Wyczyść filtry",
        "coauthor": "z", "with": "z udziałem", "podcast": "podcast", "newsletter": "newsletter",
        "upcoming": "Najbliższe", "past": "Wcześniejsze", "topics_for_events": "Tematy wystąpień",
        "teaching": "Dydaktyka", "research": "Zainteresowania badawcze", "works": "Publikacje naukowe (ORCID)",
        "education": "Wykształcenie", "awards": "Nagrody i wyróżnienia", "contact": "Kontakt",
        "bio_for_press": "Notka biograficzna do druku", "copy_btn": "Kopiuj", "copied": "Skopiowano",
        "books_intro": "Trzy książki napisane z Agatą Kaźmierską — o internecie, przyszłości i władzy technologicznych gigantów.",
        "updated": "Lista tekstów aktualizowana automatycznie", "in_polish": "po polsku",
        "orcid_empty": "Lista prac pobierana automatycznie z ORCID.",
        "events_intro": "Prowadzę wykłady, panele i warsztaty dla konferencji, uczelni, firm i redakcji — po polsku i po angielsku.",
        "write_me": "Napisz", "outlets_title": "Redakcje i współprace", "author_page": "strona autora", "lang_name": "Polski", "other_lang": "English",
        "type": {"talk": "wystąpienie", "panel": "panel", "workshop": "warsztaty", "hearing": "debata",
                 "media": "media", "jury": "jury"},
        "kind": {"article": "Teksty", "podcast": "Podcast", "newsletter": "Newsletter"},
        "description": "Wojciech Brzeziński — dziennikarz naukowy i technologiczny. Teksty, książki, wystąpienia, działalność akademicka.",
    },
    "en": {
        "home": "Home", "writing": "Writing", "books": "Books", "academic": "Academic",
        "speaking": "Speaking", "projects": "Projects", "about": "About",
        "latest": "Latest writing", "featured": "Selected work", "all_texts": "All writing",
        "invite": "Invite me to speak", "read_more": "Read", "search": "Search titles and summaries",
        "all": "All", "outlet": "Outlet", "year": "Year", "with_agata": "With Agata Kaźmierska",
        "shown": "Showing", "of": "of", "no_results": "Nothing matches these filters.", "reset": "Clear filters",
        "coauthor": "with", "with": "featuring", "podcast": "podcast", "newsletter": "newsletter",
        "upcoming": "Upcoming", "past": "Past", "topics_for_events": "Speaking topics",
        "teaching": "Teaching", "research": "Research interests", "works": "Academic publications (ORCID)",
        "education": "Education", "awards": "Awards and fellowships", "contact": "Contact",
        "bio_for_press": "Bio for programmes and press", "copy_btn": "Copy", "copied": "Copied",
        "books_intro": "Three books co-written with Agata Kaźmierska — on the internet, the future and the power of tech giants. All in Polish.",
        "updated": "This list updates automatically", "in_polish": "in Polish",
        "orcid_empty": "Works are pulled automatically from ORCID.",
        "events_intro": "I give keynotes, join panels and run workshops for conferences, universities, companies and newsrooms — in Polish and English.",
        "write_me": "Email", "outlets_title": "Outlets and collaborations", "author_page": "author page", "lang_name": "English", "other_lang": "Polski",
        "type": {"talk": "talk", "panel": "panel", "workshop": "workshop", "hearing": "debate",
                 "media": "media", "jury": "jury"},
        "kind": {"article": "Articles", "podcast": "Podcast", "newsletter": "Newsletter"},
        "description": "Wojciech Brzeziński — science and technology journalist. Writing, books, talks and academic work.",
    },
}

MONTHS = {
    "pl": ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}


def tr(v, lang):
    """Zwraca wersję językową pola {pl:..., en:...} albo zwykły tekst."""
    if isinstance(v, dict):
        return v.get(lang) or v.get("pl") or v.get("en") or ""
    return v if v is not None else ""


def fmt_date(d, lang):
    if not d:
        return ""
    s = str(d)
    try:
        if len(s) == 4:
            return s
        if len(s) == 7:
            y, m = s.split("-")
            return f"{MONTHS[lang][int(m) - 1]} {y}"
        dt = date.fromisoformat(s[:10])
        return f"{dt.day} {MONTHS[lang][dt.month - 1]} {dt.year}"
    except ValueError:
        return s


def prepare_articles():
    items = load_articles()
    manual = as_list("publications_manual.yml")
    for m in manual:
        m = dict(m)
        m.setdefault("outlet", "")
        m.setdefault("kind", "article")
        m.setdefault("lang", "pl")
        m.setdefault("people", [])
        m["date"] = str(m["date"]) if m.get("date") else None
        m["source"] = "manual"
        items.append(m)
    ov = load_yaml("overrides.yml") or {}
    hidden_kinds = set(ov.get("kinds_hidden") or [])
    secondary_outlets = {o["name"] for o in as_list("outlets.yml") if o.get("listing") == "secondary"}
    ov = {norm_url(k): v for k, v in ov.items() if isinstance(v, dict)}
    out = []
    for a in items:
        a = dict(a)
        o = ov.get(norm_url(a["url"]), {})
        a.update({k: v for k, v in o.items() if k in ("featured", "hidden", "title_en", "lead_en", "topics", "title", "lead")})
        if a.get("hidden") or a.get("kind") in hidden_kinds or a.get("listing") == "secondary" \
                or a.get("outlet") in secondary_outlets:
            continue
        if not o.get("topics"):
            a["topics"] = topics_for(f"{a.get('title', '')} {a.get('lead') or ''}")
        a["year"] = (a.get("date") or "")[:4] or None
        a["coauthor_agata"] = any("Kaźmierska" in p for p in a.get("people", []))
        out.append(a)
    return sort_articles(out)


def as_list(name):
    """Pliki-listy mogą mieć postać listy albo {items: [...]} (format zapisu Decap CMS)."""
    d = load_yaml(name)
    return d.get("items", []) if isinstance(d, dict) else (d or [])


def build(preview=False):
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html", "xml"]),
                      trim_blocks=True, lstrip_blocks=True)
    env.filters["tr"] = tr
    env.filters["fdate"] = fmt_date

    site = load_yaml("site.yml")
    articles = prepare_articles()
    today = date.today().isoformat()
    talks = sorted(as_list("talks.yml"), key=lambda t: str(t.get("date") or ""), reverse=True)
    for t in talks:
        t["date"] = str(t.get("date") or "")
        # wydarzenie z samym rokiem bieżącym nie trafia do „najbliższych”
        t["upcoming"] = len(t["date"]) == 10 and t["date"] >= today
    orcid = json.loads((DATA / "orcid.json").read_text("utf-8")) if (DATA / "orcid.json").exists() else []
    status = json.loads((DATA / "status.json").read_text("utf-8")) if (DATA / "status.json").exists() else {}

    outlets = sorted({a["outlet"] for a in articles if a.get("outlet")})
    years = sorted({a["year"] for a in articles if a.get("year")}, reverse=True)
    portrait_ok = (ROOT / "static" / Path(site.get("portrait", "")).name).exists() if site.get("portrait") else False

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    for f in (ROOT / "static").iterdir():
        if f.is_file():
            shutil.copy(f, DIST / "assets" / f.name)

    def page_path(key, lang):
        slug = PAGES[key][0 if lang == "pl" else 1]
        return f"{lang}/{slug}/" if slug else f"{lang}/"

    for lang in LANGS:
        for key, (_, _, tpl) in PAGES.items():
            rel_path = page_path(key, lang)
            depth = rel_path.count("/")
            root = "../" * depth

            def url(k, lg=lang, _root=root):
                p = page_path(k, lg)
                return _root + p + ("index.html" if preview else "")

            ctx = dict(
                lang=lang, ui=UI[lang], site=site, page=key, url=url, root=root, preview=preview,
                articles=articles, featured=[a for a in articles if a.get("featured")],
                latest=[a for a in articles if a.get("kind") != "newsletter"][:6],
                topics={k: (v[0] if lang == "pl" else v[1]) for k, v in TOPICS.items()},
                outlets=outlets, years=years, talks=talks,
                upcoming=[t for t in talks if t["upcoming"]][::-1], past=[t for t in talks if not t["upcoming"]],
                books=as_list("books.yml"), teaching=as_list("teaching.yml"),
                research=load_yaml("research.yml") or {}, projects=as_list("projects.yml"),
                awards=as_list("awards.yml"), orcid=orcid, status=status, outlets_info=as_list("outlets.yml"), experience=as_list("experience.yml"),
                other_lang="en" if lang == "pl" else "pl", portrait_ok=portrait_ok,
                canonical=site["domain"].rstrip("/") + "/" + rel_path,
                alt_pl=site["domain"].rstrip("/") + "/" + page_path(key, "pl"),
                alt_en=site["domain"].rstrip("/") + "/" + page_path(key, "en"),
                build_date=today,
            )
            out = DIST / rel_path / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(env.get_template(tpl).render(**ctx), encoding="utf-8")

    # strona główna: wybór języka
    (DIST / "index.html").write_text(env.get_template("root.html").render(
        site=site, preview=preview), encoding="utf-8")

    # RSS z dorobku (np. dla czytników i agregatorów)
    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    rss = [f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{html.escape(site["name"])}</title>'
           f'<link>{site["domain"]}</link><description>{html.escape(tr(site["role"], "pl"))}</description><lastBuildDate>{now}</lastBuildDate>']
    for a in articles[:50]:
        pub = ""
        if a.get("date"):
            pub = datetime.fromisoformat(a["date"][:10]).strftime("%a, %d %b %Y 08:00:00 +0000")
        rss.append(f'<item><title>{html.escape(a["title"])}</title><link>{html.escape(a["url"])}</link>'
                   f'<guid>{html.escape(a["url"])}</guid><description>{html.escape(a.get("lead") or "")}</description>'
                   + (f"<pubDate>{pub}</pubDate>" if pub else "") + f'<category>{html.escape(a.get("outlet",""))}</category></item>')
    rss.append("</channel></rss>")
    (DIST / "feed.xml").write_text("".join(rss), encoding="utf-8")

    urls = [site["domain"].rstrip("/") + "/" + page_path(k, lg) for lg in LANGS for k in PAGES]
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['domain'].rstrip('/')}/sitemap.xml\n")
    print(f"Zbudowano {len(LANGS) * len(PAGES) + 1} stron, {len(articles)} tekstów -> {DIST}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    build(ap.parse_args().preview)
