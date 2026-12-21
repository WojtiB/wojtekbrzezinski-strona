import sys, os, json, threading, http.server, functools, socketserver
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1]; OUTD = sys.argv[2]; os.makedirs(OUTD, exist_ok=True)
FONTCSS = ''
for fam, pre in (('Instrument Sans', 'instrument-sans'),):
    for sub, rng in (('latin', 'U+0000-00FF,U+2000-206F,U+20AC,U+2122'), ('latin-ext', 'U+0100-02AF,U+1E00-1EFF')):
        for st in ('normal', 'italic'):
            FONTCSS += f"@font-face{{font-family:'{fam}';font-style:{st};font-weight:100 900;src:url(http://127.0.0.1:PORT/__fonts/{pre}-{sub}-wght-{st}.woff2) format('woff2');unicode-range:{rng}}}\n"
for sub, rng in (('latin', 'U+0000-00FF,U+2000-206F,U+20AC,U+2122'), ('latin-ext', 'U+0100-02AF,U+1E00-1EFF')):
    for st in ('normal', 'italic'):
        FONTCSS += f"@font-face{{font-family:'Instrument Serif';font-style:{st};font-weight:400;src:url(http://127.0.0.1:PORT/__fonts/instrument-serif-{sub}-400-{st}.woff2) format('woff2');unicode-range:{rng}}}\n"
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p):
        if p.startswith('/__fonts/'): return '/home/claude/qa/fonts/' + p.split('/')[-1]
        return super().translate_path(p)
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
FONTCSS = FONTCSS.replace('PORT', str(port))
pages = sys.argv[3].split(',')
widths = [int(w) for w in sys.argv[4].split(',')]
pal = sys.argv[5] if len(sys.argv) > 5 else 'a'
report = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in widths:
        ctx = b.new_context(viewport={'width': w, 'height': 900})
        ctx.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=FONTCSS))
        ctx.route('**/fonts.gstatic.com/**', lambda r: r.abort())
        for pg_path in pages:
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda ex: errs.append(str(ex)))
            pg.goto(f'http://127.0.0.1:{port}/{pg_path}?p={pal}', wait_until='networkidle')
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(150)
            info = pg.evaluate('''() => {
              const W = document.documentElement.clientWidth;
              const over = [];
              document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
                if (r.width && (r.right > W + 1 || r.left < -1) && getComputedStyle(el).position !== 'absolute' && !el.closest('.skip'))
                  over.push((el.className || el.tagName) + ':' + Math.round(r.right)); });
              const sw = document.documentElement.scrollWidth;
              const fontsOk = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + f.style);
              const broken = [...document.images].filter(i => !i.complete || !i.naturalWidth).map(i => i.src);
              const links = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => h && !h.startsWith('http') && !h.startsWith('mailto') && !h.startsWith('#'));
              return {sw, W, over: over.slice(0, 6), fonts: [...new Set(fontsOk)], broken, links};
            }''')
            name = pg_path.replace('/', '_').replace('.html', '') + f'_{w}_{pal}.png'
            pg.screenshot(path=os.path.join(OUTD, name), full_page=True)
            report.append({'page': pg_path, 'w': w, 'hscroll': info['sw'] > info['W'], 'over': info['over'], 'broken': info['broken'], 'errs': errs, 'fonts': len(info['fonts']), 'links': info['links']})
            pg.close()
        ctx.close()
    b.close()
# broken internal links
missing = set()
for r in report:
    base = os.path.dirname(r['page'])
    for h in r['links']:
        f = os.path.normpath(os.path.join(ROOT, base, h.split('#')[0].split('?')[0]))
        if not os.path.exists(f): missing.add((r['page'], h))
for r in report:
    flag = [k for k in ('hscroll',) if r[k]] + (['over'] if r['over'] else []) + (['broken'] if r['broken'] else []) + (['errs'] if r['errs'] else [])
    print(r['page'], r['w'], 'fonts', r['fonts'], 'OK' if not flag else flag, r['over'][:3], r['errs'][:2], r['broken'][:2])
print('missing links:', sorted(missing)[:20])
