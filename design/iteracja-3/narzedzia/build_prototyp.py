#!/usr/bin/env python3
"""Generator prototypu (iteracja 3). Dane z content/*.yml i data/articles.json; nic nie jest dopisywane poza oznaczonymi przykładami."""
import json, os, re, shutil, sys, html
import yaml

REPO = sys.argv[1]
OUT = sys.argv[2]
C = lambda n: yaml.safe_load(open(os.path.join(REPO, 'content', n), encoding='utf-8'))
site, books, teaching, research, talks = C('site.yml'), C('books.yml'), C('teaching.yml'), C('research.yml'), C('talks.yml')
# research.yml: przecinek w nawiasie rozcina wpis (błąd YAML w danych) — w prototypie poprawiamy tekst, plik źródłowy zostaje bez zmian
for _i in research['interests']:
    if str(_i.get('pl','')).startswith('Regulacja AI i platform'): _i['pl'] = 'Regulacja AI i platform (AI Act, DSA)'
experience, awards, projects, outlets, overrides = C('experience.yml'), C('awards.yml'), C('projects.yml'), C('outlets.yml'), C('overrides.yml')
import datetime
def _fix(o):
    if isinstance(o, dict): return {k: _fix(v) for k, v in o.items()}
    if isinstance(o, list): return [_fix(v) for v in o]
    if isinstance(o, str): return o.replace('WybierAI: algorytm demokracji', 'WybierAI: algorytmy demokracji')
    return o
site, awards = _fix(site), _fix(awards)
for _t in talks:
    if _t.get('video') == 'DCudkozuQns': _t['date'] = datetime.date(2026, 9, 7)
books[0]['url'] = 'https://wydawnictwoport.pl/ksiazki/krzemowa-kompania/'
books[0]['isbn'] = '978-83-68380-56-9'
articles_raw = json.load(open(os.path.join(REPO, 'data', 'articles.json'), encoding='utf-8'))
e = html.escape

LANG = 'pl'
def t(pl, en): return pl if LANG == 'pl' else en
def tr(d):
    if isinstance(d, dict): return d.get(LANG) or d.get('pl') or ''
    return d or ''

SAMPLE = lambda: f'<span class="tag-sample">{t("przykład", "sample")}</span>'
MONTHS = {'pl': ['stycznia', 'lutego', 'marca', 'kwietnia', 'maja', 'czerwca', 'lipca', 'sierpnia', 'września', 'października', 'listopada', 'grudnia'],
          'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']}
TOPICS = {'ai': ('Sztuczna inteligencja', 'Artificial intelligence'), 'bigtech': ('Big Tech', 'Big Tech'), 'disinfo': ('Dezinformacja', 'Disinformation'),
          'cyber': ('Cyberbezpieczeństwo', 'Cybersecurity'), 'space': ('Kosmos', 'Space'), 'climate': ('Klimat i przyroda', 'Climate & nature'),
          'science': ('Nauka', 'Science'), 'world': ('Polityka i świat', 'Politics & world')}

def fdate(d):
    if not d: return ''
    p = str(d).split('-')
    if len(p) == 3:
        return f'{int(p[2])} {MONTHS[LANG][int(p[1])-1]} {p[0]}' if LANG == 'pl' else f'{int(p[2])} {MONTHS[LANG][int(p[1])-1]} {p[0]}'
    return p[0]

PAGES = {
    'home': ('index.html', 'index.html'), 'about': ('o-mnie.html', 'about.html'), 'writing': ('teksty.html', 'writing.html'),
    'piece': ('tekst-algorytmy-demokracji-deepfake.html', 'writing-algorithms-of-democracy-deepfake.html'),
    'books': ('ksiazki.html', 'books.html'), 'book': ('ksiazka-krzemowa-kompania.html', 'book-krzemowa-kompania.html'),
    'science': ('nauka.html', 'research-teaching.html'), 'course': ('kurs-media-a-nauka.html', 'course-science-and-the-media.html'),
    'speaking': ('wystapienia.html', 'speaking.html'), 'av': ('audio-i-wideo.html', 'audio-video.html'),
    'podcast': ('podcast-milego-antropocenu.html', 'podcast-milego-antropocenu.html'), 'contact': ('kontakt.html', 'contact.html'),
}
NAV = [('about', 'O mnie', 'About'), ('writing', 'Teksty', 'Writing'), ('books', 'Książki', 'Books'), ('science', 'Nauka', 'Research & Teaching'),
       ('speaking', 'Wystąpienia', 'Speaking'), ('av', 'Audio i wideo', 'Audio & Video'), ('contact', 'Kontakt', 'Contact')]
PARENT = {'piece': 'writing', 'book': 'books', 'course': 'science', 'podcast': 'av'}
def U(key, anchor=''): return PAGES[key][0 if LANG == 'pl' else 1] + (('#' + anchor) if anchor else '')
def OTHER(key): return f"../{'en' if LANG == 'pl' else 'pl'}/" + PAGES[key][1 if LANG == 'pl' else 0]

# ---------- dane tekstów ----------
hidden = {k for k, v in overrides.items() if isinstance(v, dict) and v.get('hidden')}
PIECE_URL = 'https://www.tygodnikpowszechny.pl/algorytmy-demokracji-2023-deepfake-ktory-moze-wplynac-na-wynik-wyborow-juz-sie-stalo-184959'
ARTS = []
for a in articles_raw:
    if a.get('kind') == 'sponsored' or a['url'] in hidden: continue
    ov = overrides.get(a['url'], {}) if isinstance(overrides.get(a['url']), dict) else {}
    ARTS.append({'url': a['url'], 'title': a['title'], 'title_en': ov.get('title_en', ''), 'outlet': a['outlet'], 'date': a.get('date') or '',
                 'kind': a.get('kind') or 'article', 'topics': a.get('topics') or [],
                 'co': [p for p in (a.get('people') or []) if p == 'Agata Kaźmierska'], 'piece': a['url'] == PIECE_URL})

def art_title(a):
    if LANG == 'en' and a['title_en']: return e(a['title_en']) + '<span class="lang">PL</span>'
    if LANG == 'en': return f'<span lang="pl">{e(a["title"])}</span><span class="lang">PL only</span>'
    return e(a['title'])

def art_href(a): return U('piece') if a['piece'] else a['url']

# ---------- szkielet strony ----------
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' \
        '<link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">'
PAL = "<script>(function(){var p;try{p=new URLSearchParams(location.search).get('p')||localStorage.getItem('wb-palette')}catch(e){}document.documentElement.setAttribute('data-palette',p==='a'?'a':'b')})()</script>"

