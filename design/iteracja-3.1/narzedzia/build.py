#!/usr/bin/env python3
"""Prototyp strony — iteracja 3.1. Czyta wyłącznie content/*.yml i data/articles.json
(jedno źródło danych) i generuje statyczne strony PL/EN do katalogu OUT.
Użycie: python3 build.py REPO OUT"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata

import yaml

sys.path.insert(0, os.path.join(sys.argv[1], 'scripts'))
from common import topics_for  # noqa: E402  ten sam słownik tematów co generator strony

REPO, OUT = sys.argv[1], sys.argv[2]
ASSETS_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'zasoby')
# Data budowy strony (codzienna przebudowa przesuwa „Teraz i wkrótce” i podział wystąpień). PROTO_TODAY — do testów.
TODAY = dt.date.today() if os.environ.get('PROTO_TODAY') is None else dt.date.fromisoformat(os.environ['PROTO_TODAY'])
NOW_PAST_DAYS = 45      # jak długo minione wystąpienie zostaje w „Teraz i wkrótce”
NOW_PAST_MAX = 2        # najwyżej tyle minionych wystąpień
NOW_AHEAD_DAYS = 365    # zapowiedzi najwyżej na rok naprzód


def academic_year(d):
    y = d.year if d.month >= 10 else d.year - 1
    return f'{y}/{str(y + 1)[2:]}'


CURRENT_AY = academic_year(TODAY)


def C(name, default=None):
    p = os.path.join(REPO, 'content', name)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return yaml.safe_load(f) or default


site, pages, bios = C('site.yml'), C('pages.yml'), C('bios.yml')
books, translations = C('books.yml', []), C('translations.yml', [])
teaching, research, talks = C('teaching.yml', {}), C('research.yml', {}), C('talks.yml', [])
experience, awards, fellowships = C('experience.yml', []), C('awards.yml', []), C('fellowships.yml', [])
media, outlets, overrides = C('media.yml', {}), C('outlets.yml', []), C('overrides.yml', {})
# Angielskie tytuły i streszczenia (tłumaczenia leadów) — data/articles_en.json; overrides.yml ma pierwszeństwo.
_en_path = os.path.join(REPO, 'data', 'articles_en.json')
EN = json.load(open(_en_path, encoding='utf-8')).get('items', {}) if os.path.exists(_en_path) else {}
with open(os.path.join(REPO, 'data', 'articles.json'), encoding='utf-8') as f:
    raw = json.load(f)

e = html.escape
LANG = 'pl'


def t(pl, en):
    return pl if LANG == 'pl' else en


def tr(d):
    if isinstance(d, dict):
        return d.get(LANG) if d.get(LANG) is not None else (d.get('pl') or '')
    return '' if d is None else str(d)


def paras(text, cls=''):
    c = f' class="{cls}"' if cls else ''
    return ''.join(f'<p{c}>{e(p.strip())}</p>' for p in str(text or '').strip().split('\n\n') if p.strip())


MONTHS = {'pl': ['stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia', 'września', 'października', 'listopada', 'grudnia'],
          'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']}


def fdate(d, year=True):
    if not d:
        return ''
    if isinstance(d, int):
        return str(d)
    if isinstance(d, str):
        try:
            d = dt.date.fromisoformat(d[:10])
        except ValueError:
            return d
    s = f'{d.day} {MONTHS[LANG][d.month - 1]}'
    return s + (f' {d.year}' if year else '')


MONTHS_NOM = {'pl': ['styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec', 'lipiec', 'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień'],
              'en': MONTHS['en']}

TOPICS = {'ai': ('Sztuczna inteligencja', 'Artificial intelligence'), 'bigtech': ('Big Tech', 'Big Tech'), 'disinfo': ('Dezinformacja', 'Disinformation'),
          'cyber': ('Cyberbezpieczeństwo', 'Cybersecurity'), 'space': ('Kosmos', 'Space'), 'climate': ('Klimat i przyroda', 'Climate and nature'),
          'science': ('Nauka', 'Science'), 'world': ('Polityka i świat', 'Politics and world affairs')}
def topic(k): return TOPICS[k][0 if LANG == 'pl' else 1]


# miejscownik nazw redakcji do „Przeczytaj cały tekst w …”
LOCATIVE = {'Tygodnik Powszechny': '„Tygodniku Powszechnym”', 'Tygodnik Interii': 'Tygodniku Interii', 'TVN24 Premium': 'TVN24 Premium',
            'Logo': '„Logo” (archiwum)', 'Substack': 'newsletterze na Substacku'}

# ---------------------------------------------------------------- strony i adresy
PAGES = {
    'home': ('index.html', 'index.html'), 'about': ('o-mnie.html', 'about.html'), 'writing': ('teksty.html', 'writing.html'),
    'books': ('ksiazki.html', 'books.html'), 'science': ('nauka.html', 'research-teaching.html'), 'speaking': ('wystapienia.html', 'speaking.html'),
    'av': ('audio-i-wideo.html', 'audio-video.html'), 'contact': ('kontakt.html', 'contact.html'),
}
CO_AUTHORS = {'Agata Kaźmierska'}
SUBDIR = {'piece': ('teksty', 'writing'), 'book': ('ksiazki', 'books'), 'course': ('kursy', 'courses'), 'series': ('audio-i-wideo', 'audio-video')}
NAV = [('about', 'O mnie', 'About'), ('writing', 'Teksty', 'Writing'), ('books', 'Książki', 'Books'), ('science', 'Nauka', 'Research & Teaching'),
       ('speaking', 'Wystąpienia', 'Speaking'), ('av', 'Audio i wideo', 'Audio & Video'), ('contact', 'Kontakt', 'Contact')]
PARENT = {'piece': 'writing', 'book': 'books', 'course': 'science', 'series': 'av'}

DEPTH = 1  # 1: /pl/x.html, 2: /pl/sub/x.html


def up(n=None):
    return '../' * (DEPTH if n is None else n)


def U(key, anchor='', slug=None, lang=None):
    L = lang or LANG
    i = 0 if L == 'pl' else 1
    pre = '../' * (DEPTH - 1) if L == LANG else '../' * DEPTH + L + '/'
    if key in SUBDIR:
        path = f'{SUBDIR[key][i]}/{slug}.html'
    else:
        path = PAGES[key][i]
    return pre + path + (('#' + anchor) if anchor else '')


def A(name):
    return up() + 'assets/' + name


def slugify(s):
    s = unicodedata.normalize('NFKD', s.replace('ł', 'l').replace('Ł', 'L')).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s[:70].rstrip('-')


# ---------------------------------------------------------------- dane tekstów
hidden = {k for k, v in (overrides or {}).items() if isinstance(v, dict) and v.get('hidden')}
kinds_hidden = set((overrides or {}).get('kinds_hidden') or [])
outlet_cfg = {o['name']: o for o in outlets}
ARTS = []
seen = set()
for a in raw:
    if a.get('kind') in kinds_hidden or a['url'] in hidden:
        continue
    if outlet_cfg.get(a.get('outlet'), {}).get('listing') == 'none' or a.get('outlet') == 'Academia PAN':
        continue
    ov = overrides.get(a['url']) if isinstance(overrides.get(a['url']), dict) else {}
    title = re.sub(r'^Algorytmy demokracji 2023:\s*', 'Algorytmy demokracji 2023: ', a['title'])
    m = re.search(r'\s*\[(Miłego antropocenu!) #(\d+)\]\s*$', title) or re.search(r'^(Miłego antropocenu!) \(#(\d+)\)\s*', title)
    kind = 'podcast' if (m or a.get('kind') == 'podcast') else (a.get('kind') or 'article')
    people = a.get('people') or []
    coauthors = ov.get('coauthors', a.get('coauthors', [] if kind == 'podcast' else people))
    guests = ov.get('guests', a.get('guests', people if kind == 'podcast' else []))
    interviewees = ov.get('interviewees', a.get('interviewees', []))
    if 'coauthors' not in ov:
        # „Tygodnik Powszechny” podpisuje rozmówców tak samo jak współautorów — współautorką jest tylko
        # Agata Kaźmierska (CO_AUTHORS); pozostałe osoby z podpisu trafiają do rozmówców (korekta: overrides.yml).
        interviewees = interviewees + [p for p in coauthors if p not in CO_AUTHORS and p not in interviewees]
        coauthors = [p for p in coauthors if p in CO_AUTHORS]
    base = slugify(re.sub(r'^Miłego antropocenu! \(#\d+\)\s*', '', re.sub(r'\s*\[.*?\]\s*$', '', title))) or 'tekst'
    slug = base
    if slug in seen:
        slug = base + '-' + hashlib.md5(a['url'].encode()).hexdigest()[:5]
    seen.add(slug)
    series = a.get('series') or (m.group(1) if m else ('WybierAI: algorytmy demokracji' if title.startswith('Algorytmy demokracji 2023') else ''))
    ARTS.append({
        'slug': slug, 'url': a['url'], 'title': title, 'display_title': re.sub(r'^Miłego antropocenu! \(#\d+\)\s*', '', re.sub(r'\s*\[Miłego antropocenu! #\d+\]\s*$', '', title)),
        'title_en': ov.get('title_en') or EN.get(a['url'], {}).get('title_en', ''), 'summary_en': ov.get('lead_en') or EN.get(a['url'], {}).get('lead_en', ''), 'lead': a.get('lead') or '',
        'outlet': a.get('outlet', ''), 'date': (a.get('date') or '')[:10], 'kind': kind, 'topics': ov.get('topics', a.get('topics') or topics_for(title + ' ' + (a.get('lead') or ''))),
        'coauthors': coauthors, 'guests': guests, 'interviewees': interviewees,
        'genre': ov.get('genre', a.get('genre', '')), 'series': series, 'episode': a.get('episode') or (int(m.group(2)) if m else None), 'lang': a.get('lang') or 'pl',
        'alt_lang_url': ov.get('alt_lang_url', ''), 'featured': bool(ov.get('featured')),
    })
# chronologia: z datą — od najnowszych; bez daty — na końcu, w kolejności źródła
dated = sorted([x for x in ARTS if x['date']], key=lambda x: x['date'], reverse=True)
undated = [x for x in ARTS if not x['date']]
ARTS = dated + undated
if os.environ.get('DUMP_ARTS'):
    json.dump([{'url': a['url'], 'title': a['display_title'], 'lead': a['lead']} for a in ARTS], open(os.environ['DUMP_ARTS'], 'w'), ensure_ascii=False, indent=0)
    sys.exit(0)


def art_title(a, link=True, cls='t'):
    # Zasada: zawsze oryginalny tytuł; w wersji EN — jeśli jest — tłumaczenie tytułu jako dopisek pod spodem.
    tt = e(a['display_title'])
    attr = f' lang="{a["lang"]}"' if a['lang'] != LANG else ''   # rzeczywisty język publikacji
    href = U('piece', slug=a['slug'])
    inner = f'<a href="{href}"{attr}>{tt}</a>' if link else f'<span{attr}>{tt}</span>'
    tr_ = f'<span class="title-tr">{e(a["title_en"])}</span>' if LANG == 'en' and a['title_en'] else ''
    return f'<span class="{cls}">{inner}</span>{tr_}'


def art_meta(a, date=True, outlet=True):
    bits = [e(a['outlet'])] if outlet else []
    if date and a['date']:
        bits.append(fdate(a['date']))
    if a['coauthors']:
        bits.append(t('współautorstwo: ', 'with ') + e(', '.join(a['coauthors'])))
    if a['interviewees']:
        bits.append(t('rozmówca: ' if len(a['interviewees']) == 1 else 'rozmówcy: ', 'interviewee: ' if len(a['interviewees']) == 1 else 'interviewees: ') + e(', '.join(a['interviewees'])))
    if a['guests']:
        bits.append(t('gość: ' if len(a['guests']) == 1 else 'goście: ', 'guest: ' if len(a['guests']) == 1 else 'guests: ') + e(', '.join(a['guests'])))
    if LANG == 'en' and a['lang'] == 'pl':
        bits.append('<span class="lang">In Polish</span>')
    return ' · '.join(bits)


GENRES = {'article': ('artykuł', 'article'), 'interview': ('wywiad', 'interview'), 'reportage': ('reportaż', 'reportage'),
          'analysis': ('analiza', 'analysis'), 'opinion': ('komentarz', 'opinion'), 'column': ('felieton', 'column'),
          'review': ('recenzja', 'review'), 'guide': ('poradnik', 'guide')}


def kind_label(a):
    if a.get('genre') in GENRES:
        g = GENRES[a['genre']]
        return t(g[0].capitalize(), g[1].capitalize())
    return {'podcast': t('Podcast', 'Podcast'), 'newsletter': t('Newsletter', 'Newsletter')}.get(a['kind'], t('Tekst', 'Article'))


# ---------------------------------------------------------------- szkielet
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">')


def page(key, title, body, desc='', slug=None, alt=None):
    cur = PARENT.get(key, key)
    nav = ''.join(f'<li><a href="{U(k)}"' + (' aria-current="page"' if k == cur else '') + f'>{t(pl, en)}</a></li>' for k, pl, en in NAV)
    other = 'en' if LANG == 'pl' else 'pl'
    other_href = alt or (U(key, slug=slug, lang=other) if key in SUBDIR else U(key, lang=other))
    lang_sw = (f'<span aria-current="true">PL</span> / <a href="{other_href}" lang="en" hreflang="en">EN</a>' if LANG == 'pl'
               else f'<a href="{other_href}" lang="pl" hreflang="pl">PL</a> / <span aria-current="true">EN</span>')
    links = ''.join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site['links'] if l['label'] in ('LinkedIn', 'Substack', 'ORCID'))
    full_title = (title + ' — ' if key != 'home' else '') + 'Wojciech Brzeziński'
    statement = tr(pages['personal_statement'])
    return f'''<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc or statement)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc or statement)}">
<link rel="alternate" hreflang="{other}" href="{other_href}">
{FONTS}
<link rel="stylesheet" href="{up()}style.css">
</head>
<body>
<a class="skip" href="#tresc">{t('Przejdź do treści', 'Skip to content')}</a>
<div class="proto" role="note"><div class="wrap"><b>{t('Prototyp · iteracja 3.1', 'Prototype · iteration 3.1')}</b><a href="{up()}index.html">{t('Spis stron', 'All pages')}</a><a href="{up()}system.html">{t('System projektowy', 'Design system')}</a></div></div>
<header class="site-head"><div class="wrap">
<a class="brand" href="{U('home')}">Wojciech Brzeziński</a>
<nav class="nav" aria-label="{t('Główna nawigacja', 'Main navigation')}">
<div class="menu" id="menu"><ul>{nav}</ul></div>
<span class="lang-switch">{lang_sw}</span>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
</nav>
</div></header>
<main id="tresc">
{body}
</main>
<footer class="site-foot"><div class="wrap">
<div class="grid">
<div><p class="serif" style="margin:0">Wojciech Brzeziński</p>
<p class="muted" style="margin:10px 0 0">{e(statement)}</p>
<p style="margin:16px 0 0"><a class="mail" href="mailto:{site['email']}">{site['email']}</a></p></div>
<div><h2>{t('Na skróty', 'Shortcuts')}</h2><ul>
<li><a href="{U('speaking', 'materialy-prasowe')}">{t('Dla redakcji', 'For editors')}</a></li>
<li><a href="{U('speaking', 'dla-organizatorow')}">{t('Dla organizatorów', 'For event organisers')}</a></li>
<li><a href="{U('science', 'dydaktyka')}">{t('Dla studentów', 'For students')}</a></li>
<li><a href="{U('science', 'wspolpraca')}">{t('Dla partnerów badawczych', 'For research partners')}</a></li></ul></div>
<div><h2>{t('Strona', 'Site')}</h2><ul>{''.join(f'<li><a href="{U(k)}">{t(pl, en)}</a></li>' for k, pl, en in NAV[:4])}</ul></div>
<div><h2>{t('Gdzie indziej', 'Elsewhere')}</h2><ul>{links}<li><a href="{up()}feed.xml">RSS</a></li></ul></div>
</div>
<p class="bottom">© {TODAY.year} Wojciech Brzeziński</p>
</div></footer>
<script src="{up()}app.js" defer></script>
</body>
</html>
'''


def photo_credit(f):
    cr = next((p.get('credit') for p in bios['photos'] if p['file'] == f), '')
    return f'<figcaption class="meta">{t("fot.", "Photo:")} {e(cr)}</figcaption>' if cr else ''


def head(h1, lede='', crumbs=None, extra='', photo=None, label=''):
    c = ''
    if crumbs:
        c = '<nav class="crumbs" aria-label="' + t('Ścieżka', 'Breadcrumbs') + '">' + ' › '.join(f'<a href="{h}">{e(lab)}</a>' for h, lab in crumbs) + '</nav>'
    lab = f'<p class="label">{label}</p>' if label else ''
    ledes = ''.join(f'<p class="lede">{e(p.strip())}</p>' for p in str(lede or '').split('\n\n') if p.strip())
    if photo:
        return (f'<section class="page-head wrap with-photo"><div>{c}{lab}<h1>{h1}</h1>{ledes}{extra}</div>'
                f'<figure style="margin:0"><img src="{A(photo[0])}" alt="Wojciech Brzeziński" style="aspect-ratio:4/5;object-fit:cover;object-position:{photo[1]};width:100%">'
                + photo_credit(photo[0]) + '</figure></section>')
    return f'<section class="page-head wrap">{c}{lab}<h1>{h1}</h1>{ledes}{extra}</section>'


def section(id_, title, inner, right=''):
    if not inner:
        return ''
    return f'<section class="section wrap" id="{id_}"><div class="section-head"><h2>{title}</h2>{right}</div>{inner}</section>'


def entry(label, title_html, meta=''):
    return f'<div class="entry"><p class="label">{label}</p>{title_html}' + (f'<p class="meta">{meta}</p>' if meta else '') + '</div>'


def dated_row(d, title_html, meta='', right=''):
    return f'<div class="dated"><span class="d">{d}</span><div>{title_html}' + (f'<p class="meta">{meta}</p>' if meta else '') + f'</div><span class="o">{right}</span></div>'


def on_page(items):
    items = [(a, l) for a, l in items if a]
    return '<nav class="on-page" aria-label="' + t('Na tej stronie', 'On this page') + '">' + ''.join(f'<a href="#{a}">{l}</a>' for a, l in items) + '</nav>' if items else ''


# ---------------------------------------------------------------- materiały prasowe (wspólne: O mnie, Wystąpienia)
def press_kit(id_):
    bios_html = ''
    for kind, pl, en in (('short', 'Biogram krótki', 'Short biography'), ('long', 'Biogram długi', 'Long biography')):
        for L in ('pl', 'en'):
            txt = bios[kind][L]
            fid = f'bio-{kind}-{L}-{id_}'
            fname = f'biogram-{kind}-{L}.txt'
            bios_html += (f'<details class="bio"{" open" if (kind == "short" and L == LANG) else ""}><summary><span class="serif">{t(pl, en)} · {L.upper()}</span></summary>'
                          f'<div id="{fid}" lang="{L}">{paras(txt)}</div>'
                          f'<p class="actions"><button class="btn" type="button" data-copy="{fid}" data-done="{t("Skopiowano", "Copied")}">{t("Kopiuj", "Copy")}</button>'
                          f'<a class="btn" href="{A(fname)}" download>{t("Pobierz .txt", "Download .txt")}</a></p></details>')
    photos = ''
    for p in bios['photos']:
        cr = f'{t("fot.", "Photo:")} {e(p["credit"])}' if p.get('credit') else ''
        photos += (f'<figure><a href="{A(p["file"])}" download><img src="{A(p["file"])}" alt="Wojciech Brzeziński — {e(tr(p["caption"]))}" loading="lazy"></a>'
                   f'<figcaption class="meta">{e(tr(p["caption"]))} · <a class="link" href="{A(p["file"])}" download>JPG, {t("pełna rozdzielczość", "full resolution")}</a>' + (f'<br>{cr}' if cr else '') + '</figcaption></figure>')
    terms = f'<p class="meta" style="margin-top:16px">{e(tr(bios.get("photo_terms")))}</p>' if bios.get('photo_terms') else ''
    return section(id_, t('Biogramy i zdjęcia prasowe', 'Biographies and press photographs'),
                   f'<div class="cols-2 press-kit"><div>{bios_html}</div><div><div class="press">{photos}</div>{terms}</div></div>')


# ---------------------------------------------------------------- strony
BOOK = {b['slug']: b for b in books}


def book_short(b):
    return tr(b['desc']).strip().split('\n\n')[0]


def p_home():
    feat = ''
    f = pages.get('featured') or {}
    if f.get('type') == 'book' and f.get('ref') in BOOK:
        b = BOOK[f['ref']]
        feat = f'''<section class="section wrap" aria-labelledby="feat"><div class="section-head"><p class="label" id="feat">{t('Na pierwszym planie', 'In focus')}</p></div>
<div class="feature"><a href="{U('book', slug=b['slug'])}"><img class="cover" src="{A(b['cover'])}" alt="{t('Okładka książki', 'Book cover')}: {e(b['title'])}" width="376" height="531"></a>
<div><p class="label">{t('Książka', 'Book')} · {b['year']}</p><h2 lang="pl"><a href="{U('book', slug=b['slug'])}">{e(b['title'])}</a></h2>{f'<p class="sub" lang="pl">{e(b["subtitle"])}</p>' if b.get('subtitle') else ''}
<p class="desc">{e(book_short(b))}</p><p class="meta">{t('z Agatą Kaźmierską', 'with Agata Kaźmierska')} · {e(tr(b['publisher']))}{'' if LANG == 'pl' else ' · <span class="lang">In Polish</span>'}</p>
<p style="margin:16px 0 0"><a class="more" href="{U('book', slug=b['slug'])}">{t('O książce', 'About the book')} →</a></p></div></div></section>'''
    latest = ''.join(entry(kind_label(a) + ' · ' + e(a['outlet']), art_title(a), art_meta(a, outlet=False)) for a in ARTS[:5])
    body = f'''<section class="hero wrap"><div>
<h1 class="name">Wojciech Brzeziński</h1>
<p class="lede">{e(tr(pages['personal_statement']))}</p>
<p class="affil">{'<br>'.join(' '.join(f'<span class="nowrap">{e(tr(x))}</span>' for x in row) for row in pages['affiliations'])}</p></div>
<figure><img src="{A('portret-biurko.jpg')}" alt="Wojciech Brzeziński" width="2048" height="1366">{photo_credit('portret-biurko.jpg')}</figure></section>
{feat}
<div class="wrap section"><div class="cols-2">
<section class="latest" aria-labelledby="h-latest"><div class="section-head"><h2 id="h-latest">{t('Najnowsze publikacje', 'Latest publications')}</h2><a class="more" href="{U('writing')}">{t('Wszystkie teksty', 'All writing')} →</a></div>{latest}</section>
{now_section()}
</div></div>
{section('obszary', t('Czym się zajmuję', 'What I do'), '<div class="areas">' + ''.join(f'<a href="{U(x["key"])}"><h3>{e(tr(x["title"]))}</h3><p>{e(tr(x["text"]))}</p></a>' for x in pages['areas']) + '</div>')}
{section('na-skroty', t('Szukasz czegoś konkretnego?', 'Looking for something specific?'), shortcuts())}'''
    return page('home', t('Strona główna', 'Home'), body)


def shortcuts():
    sc = [(U('speaking', 'materialy-prasowe'), t('Dla redakcji', 'For editors'), t('biogramy, zdjęcia, kontakt', 'biographies, photos, contact')),
          (U('speaking', 'dla-organizatorow'), t('Dla organizatorów', 'For event organisers'), t('tematy i formy wystąpień', 'topics and formats')),
          (U('science', 'dydaktyka'), t('Dla studentów', 'For students'), t('zajęcia i materiały', 'courses and materials')),
          (U('science', 'wspolpraca'), t('Dla partnerów badawczych', 'For research partners'), t('zainteresowania i współpraca', 'interests and collaboration'))]
    return '<div class="shortcuts">' + ''.join(f'<a href="{h}"><span class="serif">{n}</span><span class="meta">{d}</span></a>' for h, n, d in sc) + '</div>'


def talk_date(x):
    """(data do porównań, etykieta). Gdy znany jest tylko rok albo miesiąc, do porównań służy ostatni dzień
    okresu — wydarzenie „marzec 2027” jest „najbliższe” do końca marca, a nie tylko do 1 marca."""
    d = x['date']
    if isinstance(d, int) or (isinstance(d, str) and re.fullmatch(r'\d{4}', d)):
        return dt.date(int(d), 12, 31), str(d)
    if isinstance(d, str) and re.fullmatch(r'\d{4}-\d{2}', d):   # RRRR-MM: znany tylko miesiąc
        y, m = map(int, d.split('-'))
        last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        return last, f'{MONTHS_NOM[LANG][m - 1]} {y}'
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return d, fdate(d)


def course_status(c):
    # current: kurs prowadzony w bieżącym roku akademickim (pole years); past/planned: z pola status lub z lat.
    ys = [str(y) for y in c.get('years') or []]
    if CURRENT_AY in ys:
        return 'current'
    if ys and all(y < CURRENT_AY for y in ys):
        return 'past'
    if ys and all(y > CURRENT_AY for y in ys):
        return 'planned'
    return c.get('status') or ''


def now_section():
    items = []
    for x in talks:
        d, ds = talk_date(x)
        if TODAY <= d <= TODAY + dt.timedelta(days=NOW_AHEAD_DAYS):
            items.append((0, d, entry(t('Wkrótce · ', 'Coming up · ') + ds, f'<span class="t">{e(tr(x["title"]))}</span>', e(tr(x['event'])) + ' · ' + e(tr(x['place'])))))
    for c in teaching.get('courses', []):
        if course_status(c) == 'current':
            title = f'<a href="{U("course", slug=c["slug"])}">{e(tr(c["title"]))}</a>' if c.get('page') else e(tr(c['title']))
            items.append((1, TODAY, entry(t('Dydaktyka', 'Teaching') + f' · {CURRENT_AY}', f'<span class="t">{title}</span>', e(tr(c['institution'])))))
    for x in sorted(talks, key=lambda x: talk_date(x)[0], reverse=True):
        d, ds = talk_date(x)
        if TODAY - dt.timedelta(days=NOW_PAST_DAYS) <= d < TODAY and len([i for i in items if i[0] == 2]) < NOW_PAST_MAX:
            items.append((2, d, entry(t('Wystąpienie · ', 'Talk · ') + ds, f'<span class="t"><a href="{U("speaking")}">{e(tr(x["title"]))}</a></span>', e(tr(x['event'])))))
    if not items:
        return ''
    items.sort(key=lambda i: i[0])
    return f'<section aria-labelledby="h-now"><div class="section-head"><h2 id="h-now">{t("Teraz i wkrótce", "Now and next")}</h2></div>{"".join(i[2] for i in items)}</section>'


def p_about():
    exp = ''.join(dated_row(e(str(tr(x['period']))), f'<span class="t">{e(x["org"])}</span>', e(tr(x['role'])) + (f'<br>{e(tr(x["desc"]))}' if x.get('desc') else '')) for x in experience)
    fel = ''.join(dated_row(e(x['period']), f'<span class="t">{e(tr(x["title"]))}</span>', e(tr(x['institution'])) + (f' · {e(tr(x["note"]))}' if x.get('note') else '')) for x in fellowships)
    aw = ''.join(dated_row(e(str(x['year'])), (f'<a class="t" href="{e(x["url"])}">{e(tr(x["title"]))}</a>' if x.get('url') else f'<span class="t">{e(tr(x["title"]))}</span>'), e(tr(x.get('note')))) for x in sorted(awards, key=lambda x: -x['year']))
    edu = ''.join(dated_row(e(x['year']), f'<span class="t">{e(tr(x["degree"]))}</span>', e(tr(x['school']))) for x in research.get('education', []))
    langs = research.get('languages', {}).get(LANG, '')
    body = head(t('O mnie', 'About'), tr(pages['personal_statement']), photo=('portret-postac.jpg', '50% 12%', 'Grażyna Makara'),
                extra=on_page([('przebieg', t('Przebieg pracy', 'Career')), ('stypendia' if fel else '', t('Stypendia', 'Fellowships')),
                               ('nagrody', t('Nagrody', 'Awards')), ('wyksztalcenie', t('Wykształcenie', 'Education')), ('biogramy', t('Biogramy i zdjęcia', 'Biographies and photos'))]))
    body += f'<div class="wrap section"><div class="prose about">{paras(tr(pages["about"]))}</div></div>'
    body += section('przebieg', t('Przebieg pracy', 'Career'), exp)
    body += section('stypendia', t('Stypendia', 'Fellowships'), fel)
    body += section('nagrody', t('Nagrody i wyróżnienia', 'Awards and distinctions'), aw)
    body += section('wyksztalcenie', t('Wykształcenie', 'Education'), edu + (f'<p class="meta" style="margin-top:16px">{e(langs)}</p>' if langs else ''))
    body += press_kit('biogramy')
    return page('about', t('O mnie', 'About'), body)


def p_writing():
    years = sorted({a['date'][:4] for a in ARTS if a['date']}, reverse=True)
    outl = sorted({a['outlet'] for a in ARTS})
    kinds = sorted({a['kind'] for a in ARTS})
    genres = [g for g in GENRES if any(a['genre'] == g for a in ARTS)]
    langs = sorted({a['lang'] for a in ARTS})
    lang_names = {'pl': t('polski', 'Polish'), 'en': t('angielski', 'English')}
    cos = sorted({c for a in ARTS for c in a['coauthors']})
    used_topics = [k for k in TOPICS if any(k in a['topics'] for a in ARTS)]
    kind_names = {'article': t('tekst', 'article'), 'podcast': 'podcast', 'newsletter': 'newsletter'}
    topics_btn = f'<li><button type="button" data-topic="" aria-pressed="true">{t("Wszystkie tematy", "All topics")}</button></li>' + ''.join(
        f'<li><button type="button" data-topic="{k}" aria-pressed="false">{topic(k)}</button></li>' for k in used_topics)
    sec = [o for o in outlets if o.get('listing') == 'secondary' and o.get('verified', True)]
    opt = lambda vals, names=None: ''.join(f'<option value="{e(v)}">{e(names.get(v, v) if names else v)}</option>' for v in vals)
    # Filtr języka: według języka publikacji (pole lang), pokazywany tylko gdy w danych są co najmniej dwa języki.
    lang_opts = (f'<label class="field">{t("Język publikacji", "Language of publication")}<select id="f-lang"><option value="">{t("wszystkie", "all")}</option>{opt(langs, lang_names)}</select></label>' if len(langs) > 1 else '')
    genre_opts = (f'<label class="field">{t("Forma", "Form")}<select id="f-genre"><option value="">{t("wszystkie", "all")}</option>{opt(genres, {g: t(GENRES[g][0], GENRES[g][1]) for g in genres})}</select></label>' if genres else '')
    body = head(t('Teksty', 'Writing'), tr(pages['writing_intro'])) + f'''
<section class="wrap section" id="archive" data-lang="{LANG}" style="margin-top:40px">
<form class="filters" role="search" onsubmit="return false">
<label class="field search">{t('Szukaj w tytułach', 'Search headlines')}<input id="f-q" type="search" autocomplete="off"></label>
<button class="filters-toggle" type="button" aria-expanded="false" aria-controls="more-filters">{t('Filtry', 'Filters')} <span class="count-active"></span></button>
<div class="more-filters" id="more-filters">
<label class="field">{t('Rok', 'Year')}<select id="f-year"><option value="">{t('wszystkie', 'all')}</option>{opt(years)}</select></label>
<label class="field">{t('Redakcja', 'Publication')}<select id="f-outlet"><option value="">{t('wszystkie', 'all')}</option>{opt(outl)}</select></label>
<label class="field">{t('Rodzaj', 'Type')}<select id="f-kind"><option value="">{t('wszystkie', 'all')}</option>{opt(kinds, kind_names)}</select></label>
<label class="field">{t('Współautorstwo', 'Co-author')}<select id="f-co"><option value="">{t('wszystkie', 'all')}</option>{opt(cos)}</select></label>
{genre_opts}{lang_opts}
<ul class="topics" aria-label="{t('Tematy', 'Topics')}">{topics_btn}</ul>
</div>
</form>
<div class="result-bar"><span class="count" role="status" aria-live="polite"></span><button class="link-btn clear" type="button" hidden>{t('Wyczyść filtry', 'Clear all filters')}</button></div>
<div class="results"></div>
<p style="margin:32px 0 0"><button class="btn load-more" type="button">{t('Pokaż starsze', 'Show older')}</button></p>
''' + (f'<p class="meta" style="margin-top:32px">{t("Krótsze formy", "Shorter pieces")}: ' + ', '.join(f'<a class="link" href="{e(o["url"])}">{e(o["name"])}</a>' for o in sec) + '.</p>' if sec else '') + f'''
</section>
<script>window.TOPICS={json.dumps({k: topic(k) for k in TOPICS}, ensure_ascii=False)};window.MONTHS={json.dumps(MONTHS[LANG], ensure_ascii=False)};</script>
<script src="{up()}teksty-{LANG}.js"></script>'''
    return page('writing', t('Teksty', 'Writing'), body)


def p_piece(a):
    global DEPTH
    DEPTH = 2
    same_series = [x for x in ARTS if a['series'] and x['series'] == a['series'] and x is not a][:6]
    related = [x for x in ARTS if x is not a and x not in same_series and set(x['topics']) & set(a['topics'])][:4]
    rel = lambda xs: ''.join(entry(kind_label(x) + ' · ' + e(x['outlet']), art_title(x), art_meta(x, outlet=False)) for x in xs)
    h1 = f'<span{f" lang={a['lang']}" if a["lang"] != LANG else ""}>{e(a["display_title"])}</span>'
    orig = f'<p class="meta">English headline: {e(a["title_en"])}</p>' if LANG == 'en' and a['title_en'] else ''
    lead = a['lead'] if LANG == 'pl' else (a['summary_en'] or '')
    meta = [kind_label(a), e(a['outlet'])]
    if a['date']:
        meta.append(fdate(a['date']))
    if LANG == 'en' and a['lang'] == 'pl':
        meta.append('<span class="lang">In Polish</span>')
    people = ''
    if a['coauthors']:
        people += f'<dt>{t("Autorzy", "Authors")}</dt><dd>Wojciech Brzeziński, {e(", ".join(a["coauthors"]))}</dd>'
    else:
        people += f'<dt>{t("Autor", "Author")}</dt><dd>Wojciech Brzeziński</dd>'
    if a['guests']:
        people += f'<dt>{t("Goście", "Guests")}</dt><dd>{e(", ".join(a["guests"]))}</dd>'
    if a['interviewees']:
        people += f'<dt>{t("Rozmówca" if len(a["interviewees"]) == 1 else "Rozmówcy", "Interviewee" if len(a["interviewees"]) == 1 else "Interviewees")}</dt><dd>{e(", ".join(a["interviewees"]))}</dd>'
    if a['topics']:
        people += f'<dt>{t("Tematy", "Topics")}</dt><dd>{", ".join(topic(k) for k in a["topics"])}</dd>'
    if a['series']:
        people += f'<dt>{t("Cykl", "Series")}</dt><dd lang="pl">{e(a["series"])}</dd>'
    cta = t(f'Przeczytaj cały tekst w {LOCATIVE.get(a["outlet"], a["outlet"])}', f'Read the original article in {a["outlet"]}')
    if a['kind'] == 'podcast':
        cta = t(f'Posłuchaj w {LOCATIVE.get(a["outlet"], a["outlet"])}', f'Listen in {a["outlet"]}')
    body = f'''<article class="wrap page-head"><nav class="crumbs" aria-label="{t('Ścieżka', 'Breadcrumbs')}"><a href="{U('writing')}">{t('Teksty', 'Writing')}</a></nav>
<p class="label">{' · '.join(meta)}</p>
<h1 class="article-title">{h1}</h1>{orig}
<div class="side-layout" style="margin-top:32px"><div class="prose">
{f'<p class="lede" style="margin:0">{e(lead)}</p>' if lead else ''}
<p style="margin-top:24px"><a class="btn solid" href="{e(a['url'])}">{e(cta)} →</a></p>
{f'<p class="meta"><a class="link" href="{e(a["alt_lang_url"])}">{t("Pełny tekst w innym języku", "Full text in English")}</a></p>' if a['alt_lang_url'] else ''}</div>
<aside><dl class="facts stacked">{people}</dl></aside></div></article>
{section('cykl', t('W tym cyklu', 'In this series'), rel(same_series))}
{section('powiazane', t('Na podobny temat', 'Related'), rel(related))}'''
    out = page('piece', a['display_title'], body, desc=lead or '', slug=a['slug'])
    DEPTH = 1
    return out


def p_books():
    rows = ''
    for b in books:
        note = f'<p style="margin:12px 0 0"><span class="label special">{e(tr(b["note"]))}</span></p>' if b.get('note') else ''
        rows += f'''<article class="book"><a href="{U('book', slug=b['slug'])}"><img class="cover" src="{A(b['cover'])}" alt="{t('Okładka', 'Cover')}: {e(b['title'])}" width="376" height="531"></a><div>
<p class="label">{e(tr(b['publisher']))} · {b['year']}</p><h2 lang="pl"><a href="{U('book', slug=b['slug'])}">{e(b['title'])}</a></h2>{f'<p class="sub" lang="pl">{e(b["subtitle"])}</p>' if b.get('subtitle') else ''}
<p style="margin:16px 0 0;max-width:40em">{e(book_short(b))}</p><p class="meta">{t('z Agatą Kaźmierską', 'with Agata Kaźmierska')}{'' if LANG == 'pl' else ' · <span class="lang">In Polish</span>'}</p>{note}
<p style="margin:16px 0 0"><a class="more" href="{U('book', slug=b['slug'])}">{t('O książce', 'About the book')} →</a></p></div></article>'''
    tl = ''.join(dated_row(str(x.get('year', '')), f'<span class="t">{e(x["title"])} — {t("polski przekład", "Polish translation")}</span>', e(tr(x['desc']))) for x in translations)
    body = head(t('Książki', 'Books'), tr(pages['books_intro'])) + f'<section class="wrap section" style="margin-top:40px">{rows}</section>' + section('przeklady', t('Przekłady', 'Translations'), tl)
    return page('books', t('Książki', 'Books'), body)


def p_book(b):
    global DEPTH
    DEPTH = 2
    ed = (b.get('editions') or [{}])[0] if b.get('editions') else {}
    facts = f'<dt>{t("Autorzy", "Authors")}</dt><dd>{e(", ".join(b["authors"]))}</dd><dt>{t("Wydawca", "Publisher")}</dt><dd>{e(tr(b["publisher"]))}</dd>'
    facts += f'<dt>{t("Rok wydania", "Published")}</dt><dd>{fdate(ed["date"]) if ed.get("date") else b["year"]}</dd>'
    if ed.get('pages'):
        facts += f'<dt>{t("Liczba stron", "Pages")}</dt><dd>{ed["pages"]}</dd>'
    if ed.get('isbn'):
        facts += f'<dt>ISBN</dt><dd>{e(ed["isbn"])}</dd>'
    facts += f'<dt>{t("Język", "Language")}</dt><dd>{t("polski", "Polish")}</dd>'
    if b.get('note'):
        facts += f'<dt>{t("Wyróżnienie", "Distinction")}</dt><dd>{e(tr(b["note"]))}</dd>'
    rel = [x for x in ARTS if x['url'] in (b.get('related') or [])]
    def lst(key, pl, en):
        xs = b.get(key) or []
        return section(key, t(pl, en), ''.join(entry(e(tr(x.get('label', ''))), f'<span class="t"><a href="{e(x.get("url", "#"))}">{e(tr(x.get("title", "")))}</a></span>', e(tr(x.get('note', '')))) for x in xs))
    body = f'''<section class="wrap page-head"><nav class="crumbs" aria-label="{t('Ścieżka', 'Breadcrumbs')}"><a href="{U('books')}">{t('Książki', 'Books')}</a></nav>
<div class="book single"><img class="cover" src="{A(b['cover'])}" alt="{t('Okładka', 'Cover')}: {e(b['title'])}" width="376" height="531">
<div><p class="label">{t('Książka', 'Book')} · {b['year']}{'' if LANG == 'pl' else ' · <span class="lang">In Polish</span>'}</p><h1 lang="pl" style="margin-top:8px">{e(b['title'])}</h1>{f'<p class="sub big" lang="pl">{e(b["subtitle"])}</p>' if b.get('subtitle') else ''}
<div class="prose" style="margin-top:20px">{paras(tr(b['desc']))}</div>
<dl class="facts">{facts}</dl>
{f'<p style="margin:24px 0 0"><a class="btn solid" href="{e(b["url"])}">{t("Strona książki u wydawcy", "Publisher’s page")} →</a></p>' if b.get('url') else ''}</div></div></section>
{lst('reviews', 'Recenzje', 'Reviews')}{lst('interviews', 'Rozmowy o książce', 'Interviews')}{lst('events', 'Spotkania autorskie', 'Author events')}
{section('fragment', t('Fragment', 'Excerpt'), f'<div class="panel prose">{paras(tr(b["excerpt"]))}</div>' if b.get('excerpt') else '')}
{section('powiazane', t('Powiązane teksty', 'Related writing'), ''.join(entry(e(x['outlet']), art_title(x), '') for x in rel))}'''
    out = page('book', b['title'], body, desc=book_short(b), slug=b['slug'])
    DEPTH = 1
    return out


def p_science():
    sci = pages['science']
    groups = {'current': '', 'past': '', 'planned': '', '': ''}
    for c in teaching.get('courses', []):
        title = f'<a class="t" href="{U("course", slug=c["slug"])}">{e(tr(c["title"]))}</a>' if c.get('page') else f'<span class="t">{e(tr(c["title"]))}</span>'
        if tr(c.get('desc')):
            title += f'<p class="small" style="margin:4px 0 0">{e(tr(c["desc"]))}</p>'
        right = f'<a class="more" href="{U("course", slug=c["slug"])}">{t("Strona kursu", "Course page")} →</a>' if c.get('page') else ''
        yrs = ', '.join(str(y) for y in c.get('years') or [])
        st_ = course_status(c)
        if st_ == 'current' and c.get('semester'):
            yrs = tr(c['semester'])
        groups[st_] += dated_row(e(yrs), title, e(tr(c['institution'])) + (f' · {e(tr(c["unit"]))}' if c.get('unit') else ''), right)
    sub = lambda h, html: f'<h3 class="label" style="margin:32px 0 8px">{h}</h3>{html}' if html else ''
    courses = (sub(t(f'Rok akademicki {CURRENT_AY}', f'Academic year {CURRENT_AY}'), groups['current'])
               + sub(t('Planowane kursy', 'Upcoming courses'), groups['planned'])
               + sub(t('Wcześniejsze kursy', 'Previous courses'), groups['past'])
               + sub(t('Inne kursy', 'Other courses'), groups['']))
    workshops = ''.join(dated_row(talk_date(x)[1], f'<span class="t">{e(tr(x["title"]))}</span>', ' · '.join(v for v in [e(tr(x['event'])), e(tr(x['place'])), e(tr(x.get('role', '')))] if v))
                        for x in sorted(talks, key=lambda x: talk_date(x)[0], reverse=True) if x.get('type') == 'workshop')
    training = ''.join(dated_row(e(x['period']), f'<span class="t">{e(tr(x["title"]))}</span>', e(tr(x['note']))) for x in teaching.get('training', []) if x.get('kind') == 'workshop') + workshops
    boards = ''.join(dated_row(e(x['period']), f'<span class="t">{e(tr(x["title"]))}</span>', e(tr(x['note']))) for x in teaching.get('training', []) if x.get('kind') != 'workshop')
    projects = ''.join(entry(e(tr(x.get('label', ''))), f'<span class="t">{e(tr(x.get("title", "")))}</span>', e(tr(x.get('note', '')))) for x in research.get('projects', []))
    pubs = ''.join(entry(e(str(x.get('year', ''))), f'<span class="t">{e(x.get("title", ""))}</span>', e(x.get('venue', ''))) for x in research.get('publications', []))
    body = head(t('Nauka', 'Research & Teaching'), tr(sci['intro']), extra=on_page([('dydaktyka', t('Dydaktyka', 'Teaching')), ('badania', t('Zainteresowania badawcze', 'Research interests')), ('wspolpraca', t('Współpraca naukowa', 'Research collaboration'))]))
    body += section('dydaktyka', t('Dydaktyka', 'Teaching'), f'<div class="prose">{paras(tr(sci["teaching"]))}</div><div style="margin-top:24px">{courses}</div>')
    body += section('szkolenia', t('Szkolenia i warsztaty', 'Training and workshops'), training)
    body += section('rady', t('Rady i jury', 'Boards and juries'), boards)
    body += section('badania', t('Zainteresowania badawcze', 'Research interests'), f'<div class="side-layout"><div class="prose">{paras(tr(sci["research"]))}</div><aside><p class="label">ORCID</p><p style="margin:8px 0 0"><a class="link" href="https://orcid.org/{site["links"][2]["url"].rsplit("/", 1)[-1]}">{site["links"][2]["url"].rsplit("/", 1)[-1]}</a></p></aside></div>')
    body += section('projekty', t('Projekty badawcze', 'Research projects'), projects)
    body += section('publikacje', t('Publikacje naukowe', 'Academic publications'), pubs)
    body += section('wspolpraca', t('Współpraca naukowa', 'Research collaboration'), f'<div class="prose">{paras(tr(sci["collaboration"]))}<p><a class="more" href="{U("contact")}">{t("Napisz do mnie", "Get in touch")} →</a></p></div>')
    return page('science', t('Nauka', 'Research & Teaching'), body)


def p_course(c):
    global DEPTH
    DEPTH = 2
    facts = f'<dt>{t("Uczelnia", "University")}</dt><dd>{e(tr(c["institution"]))}</dd>'
    if c.get('unit'):
        facts += f'<dt>{t("Program", "Programme")}</dt><dd>{e(tr(c["unit"]))}</dd>'
    if c.get('period'):
        facts += f'<dt>{t("Rok akademicki", "Academic year")}</dt><dd>{e(c["period"])}</dd>'
    if c.get('language'):
        facts += f'<dt>{t("Język zajęć", "Language")}</dt><dd>{e(tr(c["language"]))}</dd>'
    if c.get('format') and tr(c['format']):
        facts += f'<dt>{t("Forma", "Format")}</dt><dd>{e(tr(c["format"]))}</dd>'
    facts += f'<dt>{t("Prowadzący", "Teaching")}</dt><dd>Wojciech Brzeziński' + (f', {e(", ".join(c["co_teachers"]))}' if c.get('co_teachers') else '') + '</dd>'
    sched = ''.join(dated_row(fdate(s['date']), f'<span class="t">{t("Zajęcia", "Session")} {i}</span>', e(s.get('time', ''))) for i, s in enumerate(c.get('schedule') or [], 1))
    reading = ''.join(entry(t('Lektura', 'Reading'), f'<span class="t">{e(r["title"])}</span>', e(tr(r.get('note', '')))) for r in c.get('reading') or [])
    mats = ''.join(f'<li><a href="{e(m["url"])}">{e(tr(m["title"]))}</a></li>' for m in c.get('materials') or [])
    aside = ''
    if c.get('syllabus') or mats:
        aside = f'<aside class="panel"><p class="label">{t("Materiały", "Materials")}</p><ul class="link-list" style="list-style:none;padding:0;margin:8px 0 0;line-height:2.1">' + (f'<li><a href="{e(c["syllabus"])}">{t("Sylabus", "Syllabus")} (PDF)</a></li>' if c.get('syllabus') else '') + mats + '</ul></aside>'
    desc = tr(c.get('desc'))
    body = f'''<section class="wrap page-head"><nav class="crumbs" aria-label="{t('Ścieżka', 'Breadcrumbs')}"><a href="{U('science')}">{t('Nauka', 'Research & Teaching')}</a> › <a href="{U('science', 'dydaktyka')}">{t('Dydaktyka', 'Teaching')}</a></nav>
<p class="label">{e(tr(c['institution']))}{(' · ' + e(c['period'])) if c.get('period') else ''}</p><h1 style="margin-top:10px"{' lang="en"' if LANG == 'pl' and tr(c.get('language')) == 'angielski' else ''}>{e(tr(c['title']))}</h1>
{f'<p class="lede">{e(desc)}</p>' if desc else ''}<dl class="facts">{facts}</dl></section>
<div class="wrap section"><div class="{'side-layout' if aside else ''}"><div>
{section('harmonogram', t('Harmonogram mojej części zajęć', 'Schedule (my sessions)'), sched).replace('section wrap', 'section')}
{section('literatura', t('Literatura', 'Reading'), reading).replace('section wrap', 'section')}
</div>{aside}</div></div>'''
    out = page('course', tr(c['title']), body, slug=c['slug'])
    DEPTH = 1
    return out


def p_speaking():
    sp = pages['speaking']
    up_, past = [], []
    for x in sorted(talks, key=lambda x: talk_date(x)[0], reverse=True):
        d, ds = talk_date(x)
        row = dated_row(ds, f'<span class="t">{e(tr(x["title"]))}</span>', ' · '.join(v for v in [e(tr(x['event'])), e(tr(x['place'])), e(tr(x.get('role', '')))] if v),
                        f'<a class="more" href="#nagrania">{t("Nagranie", "Recording")} →</a>' if x.get('video') else '')
        (up_ if d >= TODAY else past).append(row)
    videos = ''.join(f'''<div class="cols-2 video-row"><a class="video" href="{e(x['url'])}"><img src="https://img.youtube.com/vi/{e(x["video"])}/hqdefault.jpg" alt="" loading="lazy" onerror="this.remove()"><span class="play" aria-hidden="true"></span></a>
<div><p class="label">{talk_date(x)[1]}</p><h3 style="margin-top:6px">{e(tr(x['title']))}</h3><p class="meta">{e(tr(x['event']))} · {e(tr(x['place']))}{'' if LANG == 'pl' else ' · <span class="lang">In Polish</span>'}</p>
{f'<p class="small">{e(tr(x["video_note"]))}</p>' if x.get('video_note') else ''}<p><a class="more" href="{e(x['url'])}">{t('Obejrzyj w YouTube', 'Watch on YouTube')} →</a></p></div></div>''' for x in talks if x.get('video'))
    topics = ''.join(f'<article class="rule-top topic"><h3>{e(tr(x["title"]))}</h3><p class="small">{e(tr(x["text"]))}</p></article>' for x in sp['topics'])
    body = head(t('Wystąpienia', 'Speaking'), tr(sp['intro']), photo=('portret-ciemne-tlo.jpg', '58% 30%'),
                extra=on_page([('najblizsze' if up_ else '', t('Najbliższe', 'Upcoming')), ('archiwum', t('Wcześniejsze', 'Past events')), ('nagrania' if videos else '', t('Nagrania', 'Recordings')),
                               ('tematy', t('O czym opowiadam', 'Selected topics')), ('dla-organizatorow', t('Dla organizatorów', 'For organisers'))]))
    body += section('najblizsze', t('Najbliższe wydarzenia', 'Upcoming events'), ''.join(up_))
    body += section('archiwum', t('Wcześniejsze wystąpienia', 'Past events'), ''.join(past))
    body += section('nagrania', t('Nagrania', 'Recordings'), videos)
    body += section('tematy', t('O czym opowiadam', 'Selected topics'), f'<div class="cols-2 topics-grid">{topics}</div>')
    body += section('dla-organizatorow', t('Dla organizatorów', 'For organisers'), f'<div class="prose">{paras(tr(sp["organisers"]))}<p><a class="link" href="mailto:{site["email"]}">{site["email"]}</a></p></div>')
    body += press_kit('materialy-prasowe')
    return page('speaking', t('Wystąpienia', 'Speaking'), body)


SERIES = {s['slug']: s for s in media.get('series', [])}


def series_eps(s):
    if not s.get('episodes_from_archive'):
        return []
    eps = sorted([a for a in ARTS if a['series'] == s['episodes_from_archive']], key=lambda a: a['episode'] or 0, reverse=True)
    for a in eps:
        if not a['guests'] and a['episode'] in (s.get('episode_guests') or {}):
            a['guests'] = s['episode_guests'][a['episode']]
    return eps


def p_av():
    cards = ''
    for s in media.get('series', []):
        first = tr(s['desc']).strip().split('\n\n')[0]
        meta = [e(tr(s['publisher'])), e(tr(s['role']))]
        per = s.get('period_en') if LANG == 'en' and s.get('period_en') else s.get('period')
        if per:
            meta.append(e(per))
        cards += f'''<article class="rule-top"><p class="label">{t('Podcast', 'Podcast') if s['type'] == 'podcast' else t('Telewizja', 'Television')}</p>
<h3 class="series-title" lang="pl"><a href="{U('series', slug=s['slug'])}">{e(s['title'])}</a></h3><p class="small">{e(first)}</p><p class="meta">{' · '.join(meta)}</p>
<p><a class="more" href="{U('series', slug=s['slug'])}">{t('Więcej o cyklu', 'About the series')} →</a></p></article>'''
    guests = ''.join(dated_row(fdate(str(g['date'])), f'<span class="t"><a href="{e(g["url"])}"{"" if LANG == "pl" else " lang=\"pl\""}>{e(tr(g["title"]))}</a></span>' + (f'<span class="title-tr">{e(g["about_en"])}</span>' if LANG == 'en' and g.get('about_en') else ''),
                               ' · '.join(x for x in [e(g['station']), e(tr(g.get('note', ''))), '' if LANG == 'pl' else '<span class="lang">In Polish</span>'] if x))
                     for g in sorted(media.get('guest') or [], key=lambda g: str(g['date']), reverse=True))
    tv = ''.join(dated_row(e(str(tr(x['period']))), f'<span class="t">{e(x["org"])}</span>', e(tr(x['role']))) for x in experience if x['org'] in ('Polsat News', 'TVP1', 'TVP Kraków', 'TVN'))
    body = head(t('Audio i wideo', 'Audio & Video'), tr(pages['av_intro']))
    body += section('cykle', t('Moje programy', 'My programmes'), f'<div class="cols-2">{cards}</div>')
    body += section('goscinnie', t('Gościnnie w mediach', 'Guest appearances'), guests)
    body += section('telewizja', t('Praca w telewizji', 'Television work'), tv)
    return page('av', t('Audio i wideo', 'Audio & Video'), body)


def series_visual(s):
    if s.get('image') and os.path.exists(os.path.join(OUT, 'assets', s['image'])):
        return f'<figure class="identity-img"><img src="{A(s["image"])}" alt="{e(s["title"])}"></figure>'
    return f'<div class="identity dark" aria-hidden="true"><p class="label">{t("Podcast", "Podcast") if s["type"] == "podcast" else e(tr(s["publisher"]))}</p><p class="serif">{e(s["title"])}</p></div>'


def p_series(s):
    global DEPTH
    DEPTH = 2
    eps = series_eps(s)
    facts = f'<dt>{t("Wydawca", "Publisher") if s["type"] == "podcast" else t("Stacja", "Channel")}</dt><dd>{e(tr(s["publisher"]))}</dd><dt>{t("Rola", "Role")}</dt><dd>{e(tr(s["role"]))}</dd>'
    per = s.get('period_en') if LANG == 'en' and s.get('period_en') else s.get('period')
    if per:
        facts += f'<dt>{t("Okres", "Period")}</dt><dd>{e(per)}</dd>'
    if s.get('partners'):
        facts += f'<dt>{t("Partnerzy", "Partners")}</dt><dd>{e(", ".join(s["partners"]))}</dd>'
    links = ''.join(f'<li><a href="{e(l["url"])}">{e(tr(l["label"]))}</a></li>' for l in s.get('links', []))
    if links:
        facts += f'<dt>{t("Gdzie słuchać" if s["type"] == "podcast" else "Gdzie obejrzeć", "Listen" if s["type"] == "podcast" else "Watch")}</dt><dd><ul class="link-list plain">{links}</ul></dd>'
    def ep(a):
        many = len(a['guests']) > 1
        g = (t('goście: ' if many else 'gość: ', 'guests: ' if many else 'guest: ') + e(', '.join(a['guests']))) if a['guests'] else ''
        d = fdate(a['date']) if a['date'] else ''
        return dated_row(f'#{a["episode"]}' if a['episode'] else '', art_title(a), ' · '.join(x for x in (d, g) if x), f'<a class="more" href="{e(a["url"])}">{t("Słuchaj", "Listen")} →</a>')
    eps_html = ''.join(ep(a) for a in eps)
    body = f'''<section class="wrap page-head"><nav class="crumbs" aria-label="{t('Ścieżka', 'Breadcrumbs')}"><a href="{U('av')}">{t('Audio i wideo', 'Audio & Video')}</a></nav>
<div class="series-head"><div><p class="label">{t('Podcast', 'Podcast') if s['type'] == 'podcast' else t('Program telewizyjny', 'Television programme')}{'' if LANG == 'pl' else ' · <span class="lang">In Polish</span>'}</p>
<h1 lang="pl" style="margin-top:10px">{e(s['title'])}</h1><div class="prose" style="margin-top:16px">{paras(tr(s['desc']))}</div><dl class="facts">{facts}</dl></div>
{series_visual(s)}</div>{f'<p class="meta funding">{e(tr(s["funding"]))}</p>' if s.get('funding') else ''}</section>
{section('odcinki', t('Odcinki', 'Episodes'), eps_html)}'''
    out = page('series', s['title'], body, desc=tr(s['desc']).split('\n\n')[0], slug=s['slug'])
    DEPTH = 1
    return out


def p_contact():
    links = [(U('speaking', 'materialy-prasowe'), t('Redakcje', 'Editors'), t('Biogramy i zdjęcia prasowe', 'Biographies and press photographs')),
             (U('speaking', 'dla-organizatorow'), t('Organizatorzy wydarzeń', 'Event organisers'), t('Tematy i formy wystąpień', 'Topics and formats')),
             (U('science', 'dydaktyka'), t('Studenci', 'Students'), t('Prowadzone zajęcia', 'Courses I teach')),
             (U('science', 'wspolpraca'), t('Partnerzy badawczy', 'Research partners'), t('Zainteresowania i współpraca naukowa', 'Research interests and collaboration'))]
    grid = '<div class="cols-2 contact-links">' + ''.join(f'<div class="rule-top"><p class="label">{a}</p><p class="small" style="margin:6px 0 0"><a class="link" href="{h}">{b}</a></p></div>' for h, a, b in links) + '</div>'
    elsewhere = ''.join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site['links'])
    body = head(t('Kontakt', 'Contact'), tr(pages['contact'])) + f'''
<div class="wrap section" style="margin-top:32px"><div class="side-layout"><div>
<p class="serif contact-mail"><a href="mailto:{site['email']}">{site['email']}</a></p>
<div style="margin-top:48px">{grid}</div></div>
<aside><p class="label">{t('Gdzie indziej', 'Elsewhere')}</p><ul class="link-list plain" style="margin-top:8px;line-height:2.1">{elsewhere}</ul></aside></div></div>'''
    return page('contact', t('Kontakt', 'Contact'), body)


# ---------------------------------------------------------------- zapis
def write(rel, s):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def main():
    global LANG, DEPTH
    for s in media.get('series', []):
        series_eps(s)
    for L in ('pl', 'en'):
        LANG, DEPTH = L, 1
        i = 0 if L == 'pl' else 1
        for k, fn in (('home', p_home), ('about', p_about), ('writing', p_writing), ('books', p_books), ('science', p_science),
                      ('speaking', p_speaking), ('av', p_av), ('contact', p_contact)):
            write(f'{L}/{PAGES[k][i]}', fn())
        for a in ARTS:
            write(f'{L}/{SUBDIR["piece"][i]}/{a["slug"]}.html', p_piece(a))
        for b in books:
            write(f'{L}/{SUBDIR["book"][i]}/{b["slug"]}.html', p_book(b))
        for c in teaching.get('courses', []):
            if c.get('page'):
                write(f'{L}/{SUBDIR["course"][i]}/{c["slug"]}.html', p_course(c))
        for s in media.get('series', []):
            write(f'{L}/{SUBDIR["series"][i]}/{s["slug"]}.html', p_series(s))
        # dane archiwum dla JS
        js = [{'slug': a['slug'], 'title': a['display_title'], 'title_en': a['title_en'], 'outlet': a['outlet'], 'date': a['date'], 'kind': a['kind'],
               'topics': a['topics'], 'co': a['coauthors'], 'iv': a['interviewees'], 'genre': a['genre'], 'guests': a['guests'], 'lang': a['lang'], 'series': a['series']} for a in ARTS]
        write(f'teksty-{L}.js', f'window.ARTICLES={json.dumps(js, ensure_ascii=False)};window.PIECE_DIR="{SUBDIR["piece"][i]}/";')
    # biogramy do pobrania
    for kind in ('short', 'long'):
        for L in ('pl', 'en'):
            write(f'assets/biogram-{kind}-{L}.txt', bios[kind][L].strip() + '\n')
    # RSS (najnowsze 30 z datą)
    items = ''.join(f'<item><title>{e(a["display_title"])}</title><link>{e(a["url"])}</link><pubDate>{a["date"]}</pubDate></item>' for a in ARTS if a['date'])
    write('feed.xml', f'<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>Wojciech Brzeziński</title><link>{site["domain"]}</link><description>{e(pages["personal_statement"]["pl"])}</description>{items}</channel></rss>')
    print('ok', len(ARTS), 'tekstów;', sum(1 for a in ARTS if a['date']), 'z datą')


if __name__ == '__main__':
    main()
