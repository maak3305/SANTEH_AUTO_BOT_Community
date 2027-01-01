from http.client import HTTPConnection
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from community_bot import Catalog, BotCommands, load_catalog
from web_demo import local_server
from car_rating import rate_car

ROOT = Path(__file__).resolve().parents[1]
DEMO = load_catalog(ROOT / 'examples/catalog.json')


class ReleaseTests(unittest.TestCase):
    def test_commands(self):
        bot = BotCommands(DEMO, 'en')
        for command, part in [
            ('/help', 'Commands'), ('/cars', 'Found: 3'), ('/car DEMO-2', 'Flood or water'),
            ('/compare DEMO-1 DEMO-2', 'critical'), ('/cars --bad', 'Error'),
            ('/compare DEMO-1 DEMO-1', 'Error'), ('/compare DEMO-1 missing', 'Error'),
            ('/calc 4000 500 300 1000 400 600 5000 1000 0 0', 'Total: 12800.00'),
            ('/maxbid 3000 1000 0 0 0 0 0 0 0 0', 'Maximum bid: 2000.00'),
        ]:
            with self.subTest(command=command):
                result = bot.handle(command)
                self.assertIn(part, result)
                self.assertNotRegex(result, '[а-яА-Я]')
        self.assertIn('Риск', BotCommands(DEMO).handle('/compare DEMO-1 DEMO-2'))

    def test_start_code_filter_and_rating_agree(self):
        for status, expected in [
            ('Run & Drive', 100), ('RUN/DRIVE', 100), ('Runs and Drives', 100),
            ('Engine Starts', 60), ('Stationary', 0), ('Not Run & Drive', 0),
            ('Does not run or drive', 0), ('Run and Drive - NO', 0),
            ('Runs and Drives?', 0), ('Never starts', 0),
        ]:
            with self.subTest(status=status):
                row = dict(id='sample', title='Example', start_code=status)
                self.assertEqual(bool(Catalog([row]).find(run_drive=True)), expected == 100)
                self.assertEqual(rate_car(row)['score'], expected)

    def test_routes(self):
        bot = BotCommands(DEMO, 'en')
        self.assertIn('1550.00', bot.handle('/route Poland Gdansk 250 950 200 150'))
        self.assertIn('Error', bot.handle('/route Poland Gdansk 250 950 -5 100'))

    def test_custom_source_validation(self):
        with self.assertRaises(ValueError):
            load_catalog('demo', reader=lambda source: [{'id': source, 'title': ''}])

    def test_csv_equivalence(self):
        self.assertEqual(DEMO.rows, load_catalog(ROOT / 'examples/catalog.csv').rows)

    def test_csv_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'data.csv'
            for data in ['id,id,title', 'id,title\na', 'id,title\na,b\na,c', 'id,title,year\na,b,nan']:
                path.write_text(data)
                with self.assertRaises(ValueError):
                    load_catalog(path)

    @unittest.skipUnless(find_spec('openpyxl'), 'optional Excel support')
    def test_excel(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'data.xlsx'
            book = Workbook()
            book.active.append(['id','title','year'])
            book.active.append(['A','Example',2020])
            book.save(path)
            self.assertEqual(load_catalog(path).rows['A']['year'], 2020)
            book.active.append(['B','=1+1',2021])
            book.save(path)
            with self.assertRaises(ValueError):
                load_catalog(path)
            book.close()

    def test_loopback(self):
        catalog = Catalog([*DEMO.rows.values(), {'id':'a','title':'<script>alert(1)</script>'}])
        with local_server(catalog, 'en', 0) as server:
            thread = Thread(target=server.serve_forever, args=(0.02,))
            thread.start()
            try:
                def get(path, headers=None):
                    conn = HTTPConnection(*server.server_address, timeout=3)
                    try:
                        conn.request('GET', path, headers=headers or {})
                        resp = conn.getresponse()
                        return resp.status, resp.read().decode()
                    finally:
                        conn.close()

                self.assertEqual(get('/', {'Host':'other.example'})[0], 403)
                self.assertEqual(get('/missing')[0], 404)
                self.assertIn('&lt;script&gt;', get('/')[1])
                self.assertIn('Сравнение', get('/?lang=ru')[1])
                rows = json.loads(get('/api/cars?drive=1')[1])
                self.assertEqual([r['id'] for r in rows], ['DEMO-1'])
                self.assertEqual(json.loads(get('/api/cars?q=suv')[1])[0]['risk'], 'critical')
            finally:
                server.shutdown()
                thread.join()