def page(key, title, body, desc=''):
    cur = PARENT.get(key, key)
    nav = ''.join(f'<li><a href="{U(k)}"' + (' aria-current="page"' if k == cur else '') + f'>{t(pl, en)}</a></li>' for k, pl, en in NAV)
    lang_sw = (f'<span aria-current="true">PL</span> / <a href="{OTHER(key)}" lang="en" hreflang="en">EN</a>' if LANG == 'pl'
               else f'<a href="{OTHER(key)}" lang="pl" hreflang="pl">PL</a> / <span aria-current="true">EN</span>')
    foot_links = ''.join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site['links'][:3])
    full_title = (title + ' — ' if key != 'home' else '') + 'Wojciech Brzeziński'
    return f'''<!doctype html>
<html lang="{LANG}" data-palette="b">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc or t('Zajmuję się nauką, technologią i tym, jak zmieniają nasze społeczeństwo.', 'I explore science, technology, and how they shape our society.'))}">
<link rel="alternate" hreflang="{'en' if LANG == 'pl' else 'pl'}" href="{OTHER(key)}">
{PAL}
{FONTS}
<link rel="stylesheet" href="../style.css">
</head>
<body>
<a class="skip" href="#tresc">{t('Przejdź do treści', 'Skip to content')}</a>
<div class="proto" role="region" aria-label="{t('Pasek prototypu', 'Prototype bar')}"><div class="wrap">
<b>{t('Prototyp · iteracja 3', 'Prototype · iteration 3')}</b>
<span>{t('Paleta', 'Palette')}:</span>
<button type="button" data-set-palette="a" aria-pressed="false">A · {t('oliwka', 'olive')}</button>
<button type="button" data-set-palette="b" aria-pressed="true">B · {t('butelkowa zieleń i mosiądz (wybrana)', 'bottle green & brass (chosen)')}</button>
<a href="../system.html">{t('System projektowy', 'Design system')}</a>
<a href="../index.html">{t('Spis stron', 'All pages')}</a>
</div></div>
<header class="site-head"><div class="wrap">
<a class="brand" href="{U('home')}">Wojciech Brzeziński</a>
<nav class="nav" aria-label="{t('Główna nawigacja', 'Main navigation')}">
<div class="menu"><ul>{nav}</ul></div>
<span class="lang-switch">{lang_sw}</span>
<button class="menu-btn" type="button" aria-expanded="false">Menu</button>
</nav>
</div></header>
<main id="tresc">
{body}
</main>
<footer class="site-foot"><div class="wrap">
<div class="grid">
<div><p class="serif" style="margin:0">Wojciech Brzeziński</p>
<p class="muted" style="margin:10px 0 0">{t('Zajmuję się nauką, technologią i tym, jak zmieniają nasze społeczeństwo.', 'I explore science, technology, and how they shape our society.')}</p>
<p style="margin:16px 0 0"><a class="mail" href="mailto:{site['email']}">{site['email']}</a></p></div>
<div><h2>{t('Na skróty', 'Shortcuts')}</h2><ul>
<li><a href="{U('about', 'biogram')}">{t('Dla redakcji', 'For editors')}</a></li>
<li><a href="{U('speaking', 'dla-organizatorow')}">{t('Dla organizatorów', 'For event organisers')}</a></li>
<li><a href="{U('science', 'dydaktyka')}">{t('Dla studentów', 'For students')}</a></li>
<li><a href="{U('science', 'badania')}">{t('Dla partnerów badawczych', 'For research partners')}</a></li></ul></div>
<div><h2>{t('Strona', 'Site')}</h2><ul>{''.join(f'<li><a href="{U(k)}">{t(pl, en)}</a></li>' for k, pl, en in NAV[:4])}</ul></div>
<div><h2>{t('Gdzie indziej', 'Elsewhere')}</h2><ul>{foot_links}<li><a href="#">RSS</a></li></ul></div>
</div>
<p class="bottom">© 2026 Wojciech Brzeziński · {t('Prototyp — nie jest to wersja produkcyjna', 'Prototype — not the production site')}</p>
</div></footer>
<script src="../app.js" defer></script>
</body>
</html>
'''

def head(key, h1, lede='', crumbs=None, extra='', photo=None):
    c = ''
    if photo:
        return (f'<section class="page-head wrap with-photo"><div><h1>{h1}</h1>' + (f'<p class="lede">{lede}</p>' if lede else '') + extra +
                f'</div><figure style="margin:0"><img src="../assets/{photo[0]}" alt="Wojciech Brzeziński" style="aspect-ratio:4/5;object-fit:cover;object-position:{photo[1]};width:100%"></figure></section>')
    if crumbs:
        c = '<p class="crumbs">' + ' › '.join(f'<a href="{U(k)}">{lab}</a>' for k, lab in crumbs) + '</p>'
    return f'<section class="page-head wrap">{c}<h1>{h1}</h1>' + (f'<p class="lede">{lede}</p>' if lede else '') + extra + '</section>'

def section(id_, title, inner, right=''):
    return f'<section class="section wrap" id="{id_}"><div class="section-head"><h2>{title}</h2>{right}</div>{inner}</section>'

def entry(label, title, href='', meta='', sample=False, external=False):
    tt = f'<a href="{e(href)}">{title}</a>' if href else title
    cls = 't sample' if sample else 't'
    return f'<div class="entry"><p class="label">{label}</p><span class="{cls}">{tt}{SAMPLE() if sample else ""}</span>' + (f'<p class="meta">{meta}</p>' if meta else '') + '</div>'

KK = books[0]; COTO = books[1]; STREFY = books[2]
COVER = {KK['title']: '../assets/okladka-krzemowa-kompania.jpg', COTO['title']: '../assets/okladka-co-to-bedzie.jpg', STREFY['title']: '../assets/okladka-strefy-cyberwojny.jpg'}
def split_title(b):
    p = b['title'].split('. ', 1) if '. ' in b['title'] else b['title'].split('? ', 1)
    if b['title'].startswith('Co to będzie?'): return 'Co to będzie?', 'Krótki przewodnik po końcach świata'
    return (p[0], p[1]) if len(p) == 2 else (b['title'], '')
LIT = {'Krzemowa Kompania': 'The Silicon Company', 'Co to będzie?': 'What Will Happen?', 'Strefy cyberwojny': 'Zones of Cyberwar'}

AFFIL1 = ['„Tygodnik Powszechny”', 'Academia PAN', 'Zielona Interia']
AFFIL2 = [('Uniwersytet Civitas', 'Civitas University'), ('Uniwersytet Jagielloński', 'Jagiellonian University'), ('Knight Science Journalism Fellow, MIT 2022–23',) * 2, ('Grand Press 2023',) * 2]

