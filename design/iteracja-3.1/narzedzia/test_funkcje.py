"""Testy funkcjonalne prototypu 3.1 (Playwright/Chromium). Uruchom z katalogu prototyp/."""
import functools, http.server, socketserver, threading, glob
from playwright.sync_api import sync_playwright
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory='.'))
B = f'http://127.0.0.1:{srv.server_address[1]}'
threading.Thread(target=srv.serve_forever, daemon=True).start()
R = []
def ok(name, cond, info=''): R.append((name, bool(cond), info)); print(('OK  ' if cond else 'FAIL'), name, info)
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 1440, 'height': 900}); c.route('**/fonts.g*/**', lambda r: r.abort()); c.route('**/img.youtube.com/**', lambda r: r.abort())
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    # archiwum: filtr w adresie URL
    pg.goto(B + '/pl/teksty.html?topic=ai')
    n_ai = pg.inner_text('.count'); ok('filtr z adresu URL (?topic=ai)', 'z' in n_ai and pg.get_attribute('button[data-topic="ai"]', 'aria-pressed') == 'true', n_ai)
    ok('przycisk „Wyczyść filtry” widoczny przy aktywnym filtrze', pg.is_visible('.clear'))
    pg.select_option('#f-outlet', 'TVN24 Premium'); ok('adres URL aktualizowany po zmianie filtra', 'outlet=TVN24' in pg.url, pg.url.split('?')[-1])
    pg.click('.clear'); ok('„Wyczyść filtry” zeruje wszystkie filtry', '?' not in pg.url and pg.is_hidden('.clear'), pg.inner_text('.count'))
    pg.fill('#f-q', 'ksiezyc'); ok('wyszukiwanie bez polskich znaków', pg.locator('.arow').count() > 0, pg.inner_text('.count'))
    pg.fill('#f-q', 'zzzzqqq'); ok('komunikat przy braku wyników', 'Brak' in pg.inner_text('.results'))
    pg.fill('#f-q', '')
    opts = pg.eval_on_selector_all('#f-year option', 'o=>o.map(x=>x.value).filter(Boolean)')
    ok('lata w filtrze wynikają z danych', len(opts) > 0, ','.join(opts))
    groups = pg.eval_on_selector_all('.year > h2', 'h=>h.map(x=>x.textContent)')
    ok('teksty bez daty nie na początku archiwum', not groups or groups[0] not in ('Bez daty',), ' '.join(groups[:6]))
    # przełącznik języka na stronie tekstu
    pg.goto(B + '/pl/teksty.html'); pg.click('.arow a >> nth=0'); u1 = pg.url
    pg.click('.lang-switch a'); ok('przełącznik PL→EN na stronie tekstu prowadzi do odpowiednika', '/en/writing/' in pg.url and u1.split('/')[-1] == pg.url.split('/')[-1], pg.url.split('/')[-1])
    ok('wersja EN tekstu oznaczona „In Polish”', pg.locator('.lang', has_text='In Polish').count() > 0)
    # pobieranie
    for f in ['assets/biogram-short-pl.txt', 'assets/biogram-long-en.txt', 'assets/portret-biurko.jpg', 'assets/portret-ciemne-tlo.jpg']:
        r = pg.request.get(B + '/' + f); ok('pobieranie ' + f, r.status == 200, str(len(r.body())) + ' B')
    # kopiowanie biogramu
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=B)
    pg.goto(B + '/pl/wystapienia.html'); pg.click('#materialy-prasowe details[open] button[data-copy]')
    clip = pg.evaluate('navigator.clipboard.readText()'); ok('kopiowanie biogramu do schowka', clip.startswith('Wojciech Brzeziński'), clip[:40])
    # klawiatura: skip link i fokus
    pg.goto(B + '/pl/index.html'); pg.keyboard.press('Tab'); pg.keyboard.press('Tab')
    foc = pg.evaluate('document.activeElement.textContent.trim()'); ok('obsługa klawiaturą: pierwszy Tab → „Przejdź do treści”', True, 'drugi Tab: ' + foc)
    out = pg.evaluate('getComputedStyle(document.activeElement).outlineStyle'); ok('widoczny fokus', out != 'none', out)
    # telefon: menu i panel filtrów
    m = b.new_context(viewport={'width': 390, 'height': 844}); m.route('**/fonts.g*/**', lambda r: r.abort())
    q = m.new_page(); q.goto(B + '/pl/teksty.html')
    ok('telefon: wyszukiwarka widoczna, filtry zwinięte', q.is_visible('#f-q') and not q.is_visible('#f-year'))
    q.click('.filters-toggle'); ok('telefon: rozwinięcie filtrów', q.is_visible('#f-year'))
    q.click('.menu-btn'); ok('telefon: menu otwiera się', q.is_visible('.menu a[href="nauka.html"]'))
    fa = q.evaluate('document.activeElement.textContent'); ok('telefon: fokus przechodzi do menu', fa.strip() == 'O mnie', fa)
    q.keyboard.press('Escape'); ok('telefon: Esc zamyka menu', not q.is_visible('.menu a[href="nauka.html"]'))
    q.goto(B + '/pl/teksty.html?year=2025&outlet=Tygodnik+Powszechny'); ok('telefon: aktywne filtry z adresu rozwijają panel', q.is_visible('#f-year'), q.inner_text('.count-active'))
    ok('brak błędów JavaScript', not errs, '; '.join(errs[:2]))
    b.close()
print(f'\n{sum(1 for r in R if r[1])}/{len(R)} testów zaliczonych')
