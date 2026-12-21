import sys,threading,http.server,functools,socketserver
from playwright.sync_api import sync_playwright
srv=socketserver.TCPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory='.'));port=srv.server_address[1]
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:None
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844}); c.route('**/fonts.g*/**',lambda r:r.abort())
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{port}/pl/teksty.html')
    print('count0',pg.inner_text('.count'))
    pg.click('button[data-topic="disinfo"]'); print('disinfo',pg.inner_text('.count'))
    pg.check('#f-co'); print('+co',pg.inner_text('.count'))
    pg.click('button[data-topic=""]'); pg.uncheck('#f-co'); pg.fill('#f-q','ksiezyc'); print('q ksiezyc',pg.inner_text('.count'))
    pg.fill('#f-q',''); pg.select_option('#f-year','2025'); print('2025',pg.inner_text('.count'), pg.locator('.year h2').all_inner_texts())
    pg.select_option('#f-year',''); pg.select_option('#f-kind','podcast'); print('podcast',pg.inner_text('.count'))
    pg.select_option('#f-kind',''); pg.click('.load-more'); print('more',pg.inner_text('.count'))
    pg.click('.menu-btn'); print('menu visible', pg.is_visible('.menu a[href="nauka.html"]')); pg.keyboard.press('Escape'); print('menu after esc', pg.is_visible('.menu a[href="nauka.html"]'))
    pg.click('button[data-set-palette="b"]'); pg.goto(f'http://127.0.0.1:{port}/pl/index.html'); print('palette persisted', pg.evaluate('document.documentElement.dataset.palette'))
    pg.click('.lang-switch a'); print('lang ->', pg.url)
    pg.goto(f'http://127.0.0.1:{port}/en/writing.html'); print('en piece link', pg.locator('a[href="writing-algorithms-of-democracy-deepfake.html"]').count())
    print('errors',errs); b.close()