# ---------- strony ----------
def p_home():
    kt, ks = split_title(KK)
    feat = f'''<section class="section wrap" aria-labelledby="feat"><div class="section-head"><p class="label" id="feat">{t('Na pierwszym planie', 'In focus')}</p></div>
<div class="feature"><a href="{U('book')}"><img class="cover" src="{COVER[KK['title']]}" alt="{t('Okładka książki', 'Book cover')}: {e(KK['title'])}" width="376" height="531"></a>
<div><p class="label">{t('Książka', 'Book')} · {KK['year']}</p><h2><a href="{U('book')}">{e(kt)}</a></h2><p class="sub">{e(ks)}</p>
<p class="desc">{e(tr(KK['desc']))}</p><p class="meta">{t('z Agatą Kaźmierską', 'with Agata Kaźmierska')} · {e(KK['publisher'])}{'' if LANG == 'pl' else ' · in Polish'}</p>
<p style="margin:16px 0 0"><a class="more" href="{U('book')}">{t('O książce', 'About the book')} →</a></p></div></div></section>'''
    latest = ''.join(entry((t('Podcast', 'Podcast') if a['kind'] == 'podcast' else t('Tekst', 'Article')) + ' · ' + e(a['outlet']), art_title(a), art_href(a),
                           (t('z Agatą Kaźmierską', 'with Agata Kaźmierska') if a['co'] else '')) for a in ARTS[:5])
    now = ''.join([
        entry(t('Dydaktyka · 2026/27', 'Teaching · 2026/27'), t('Media a nauka', 'Science and the Media'), U('course'), t('Uniwersytet Jagielloński · warsztat dla studentów dziennikarstwa', 'Jagiellonian University · workshop for journalism students')),
        entry(t('Dydaktyka · od 2023', 'Teaching · since 2023'), 'Digital Disinformation ' + t('i inne zajęcia', 'and other courses'), U('science', 'dydaktyka'), t('Uniwersytet Civitas, Szkoła Dziennikarstwa', 'Civitas University, School of Journalism')),
        entry(t('Wystąpienie · 3 grudnia 2026', 'Talk · 3 December 2026'), t('Sztuczna inteligencja a polityka', 'AI and politics'), U('speaking'), 'Forcepoint AI Security Forum, ' + t('Warszawa', 'Warsaw')),
        entry(t('Przekład · 2026', 'Translation · 2026'), t('KSJ Science Editing Handbook — polski przekład', 'KSJ Science Editing Handbook — Polish translation'), U('science', 'materialy')),
        entry(t('Wkrótce', 'Coming up'), t('Nadchodzące wystąpienie lub projekt', 'Upcoming talk or project'), '', t('data · miejsce', 'date · place'), sample=True),
    ])
    areas = [('writing', t('Teksty', 'Writing'), t('Analizy, reportaże i wywiady dla „Tygodnika Powszechnego” i innych redakcji.', 'Analysis, features and interviews for Tygodnik Powszechny and other outlets.')),
             ('books', t('Książki', 'Books'), t('Trzy książki napisane z Agatą Kaźmierską.', 'Three books co-written with Agata Kaźmierska.')),
             ('science', t('Nauka', 'Research & Teaching'), t('Dydaktyka, zainteresowania badawcze i materiały dla studentów.', 'Teaching, research interests and materials for students.')),
             ('speaking', t('Wystąpienia', 'Speaking'), t('Konferencje, debaty, wykłady i warsztaty.', 'Conferences, debates, lectures and workshops.')),
             ('av', t('Audio i wideo', 'Audio & Video'), t('Podcasty, telewizja i gościnne wystąpienia w mediach.', 'Podcasts, television and guest appearances.'))]
    areas_html = '<div class="areas">' + ''.join(f'<a href="{U(k)}"><h3>{n}</h3><p>{d}</p></a>' for k, n, d in areas) + '</div>'
    sc = [(U('about', 'biogram'), t('Dla redakcji', 'For editors'), t('biogram, zdjęcia, kontakt', 'bio, photos, contact')),
          (U('speaking', 'dla-organizatorow'), t('Dla organizatorów', 'For event organisers'), t('tematy, formaty, materiały', 'topics, formats, materials')),
          (U('science', 'dydaktyka'), t('Dla studentów', 'For students'), t('zajęcia, sylabusy, lektury', 'courses, syllabi, reading')),
          (U('science', 'badania'), t('Dla partnerów badawczych', 'For research partners'), t('zainteresowania, współpraca', 'interests, collaboration'))]
    sc_html = '<div class="shortcuts">' + ''.join(f'<a href="{h}"><span class="serif">{n}</span><span class="meta">{d}</span></a>' for h, n, d in sc) + '</div>'
    body = f'''<section class="hero wrap"><div>
<h1 class="name">Wojciech Brzeziński</h1>
<p class="lede">{t('Zajmuję się nauką, technologią i tym, jak zmieniają nasze społeczeństwo.', 'I explore science, technology, and how they shape our society.')}</p>
<p class="affil">{' '.join(f'<span class="nowrap">{a}</span>' for a in AFFIL1)}<br>{' '.join(f'<span class="nowrap">{t(*a)}</span>' for a in AFFIL2)}</p></div>
<figure><img src="../assets/portrait.jpg" alt="{t('Wojciech Brzeziński', 'Wojciech Brzeziński')}" width="720" height="900"></figure></section>
{feat}
<div class="wrap section"><div class="cols-2">
<section class="latest" aria-labelledby="h-latest"><div class="section-head"><h2 id="h-latest">{t('Najnowsze publikacje', 'Latest publications')}</h2><a class="more" href="{U('writing')}">{t('Wszystkie teksty', 'All writing')} →</a></div>{latest}</section>
<section aria-labelledby="h-now"><div class="section-head"><h2 id="h-now">{t('Teraz i wkrótce', 'Now and next')}</h2></div>{now}</section>
</div></div>
{section('obszary', t('Czym się zajmuję', 'What I do'), areas_html)}
{section('na-skroty', t('Szukasz czegoś konkretnego?', 'Looking for something specific?'), sc_html)}'''
    return page('home', t('Strona główna', 'Home'), body)

def p_about():
    bio = ''.join(f'<p>{e(p)}</p>' for p in tr(site['bio_long']).strip().split('\n\n'))
    exp = ''.join(f'<div class="dated"><span class="d">{e(str(x["period"]))}</span><div><span class="t">{e(x["org"])}</span><p class="meta">{e(tr(x["role"]))}</p>' +
                  (f'<p class="small" style="margin-top:6px">{e(tr(x["desc"]))}</p>' if x.get('desc') else '') + '</div><span></span></div>' for x in experience)
    aw = ''.join(f'<div class="dated"><span class="d">{e(str(x["year"]))}</span><div><span class="t">{e(tr(x["title"]))}</span>' +
                 (f'<p class="meta">{e(tr(x["note"]))}</p>' if x.get('note') else '') + '</div><span></span></div>' for x in awards)
    edu = ''.join(f'<div class="dated"><span class="d">{e(x["year"])}</span><div><span class="t">{e(tr(x["degree"]))}</span></div><span class="o">{e(tr(x["school"]))}</span></div>' for x in research['education'])
    short = e(tr(site['bio_short']))
    facts = [(t('W zawodzie', 'In journalism'), t('od 27 lat', '27 years')), ('„Tygodnik Powszechny”', t('od 2011 r., ponad 400 tekstów', 'since 2011, 400+ features')),
             ('Academia PAN', t('redaktor, od 2025 r.', 'editor, since 2025')), (t('Dydaktyka', 'Teaching'), t('Uniwersytet Civitas, Uniwersytet Jagielloński', 'Civitas University, Jagiellonian University')),
             ('MIT', 'Knight Science Journalism Fellow 2022–23'), (t('Języki', 'Languages'), t('polski, angielski (C2)', 'Polish, English (C2)'))]
    body = f'''<section class="page-head wrap with-photo"><div><h1>{t('O mnie', 'About')}</h1>
<p class="lede">{t('Zajmuję się nauką, technologią i tym, jak zmieniają nasze społeczeństwo.', 'I explore science, technology, and how they shape our society.')}</p>
<p class="on-page"><a href="#przebieg">{t('Przebieg pracy', 'Career')}</a><a href="#nagrody">{t('Nagrody', 'Awards')}</a><a href="#wyksztalcenie">{t('Wykształcenie', 'Education')}</a><a href="#biogram">{t('Biogram i zdjęcia', 'Bio and photos')}</a></p></div>
<figure style="margin:0"><img src="../assets/portret-postac.jpg" alt="Wojciech Brzeziński" width="1280" height="1920" style="aspect-ratio:4/5;object-fit:cover;object-position:50% 12%"><figcaption class="meta">{t('fot.', 'Photo:')} Rafał Meszka</figcaption></figure></section>
<div class="wrap section"><div class="side-layout"><div class="prose">{bio}</div>
<aside><p class="label">{t('W skrócie', 'At a glance')}</p><dl class="facts" style="grid-template-columns:minmax(0,1fr)">{''.join(f'<div class="rule-top" style="padding-bottom:10px"><dt class="small">{a}</dt><dd>{b}</dd></div>' for a, b in facts)}</dl></aside></div></div>
{section('przebieg', t('Przebieg pracy', 'Career'), exp)}
{section('nagrody', t('Nagrody i wyróżnienia', 'Awards and honours'), aw)}
{section('wyksztalcenie', t('Wykształcenie', 'Education'), edu + f'<p class="meta" style="margin-top:16px">{e(research["languages"][LANG])}</p>')}
{section('biogram', t('Biogram i zdjęcia prasowe', 'Bio and press photos'), f"""<div class="cols-2"><div class="copybox"><p class="label">{t('Biogram krótki', 'Short bio')}</p><p id="bio-short">{short}</p>
<button class="btn" type="button" data-copy="bio-short" data-done="{t('Skopiowano', 'Copied')}">{t('Kopiuj biogram', 'Copy bio')}</button></div>
<div class="press">{''.join(f'<figure><a href="../assets/{f}" download><img src="../assets/{f}" alt="{t("Zdjęcie prasowe", "Press photo")}: {a}" loading="lazy" style="object-position:{pos}"></a><figcaption class="meta">{a} · <a class="link" href="../assets/{f}" download>JPG</a><br>{cr}</figcaption></figure>'
    for f, a, pos, cr in [('portrait.jpg', t('przy biurku', 'at the desk'), '50% 25%', t('fot. Rafał Meszka', 'Photo: Rafał Meszka')),
                          ('portret-jasne-tlo.jpg', t('jasne tło', 'light background'), '50% 30%', '<span class="sample">' + t('autor zdjęcia do potwierdzenia', 'photo credit to confirm') + '</span>'),
                          ('portret-postac.jpg', t('postać', 'standing'), '50% 15%', t('fot. Rafał Meszka', 'Photo: Rafał Meszka')),
                          ('portret-ciemne-tlo.jpg', t('ciemne tło', 'dark background'), '50% 30%', '<span class="sample">' + t('autor zdjęcia do potwierdzenia', 'photo credit to confirm') + '</span>')])}</div></div>""")}'''
    return page('about', t('O mnie', 'About'), body)

