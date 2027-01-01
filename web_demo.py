"""Read-only local web demo and JSON API. No upstream requests."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import parse_qs, urlsplit

from presentation import summary

STYLE = """
*{box-sizing:border-box}body{background:#101820;color:#f3f6fa;font:16px/1.5 system-ui;margin:0}
main{max-width:1070px;margin:auto;padding:5vw 20px}header,form,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
b,a,small{color:#7ee5c9}b{letter-spacing:.13em}h1{font-size:clamp(28px,5vw,48px);margin:38px 0 0}
p,li{color:#b4c3ce}form{margin:28px 0}input,button{padding:12px;border:1px solid #49606e;background:#192934;color:white;border-radius:8px;font:inherit;min-width:0}
input[type=search]{flex:1 1 200px}button{background:#7ee5c9;color:#10252c;cursor:pointer;font-weight:700}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}
article{border:1px solid #324854;border-radius:14px;padding:20px;background:#192732;overflow-wrap:anywhere}
h2{font-size:21px;margin:12px 0}strong{font-size:32px}.critical,.high{color:#ffae91}
ul{padding-left:18px;font-size:14px}footer{margin-top:24px;color:#b4c3ce}
"""


def page(items, lang, query, drive, total):
    def tr(en, ru):
        return en if lang == 'en' else ru

    def card(item):
        score = item['condition'] if item['condition'] is not None else '—'
        km = item.get('_mileage_km')
        mileage = f'{km:,.0f}' if km is not None else '—'
        flags = ''.join(f'<li>{escape(flag)}</li>' for flag in item['flags'])
        return f"""<article><div class="line"><small>{escape(item['id'])}</small>
        <span>{int(item['year']) if 'year' in item else '—'}</span></div>
        <h2>{escape(item['title'])}</h2>{mileage} {tr('km','км')} · {escape(item.get('start_code','—'))}
        <p>{escape(item.get('primary_damage','—'))}</p>
        <div class="line"><div>{tr('Condition','Состояние')}<br><strong>{score}</strong> / 100</div>
        <div>{tr('Coverage','Полнота данных')}<br><strong>{item['coverage']}%</strong></div></div>
        <p class="{item['risk']}">{tr('Risk','Риск')} · {escape(item['risk_label'])}</p><ul>{flags}</ul></article>"""

    return f"""<!doctype html><html lang="{lang}"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Santeh Auto · Community</title><style>{STYLE}</style><main>
    <header><b>SANTEH AUTO / COMMUNITY</b><a href="/?lang={tr('ru','en')}">{tr('Русский','English')}</a></header>
    <h1>{tr('Compare auction lots','Сравнение лотов')}</h1>
    <p>{tr('Higher condition scores are better. Coverage shows how much information is available.',
           'Чем выше оценка, тем лучше состояние. Полнота показывает долю известных данных.')}</p>
    <form method="get"><input type="hidden" name="lang" value="{lang}">
    <input type="search" name="q" value="{escape(query)}" aria-label="{tr('Title','Название')}" placeholder="{tr('Search by title','Поиск по названию')}">
    <label><input type="checkbox" name="drive" value="1" {'checked' if drive else ''}> Run &amp; Drive</label>
    <button>{tr('Filter','Показать')}</button></form>
    <p>{tr('Showing','Показано')} {len(items)} / {total}</p>
    <section>{''.join(map(card, items))}</section>
    <footer>{tr('Preliminary estimates only. Unknown risk requires further checks.',
                'Оценка предварительная. Неизвестный риск требует дополнительной проверки.')}</footer></main></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            return self.send_error(403)
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            return self.send_error(403)
        url = urlsplit(self.path)
        if url.path not in ('/', '/api/cars'):
            return self.send_error(404)
        try:
            params = parse_qs(url.query, max_num_fields=12)
        except ValueError:
            return self.send_error(400)
        lang = params.get('lang', [self.server.lang])[0]
        if lang not in ('en', 'ru'):
            return self.send_error(400)
        query = params.get('q', [''])[0]
        drive = params.get('drive') == ['1']
        rows = self.server.catalog.find(query, run_drive=drive)
        if url.path == '/api/cars':
            mime = 'application/json'
            data = json.dumps([summary(row, lang == 'en') for row in rows])
        else:
            mime = 'text/html'
            data = page([summary(row, lang == 'en') for row in rows[:30]], lang, query, drive, len(rows))
        body = data.encode()
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)


def local_server(catalog, lang, port=8765):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.catalog, server.lang = catalog, lang
    return server


def serve(catalog, lang):
    with local_server(catalog, lang) as server:
        print('http://127.0.0.1:8765/', flush=True)
        server.serve_forever()