def p_writing():
    years = sorted({a['date'][:4] for a in ARTS if a['date']}, reverse=True)
    outl = sorted({a['outlet'] for a in ARTS})
    topics_btn = f'<li><button type="button" data-topic="" aria-pressed="true">{t("Wszystkie tematy", "All topics")}</button></li>' + ''.join(
        f'<li><button type="button" data-topic="{k}" aria-pressed="false">{v[0] if LANG == "pl" else v[1]}</button></li>' for k, v in TOPICS.items())
    secondary = [o for o in outlets if o.get('listing') == 'secondary']
    body = head('writing', t('Teksty', 'Writing'), t('Analizy, reportaże i wywiady. Archiwum uzupełnia się automatycznie, kiedy w redakcji ukazuje się nowy tekst.',
                                                   'Analysis, features and interviews. Almost all are in Polish; selected pieces have an English title. The archive updates itself when a new piece is published.')) + f'''
<section class="wrap section" id="archive" data-lang="{LANG}" style="margin-top:40px">
<div class="filters">
<label class="field search">{t('Szukaj w tytułach', 'Search titles')}<input id="f-q" type="search" placeholder="{t('np. dezinformacja, Księżyc, wybory', 'e.g. disinformation, Moon, elections')}" autocomplete="off"></label>
<label class="field">{t('Rok', 'Year')}<select id="f-year"><option value="">{t('wszystkie', 'all')}</option>{''.join(f'<option>{y}</option>' for y in years)}</select></label>
<label class="field">{t('Redakcja', 'Outlet')}<select id="f-outlet"><option value="">{t('wszystkie', 'all')}</option>{''.join(f'<option>{e(o)}</option>' for o in outl)}</select></label>
<label class="field">{t('Rodzaj', 'Type')}<select id="f-kind"><option value="">{t('wszystkie', 'all')}</option><option value="article">{t('tekst', 'article')}</option><option value="podcast">podcast</option></select></label>
<label class="field">{t('Język', 'Language')}<select id="f-lang"><option value="">{t('wszystkie', 'all')}</option><option value="en">{t('z angielskim tytułem', 'with English title')}</option></select></label>
</div>
<ul class="topics" aria-label="{t('Tematy', 'Topics')}">{topics_btn}</ul>
<div class="result-bar"><label class="check"><input id="f-co" type="checkbox"> {t('z Agatą Kaźmierską', 'with Agata Kaźmierska')}</label><span class="count" role="status" style="align-self:center"></span></div>
<div class="results"></div>
<p style="margin:32px 0 0"><button class="btn load-more" type="button">{t('Pokaż starsze', 'Show older')}</button></p>
<p class="meta" style="margin-top:32px">{t('Krótsze formy', 'Shorter pieces')}: {', '.join(f'<a class="link" href="{e(o["url"])}">{e(o["name"])}</a>' for o in secondary)} — {t('na stronach autora w tych redakcjach', 'on my author pages at those outlets')}.</p>
</section>
<script>window.TOPICS={json.dumps({k: (v[0] if LANG == 'pl' else v[1]) for k, v in TOPICS.items()}, ensure_ascii=False)};window.MONTHS={json.dumps(MONTHS[LANG], ensure_ascii=False)};</script>
<script src="../teksty.js"></script>'''
    return page('writing', t('Teksty', 'Writing'), body)

def p_piece():
    a = next(x for x in ARTS if x['piece'])
    cycle = [x for x in ARTS if x['title'].startswith('Algorytmy demokracji') and not x['piece']]
    related = [x for x in ARTS if 'disinfo' in x['topics'] and not x['piece'] and x not in cycle][:3]
    rel = lambda xs: ''.join(entry(e(x['outlet']) + (' · ' + fdate(x['date']) if x['date'] else ''), art_title(x), art_href(x)) for x in xs)
    title = e(a['title_en']) if LANG == 'en' else e(a['title'])
    body = f'''<article class="wrap page-head"><p class="crumbs"><a href="{U('writing')}">{t('Teksty', 'Writing')}</a> › {t('Cykl „WybierAI: algorytmy demokracji”', 'Series “WybierAI: algorytmy demokracji”')}</p>
<p class="label special">{t('Cykl „WybierAI: algorytmy demokracji” · Grand Press 2023', 'Series “WybierAI: algorytmy demokracji” · Grand Press 2023')}</p>
<h1 style="max-width:18em;margin-top:12px">{title}</h1>
{'' if LANG == 'pl' else f'<p class="meta" lang="pl">{e(a["title"])} <span class="lang">PL only</span></p>'}
<p class="meta" style="margin-top:16px">{e(a['outlet'])} · {fdate(a['date'])} · {t('Tematy', 'Topics')}: {', '.join(TOPICS[k][0 if LANG == 'pl' else 1] for k in a['topics'])}</p>
<div class="side-layout" style="margin-top:40px"><div class="prose">
<p class="lede sample" style="margin:0">{t('[Lead tekstu — pobierany automatycznie z artykułu]', '[Standfirst — fetched automatically from the article]')}{SAMPLE()}</p>
<p style="margin-top:24px">{t('Pełny tekst ukazał się w „Tygodniku Powszechnym”. Strona pokazuje opis i kontekst, a do samego tekstu prowadzi odsyłacz — bez przedrukowywania.', 'The full piece was published in Tygodnik Powszechny. This page gives the summary and context and links to the original rather than republishing it.')}</p>
<p><a class="btn solid" href="{e(a['url'])}">{t('Czytaj w „Tygodniku Powszechnym”', 'Read in Tygodnik Powszechny')} →</a></p></div>
<aside><p class="label">{t('O cyklu', 'About the series')}</p><p class="small" style="margin:8px 0 0">{e(tr(awards[0]['note']))}. {t('Nagroda Grand Press 2023 w kategorii Digital i Technologia.', 'Grand Press 2023 award, Digital & Technology.')}</p>
<p class="label" style="margin-top:24px">{t('Udostępnij', 'Share')}</p><p class="small" style="margin:8px 0 0"><a class="link" href="#">LinkedIn</a> · <a class="link" href="#">{t('kopiuj odnośnik', 'copy link')}</a></p></aside></div></article>
{section('cykl', t('W tym cyklu', 'In this series'), rel(cycle))}
{section('podobne', t('Na podobny temat', 'Related'), rel(related))}'''
    return page('piece', t('Tekst', 'Article'), body)

def p_books():
    rows = ''
    for b, key in [(KK, 'book'), (COTO, ''), (STREFY, '')]:
        tt, sub = split_title(b)
        link = U('book') if key else (b.get('url') or '#')
        note = f'<p style="margin:12px 0 0"><span class="label special">{e(tr(b["note"]))}</span></p>' if b.get('note') else ''
        lit = f'<p class="meta">{t("", "Literal translation")}: <i>{LIT[tt]}</i> · in Polish</p>' if LANG == 'en' else ''
        rows += f'''<article class="book"><a href="{e(link)}"><img class="cover" src="{COVER[b['title']]}" alt="{t('Okładka', 'Cover')}: {e(b['title'])}" width="376" height="531"></a><div>
<p class="label">{e(b['publisher'])} · {b['year']}</p><h2><a href="{e(link)}">{e(tt)}</a></h2>{f'<p class="sub">{e(sub)}</p>' if sub else ''}{lit}
<p style="margin:16px 0 0;max-width:40em">{e(tr(b['desc']))}</p><p class="meta">{t('z Agatą Kaźmierską', 'with Agata Kaźmierska')}</p>{note}
<p style="margin:16px 0 0"><a class="more" href="{e(link)}">{t('O książce', 'About the book') if key else t('U wydawcy', 'Publisher')} →</a></p></div></article>'''
    body = head('books', t('Książki', 'Books'), t('Trzy książki napisane z Agatą Kaźmierską — o manipulacji w sieci, o końcach świata i o władzy Big Techu.', 'Three books co-written with Agata Kaźmierska — on online manipulation, the ends of the world and the power of Big Tech. All are in Polish.')) + \
        f'<section class="wrap section" style="margin-top:40px">{rows}</section>' + \
        section('przeklad', t('Przekład', 'Translation'), f'<div class="dated"><span class="d">2026</span><div><span class="t">{t("KSJ Science Editing Handbook — polski przekład", "KSJ Science Editing Handbook — Polish translation")}</span><p class="meta">{e(tr(projects[3]["desc"]))}</p></div><span></span></div>')
    return page('books', t('Książki', 'Books'), body)

def p_book():
    tt, sub = split_title(KK)
    related = [x for x in ARTS if 'bigtech' in x['topics']][:4]
    body = f'''<section class="wrap page-head"><p class="crumbs"><a href="{U('books')}">{t('Książki', 'Books')}</a> › {e(tt)}</p>
<div class="book" style="border:0;padding-top:8px"><img class="cover" src="{COVER[KK['title']]}" alt="{t('Okładka', 'Cover')}: {e(KK['title'])}" width="376" height="531" style="width:100%">
<div><p class="label">{t('Książka', 'Book')} · {KK['year']}</p><h1 style="margin-top:8px">{e(tt)}</h1><p class="sub" style="font:italic 400 clamp(21px,2.2vw,28px)/1.3 var(--serif);margin:6px 0 0">{e(sub)}</p>
{'' if LANG == 'pl' else f'<p class="meta">Literal translation: <i>{LIT[tt]}. How Big Tech Colonises Us</i> · published in Polish</p>'}
<p style="margin:20px 0 0;max-width:40em;font-size:18px">{e(tr(KK['desc']))}</p>
<dl class="facts"><dt>{t('Autorzy', 'Authors')}</dt><dd>Agata Kaźmierska, Wojciech Brzeziński</dd><dt>{t('Wydawca', 'Publisher')}</dt><dd>{e(KK['publisher'])}</dd><dt>{t('Rok', 'Year')}</dt><dd>{KK['year']}</dd>
<dt>{t('Język', 'Language')}</dt><dd>{t('polski', 'Polish')}</dd><dt>ISBN</dt><dd>{KK['isbn']}</dd></dl>
<p style="margin:24px 0 0;display:flex;gap:12px;flex-wrap:wrap"><a class="btn solid" href="{KK['url']}">{t('U wydawcy', 'Publisher’s page')}</a><a class="btn" href="#fragment">{t('Przeczytaj fragment', 'Read an excerpt')}</a></p></div></div></section>
{section('o-ksiazce', t('O książce', 'About the book'), f'<div class="prose"><p class="sample">{t("Dłuższy opis książki — 2–3 akapity od autorów lub wydawcy.", "Longer description — two or three paragraphs from the authors or publisher.")}{SAMPLE()}</p></div>')}
{section('fragment', t('Fragment', 'Excerpt'), f'<div class="panel prose"><p class="serif sample" style="font-size:22px;line-height:1.45;margin:0">{t("Fragment udostępniony przez wydawcę.", "Excerpt provided by the publisher.")}{SAMPLE()}</p></div>')}
{section('omowienia', t('Omówienia i rozmowy', 'Reviews and interviews'), entry(t('Recenzja · tytuł mediów', 'Review · outlet'), t('Tytuł recenzji lub rozmowy o książce', 'Title of a review or interview'), '', t('data', 'date'), sample=True))}
{section('powiazane', t('Teksty na podobny temat', 'Related writing'), ''.join(entry(e(x['outlet']), art_title(x), art_href(x), t('z Agatą Kaźmierską', 'with Agata Kaźmierska') if x['co'] else '') for x in related))}'''
    return page('book', tt, body)

def p_science():
    t0 = teaching[0]; t1 = teaching[1]
    courses = f'''<div class="dated"><span class="d">2026/27</span><div><a class="t" href="{U('course')}">{e(tr(t1['course']))}</a><p class="meta">{e(tr(t1['level']))}</p><p class="small" style="margin-top:6px">{e(tr(t1['desc']))}</p></div><span class="o">{e(tr(t1['institution']))}<br><a class="more" href="{U('course')}">{t('Strona kursu', 'Course page')} →</a></span></div>
<div class="dated"><span class="d">{t('od 2023', 'since 2023')}</span><div><span class="t">{e(tr(t0['level']))}</span><p class="meta">{e(tr(t0['course']))}</p></div><span class="o">{e(tr(t0['institution']))}</span></div>'''
    other = ''.join(f'<div class="dated"><span class="d">{e(x["period"])}</span><div><span class="t">{e(tr(x["institution"]))} — {e(tr(x["course"]))}</span><p class="meta">{e(tr(x["level"]))}</p></div><span></span></div>' for x in teaching[2:])
    interests = ''.join(f'<li class="rule-top" style="padding-bottom:12px"><span class="serif" style="font-size:22px">{e(tr(i))}</span></li>' for i in research['interests'])
    body = head('science', t('Nauka', 'Research & Teaching'), t('Dydaktyka i badania: uczę dziennikarstwa naukowego i rozpoznawania manipulacji w sieci; zajmuję się tym, jak generatywna AI zmienia obieg informacji.',
                                                            'Teaching and research: I teach science journalism and how to recognise online manipulation, and I study how generative AI is changing the flow of information.'),
                extra=f'<p class="on-page"><a href="#dydaktyka">{t("Dydaktyka", "Teaching")}</a><a href="#materialy">{t("Materiały dla studentów", "For students")}</a><a href="#badania">{t("Zainteresowania badawcze", "Research interests")}</a><a href="#wspolpraca">{t("Współpraca naukowa", "Research collaboration")}</a></p>') + \
        section('dydaktyka', t('Dydaktyka', 'Teaching'), courses) + \
        section('szkolenia', t('Szkolenia, rady i jury', 'Training, boards and juries'), other) + \
        section('materialy', t('Materiały dla studentów', 'For students'), f'''<div class="panel"><div class="cols-2" style="gap:24px 48px">
<div><p class="label">{t('Do pobrania', 'Downloads')}</p><ul class="link-list" style="list-style:none;padding:0;margin:8px 0 0;line-height:2">
<li><a href="#">{t('KSJ Science Editing Handbook — polski przekład', 'KSJ Science Editing Handbook — Polish translation')}</a> <span class="meta">PDF</span></li>
<li class="sample">{t('Sylabus „Media a nauka”', 'Syllabus: Science and the Media')}{SAMPLE()}</li><li class="sample">{t('Lista lektur', 'Reading list')}{SAMPLE()}</li></ul></div>
<div><p class="label">{t('Sprawy dotyczące zajęć', 'Course questions')}</p><p style="margin:8px 0 0">{t('Najlepiej mailem', 'Best by email')}: <a class="link" href="mailto:{site['email']}">{site['email']}</a></p><p class="meta sample">{t('Godziny konsultacji', 'Office hours')}{SAMPLE()}</p></div></div></div>''') + \
        section('badania', t('Zainteresowania badawcze', 'Research interests'), f'''<div class="side-layout"><ul style="list-style:none;padding:0;margin:0">{interests}</ul>
<aside><p class="label">ORCID</p><p style="margin:8px 0 0"><a class="link" href="https://orcid.org/0009-0007-5343-5955">0009-0007-5343-5955</a></p><p class="meta">{t('Publikacje naukowe pojawią się tu automatycznie z ORCID.', 'Academic publications will appear here automatically from ORCID.')}</p></aside></div>
<div style="margin-top:32px">{entry(t('Projekt badawczy', 'Research project'), t('Tytuł projektu, instytucja, lata', 'Project title, institution, years'), '', t('rola w zespole · finansowanie', 'role · funding'), sample=True)}</div>''') + \
        section('wspolpraca', t('Współpraca naukowa', 'Research collaboration'), f'<div class="prose"><p>{t("Interesują mnie projekty łączące badania nad dezinformacją, regulacją AI i komunikacją naukową z praktyką dziennikarską — także upowszechnianie wyników badań.", "I am interested in projects that connect research on disinformation, AI regulation and science communication with journalistic practice — including communicating research results.")}</p><p><a class="more" href="{U("contact")}">{t("Napisz w sprawie współpracy", "Get in touch about collaboration")} →</a></p></div>')
    return page('science', t('Nauka', 'Research & Teaching'), body)

def p_course():
    c = teaching[1]
    body = f'''<section class="wrap page-head"><p class="crumbs"><a href="{U('science')}">{t('Nauka', 'Research & Teaching')}</a> › <a href="{U('science', 'dydaktyka')}">{t('Dydaktyka', 'Teaching')}</a></p>
<p class="label">{e(tr(c['institution']))} · {c['period']}</p><h1 style="margin-top:10px">{e(tr(c['course']))}</h1><p class="lede">{e(tr(c['desc']))}</p>
<dl class="facts"><dt>{t('Poziom', 'Level')}</dt><dd>{e(tr(c['level']))}</dd><dt>{t('Rok akademicki', 'Academic year')}</dt><dd>{c['period']}</dd><dt>{t('Prowadzący', 'Instructor')}</dt><dd>Wojciech Brzeziński</dd>
<dt>{t('Termin i sala', 'Time and room')}</dt><dd class="sample">{t('do uzupełnienia', 'to be added')}{SAMPLE()}</dd><dt>{t('Język', 'Language')}</dt><dd>{t('polski', 'Polish')}</dd></dl></section>
<div class="wrap section"><div class="side-layout"><div>
<section id="plan"><div class="section-head"><h2>{t('Plan zajęć', 'Schedule')}</h2></div>
{''.join(f'<div class="dated"><span class="d sample">{t("Zajęcia", "Session")} {i}</span><div><span class="t sample">{t("Temat zajęć", "Session topic")}{SAMPLE()}</span><p class="meta sample">{t("gość, lektura", "guest, reading")}</p></div><span></span></div>' for i in (1, 2, 3))}</section>
<section id="lektury" class="section"><div class="section-head"><h2>{t('Lektury', 'Reading')}</h2></div>
<div class="entry"><p class="label">{t('Podręcznik', 'Handbook')}</p><span class="t">KSJ Science Editing Handbook{t(' — polski przekład', ' — Polish translation')}</span><p class="meta">Knight Science Journalism Program, MIT</p></div>
{entry(t('Lektura', 'Reading'), t('Autor, tytuł, wydawnictwo', 'Author, title, publisher'), '', '', sample=True)}</section></div>
<aside class="panel"><p class="label">{t('Materiały', 'Materials')}</p><ul class="link-list" style="list-style:none;padding:0;margin:8px 0 0;line-height:2.1">
<li class="sample">{t('Sylabus', 'Syllabus')} (PDF){SAMPLE()}</li><li class="sample">{t('Zadania i terminy', 'Assignments and deadlines')}{SAMPLE()}</li><li><a href="#">KSJ Handbook (PDF)</a></li></ul>
<p class="label" style="margin-top:24px">{t('Kontakt', 'Contact')}</p><p class="small" style="margin:8px 0 0"><a class="link" href="mailto:{site['email']}">{site['email']}</a></p>
<p class="meta">{t('Materiały dostępne bez logowania.', 'No login required.')}</p></aside></div></div>'''
    return page('course', tr(c['course']), body)

def p_speaking():
    past = ''
    for x in talks:
        d = fdate(x['date']) if isinstance(x['date'], str) or not isinstance(x['date'], int) else str(x['date'])
        if hasattr(x['date'], 'year'): d = f"{x['date'].day} {MONTHS[LANG][x['date'].month-1]} {x['date'].year}"
        past += f'<div class="dated"><span class="d">{d}</span><div><span class="t">{e(tr(x["title"]))}</span><p class="meta">{e(tr(x["event"]))} · {e(tr(x["place"]))}</p></div><span class="o">' + \
                (f'<a class="more" href="{e(x["url"])}">{t("Nagranie", "Recording")} →</a>' if x.get('url') else '') + '</span></div>'
    topics = ''.join(f'<li class="rule-top" style="padding-bottom:12px"><span class="serif" style="font-size:22px">{e(tr(x))}</span></li>' for x in site['speaker_topics'])
    sejm = next(x for x in talks if x.get('video'))
    body = head('speaking', t('Wystąpienia', 'Speaking'), photo=('portret-ciemne-tlo.jpg', '58% 30%'), lede= t('Konferencje, debaty, wykłady publiczne i warsztaty — o AI, Big Techu, dezinformacji i dziennikarstwie naukowym. Po polsku lub po angielsku.',
                                                        'Conferences, debates, public lectures and workshops on AI, Big Tech, disinformation and science journalism — in Polish or English.'),
                extra=f'<p class="on-page"><a href="#kalendarz">{t("Kalendarz", "Calendar")}</a><a href="#tematy">{t("Tematy", "Topics")}</a><a href="#nagrania">{t("Nagrania", "Recordings")}</a><a href="#dla-organizatorow">{t("Dla organizatorów", "For organisers")}</a></p>') + \
        section('kalendarz', t('Kalendarz', 'Calendar'), f'<p class="label" style="margin:16px 0 8px">{t("Najbliższe", "Upcoming")}</p>' +
                f'<div class="dated"><span class="d sample">{t("data", "date")}</span><div><span class="t sample">{t("Tytuł zapowiadanego wystąpienia", "Title of an upcoming talk")}{SAMPLE()}</span><p class="meta sample">{t("wydarzenie · miasto · język", "event · city · language")}</p></div><span></span></div>' +
                f'<p class="meta">{t("Gdy nic nie jest zaplanowane, ten blok znika.", "When nothing is scheduled, this block disappears.")}</p><p class="label" style="margin:32px 0 8px">{t("Wcześniejsze", "Past")}</p>' + past) + \
        section('tematy', t('Tematy wystąpień', 'Talk topics'), f'<ul style="list-style:none;padding:0;margin:0" class="cols-2">{topics}</ul>') + \
        section('nagrania', t('Nagrania', 'Recordings'), f'''<div class="cols-2"><a class="video" href="{e(sejm['url'])}"><span class="play" aria-hidden="true"></span><span class="cap">YouTube · {t('miniatura pobierana z serwisu', 'thumbnail loads from YouTube')}</span></a>
<div><p class="label">{t('Debata', 'Debate')} · 2026</p><h3 style="margin-top:6px">{e(tr(sejm['title']))}</h3><p class="meta">{e(tr(sejm['event']))}{'' if LANG == 'pl' else ' · in Polish'}</p><p><a class="more" href="{e(sejm['url'])}">{t('Obejrzyj w YouTube', 'Watch on YouTube')} →</a></p></div></div>''') + \
        section('dla-organizatorow', t('Dla organizatorów', 'For organisers'), f'''<div class="cols-3">
<div class="rule-top"><h3>{t('Formaty', 'Formats')}</h3><p class="small">{t('Wystąpienie otwierające, wykład, panel, moderacja, warsztat dla dziennikarzy, naukowców lub studentów.', 'Keynote or opening talk, lecture, panel, moderation, workshops for journalists, scientists or students.')}</p></div>
<div class="rule-top"><h3>{t('Materiały', 'Materials')}</h3><p class="small"><a class="link" href="{U('about', 'biogram')}">{t('Biogram krótki i długi', 'Short and long bio')}</a> · <a class="link" href="../assets/portrait.jpg" download>{t('zdjęcia prasowe', 'press photos')}</a> · <span class="sample">{t('lista wystąpień (PDF)', 'list of talks (PDF)')}</span>{SAMPLE()}</p></div>
<div class="rule-top"><h3>{t('Zaproszenia', 'Invitations')}</h3><p class="small">{t('Najlepiej z datą, publicznością i formatem. Rozmowy przez Zoom.', 'Please include the date, audience and format. Calls on Zoom.')}</p><p><a class="more" href="{U('contact')}">{t('Napisz', 'Get in touch')} →</a></p></div></div>''')
    return page('speaking', t('Wystąpienia', 'Speaking'), body)

def p_av():
    pod = projects[1]; hz = projects[2]
    eps = [x for x in ARTS if x['kind'] == 'podcast']
    body = head('av', t('Audio i wideo', 'Audio & Video'), t('Autorskie podcasty i programy telewizyjne, archiwum pracy w telewizji oraz gościnne występy w mediach.', 'My own podcasts and TV programmes, my television archive, and guest appearances in other media.'),
                extra=f'<p class="on-page"><a href="#cykle">{t("Cykle autorskie", "My series")}</a><a href="#odcinki">{t("Ostatnie odcinki", "Recent episodes")}</a><a href="#goscinnie">{t("Gościnnie", "Guest appearances")}</a><a href="#archiwum">{t("Archiwum telewizyjne", "TV archive")}</a></p>') + \
        section('cykle', t('Cykle autorskie', 'My series'), f'''<div class="cols-2">
<article class="rule-top"><p class="label">{t('Podcast · „Tygodnik Powszechny” · do 2025', 'Podcast · Tygodnik Powszechny · until 2025')}</p><h3 style="font-size:32px;margin-top:6px"><a href="{U('podcast')}">Miłego antropocenu!</a></h3>
<p class="small">{e(tr(pod['desc']))}</p><p class="meta">{e(tr(pod['role']))}</p><p><a class="more" href="{U('podcast')}">{t('Strona cyklu', 'Series page')} →</a></p></article>
<article class="rule-top"><p class="label">{t('Telewizja · Polsat News · 2008–2021', 'Television · Polsat News · 2008–2021')}</p><h3 style="font-size:32px;margin-top:6px">Horyzont zdarzeń</h3>
<p class="small">{e(tr(hz['desc']))}</p><p class="meta">{e(tr(hz['role']))}</p><p><a class="more" href="https://polsatboxgo.pl/wideo/horyzont-zdarzen/5028843">{t('Odcinki w Polsat Box Go', 'Episodes on Polsat Box Go')} →</a></p><p class="meta">{t('dostęp płatny (subskrypcja Polsat Box Go)', 'paid access (Polsat Box Go subscription)')}</p></article></div>''') + \
        section('odcinki', t('Ostatnie odcinki', 'Recent episodes'), ''.join(entry('Miłego antropocenu! · ' + re.search(r'#\d+', x['title']).group(0) + (' · ' + fdate(x['date']) if x['date'] else ''), (f'<span lang="pl">{e(re.sub(r"\s*\[Miłego antropocenu! #\d+\]", "", x["title"]))}</span>' + ('<span class="lang">PL only</span>' if LANG == 'en' else '')), x['url']) for x in eps)) + \
        section('goscinnie', t('Gościnnie w mediach', 'Guest appearances'), entry(t('Radio · nazwa audycji', 'Radio · programme'), t('Rozmowa lub komentarz ekspercki', 'Interview or expert comment'), '', t('data · stacja', 'date · station'), sample=True) +
                entry(t('Telewizja · program', 'Television · programme'), t('Wywiad lub komentarz', 'Interview or comment'), '', t('data · stacja', 'date · channel'), sample=True)) + \
        section('archiwum', t('Archiwum telewizyjne', 'Television archive'), ''.join(f'<div class="dated"><span class="d">{x["period"]}</span><div><span class="t">{e(x["org"])}</span><p class="meta">{e(tr(x["role"]))}</p></div><span></span></div>'
                                                                               for x in experience if x['org'] in ('Polsat News', 'TVP1', 'TVP Kraków', 'TVN')))
    return page('av', t('Audio i wideo', 'Audio & Video'), body)

def p_podcast():
    pod = projects[1]
    eps = [x for x in ARTS if x['kind'] == 'podcast']
    def ep(x):
        m = re.search(r'#(\d+)', x['title']); n = m.group(1) if m else ''
        title = re.sub(r'\s*\[Miłego antropocenu! #\d+\]', '', x['title'])
        guest = x.get('people_all', '')
        return f'<div class="dated"><span class="d">#{n}</span><div><a class="t" href="{e(x["url"])}" lang="pl">{e(title)}</a>' + \
               (f'<p class="meta">{fdate(x["date"])}</p>' if x['date'] else '') + '</div><span class="o"><a class="more" href="' + e(x['url']) + f'">{t("Słuchaj", "Listen")} →</a></span></div>'
    body = f'''<section class="wrap page-head"><p class="crumbs"><a href="{U('av')}">{t('Audio i wideo', 'Audio & Video')}</a> › Podcast</p>
<div class="side-layout"><div><p class="label">{t('Podcast „Tygodnika Powszechnego”', 'Tygodnik Powszechny podcast')}{'' if LANG == 'pl' else ' · in Polish'}</p><h1 style="margin-top:10px">Miłego antropocenu!</h1>
<p class="lede">{e(tr(pod['desc']))}</p><dl class="facts"><dt>{t('Rola', 'Role')}</dt><dd>{e(tr(pod['role']))}</dd><dt>{t('Wydawca', 'Publisher')}</dt><dd>„Tygodnik Powszechny”</dd>
<dt>{t('Gdzie słuchać', 'Listen on')}</dt><dd><a class="link" href="{e(pod['url'])}">tygodnikpowszechny.pl</a> · <span class="sample">Spotify, Apple Podcasts</span>{SAMPLE()}</dd></dl></div>
<div class="panel dark" style="aspect-ratio:1;display:flex;flex-direction:column;justify-content:space-between"><p class="label">Podcast</p><p class="serif" style="font-size:clamp(32px,4vw,44px);line-height:1;margin:0">Miłego<br>antropocenu!</p><p class="meta" style="margin:0">{t('Okładka cyklu — miejsce na grafikę podcastu', 'Series artwork placeholder')}{SAMPLE()}</p></div></div></section>
{section('odcinki', t('Odcinki', 'Episodes'), ''.join(ep(x) for x in eps) + f'<p class="meta" style="margin-top:16px">{t("Wcześniejsze odcinki — w archiwum „Tygodnika Powszechnego”. Lista uzupełni się przy imporcie.", "Earlier episodes are in the Tygodnik Powszechny archive; the list fills in on import.")}</p>')}'''
    return page('podcast', 'Miłego antropocenu!', body)

def p_contact():
    opts = [t('Redakcja — tekst, komentarz, wywiad', 'Newsroom — article, comment, interview'), t('Wydarzenie — wystąpienie, panel, warsztat', 'Event — talk, panel, workshop'),
            t('Studia — sprawy dotyczące zajęć', 'Studies — course questions'), t('Współpraca badawcza', 'Research collaboration'), t('Inna sprawa', 'Something else')]
    body = head('contact', t('Kontakt', 'Contact'), t('Najlepiej mailem. Rozmowy — przez Zoom.', 'Email is best. Calls on Zoom.')) + f'''
<div class="wrap section" style="margin-top:40px"><div class="side-layout"><div>
<p class="serif" style="font-size:clamp(26px,3vw,36px);margin:0"><a href="mailto:{site['email']}" style="text-decoration:underline;text-underline-offset:6px;text-decoration-thickness:1px">{site['email']}</a></p>
<p class="meta" style="margin-top:20px;max-width:36em">{t('Przy zaproszeniach przydadzą się data, miejsce, publiczność i format. Redakcjom chętnie podeślę biogram i zdjęcia.', 'For invitations, please include the date, place, audience and format. Editors can find my bio and photos below.')}</p>
<div class="cols-2" style="margin-top:48px;gap:24px 48px">
<div class="rule-top"><p class="label">{t('Redakcje', 'Editors')}</p><p class="small" style="margin:6px 0 0">{t('Teksty, komentarze, wywiady.', 'Articles, comments, interviews.')} <a class="link" href="{U('about', 'biogram')}">{t('Biogram i zdjęcia', 'Bio and photos')}</a></p></div>
<div class="rule-top"><p class="label">{t('Organizatorzy', 'Event organisers')}</p><p class="small" style="margin:6px 0 0">{t('Wystąpienia, panele, warsztaty.', 'Talks, panels, workshops.')} <a class="link" href="{U('speaking', 'dla-organizatorow')}">{t('Tematy i formaty', 'Topics and formats')}</a></p></div>
<div class="rule-top"><p class="label">{t('Studenci', 'Students')}</p><p class="small" style="margin:6px 0 0"><a class="link" href="{U('science', 'materialy')}">{t('Zajęcia i materiały', 'Courses and materials')}</a></p></div>
<div class="rule-top"><p class="label">{t('Partnerzy badawczy', 'Research partners')}</p><p class="small" style="margin:6px 0 0"><a class="link" href="{U('science', 'wspolpraca')}">{t('Współpraca naukowa', 'Research collaboration')}</a></p></div>
</div></div>
<aside><p class="label">{t('Gdzie indziej', 'Elsewhere')}</p><ul class="link-list" style="list-style:none;padding:0;margin:8px 0 0;line-height:2.1">{''.join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site['links'])}</ul>
<p class="label" style="margin-top:28px">{t('Dla redakcji', 'For editors')}</p><p class="small" style="margin:8px 0 0"><a class="link" href="{U('about', 'biogram')}">{t('Biogram i zdjęcia prasowe', 'Bio and press photos')}</a></p></aside></div></div>'''
    return page('contact', t('Kontakt', 'Contact'), body)

BUILDERS = {'home': p_home, 'about': p_about, 'writing': p_writing, 'piece': p_piece, 'books': p_books, 'book': p_book, 'science': p_science,
            'course': p_course, 'speaking': p_speaking, 'av': p_av, 'podcast': p_podcast, 'contact': p_contact}

if __name__ == '__main__':
    for L in ('pl', 'en'):
        LANG = L
        os.makedirs(os.path.join(OUT, L), exist_ok=True)
        for k, f in BUILDERS.items():
            open(os.path.join(OUT, L, PAGES[k][0 if L == 'pl' else 1]), 'w', encoding='utf-8').write(f())
    js = [dict(url=a['url'], title=a['title'], title_en=a['title_en'], outlet=a['outlet'], date=a['date'], kind=a['kind'], topics=a['topics'], co=a['co']) for a in ARTS]
    for a, src in zip(js, ARTS):
        if src['piece']: a['page_pl'] = PAGES['piece'][0]; a['page_en'] = PAGES['piece'][1]
    open(os.path.join(OUT, 'teksty.js'), 'w', encoding='utf-8').write(
        '/* Dane z data/articles.json (bez materiałów sponsorowanych i ukrytych) */\nwindow.ARTICLES=' + json.dumps(js, ensure_ascii=False) +
        ';(function(){var l=document.documentElement.lang;window.ARTICLES.forEach(function(a){if(a.page_pl)a.page=l==="en"?a.page_en:a.page_pl;});})();')
    print('ok', len(ARTS))
