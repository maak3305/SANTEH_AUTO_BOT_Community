import json
import tempfile
import unittest
from pathlib import Path
from community_bot import Catalog, BotCommands, TelegramAdapter, load_catalog

DEMO = [
    {'id':'DEMO-1','title':'Example sedan', 'year':2020,'_mileage_km':60000,'start_code':'Run & Drive','primary_damage':'Minor dents'},
    {'id':'DEMO-2','title':'Example SUV','year':2018,'_mileage_km':120000,'start_code':'Stationary','primary_damage':'Flood'},
    {'id':'DEMO-3','title':'Example wagon','year':2019,'primary_damage':'Front end'},
]

class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.bot = BotCommands(Catalog(DEMO))
    def test_list_and_filter(self):
        self.assertIn('DEMO-1', self.bot.handle('/cars'))
        self.assertNotIn('DEMO-2', self.bot.handle('/cars --run-drive'))
        self.assertNotIn('DEMO-3', self.bot.handle('/cars --max-km 80000'))
        self.assertIn('DEMO-1', self.bot.handle('/cars sedan'))
    def test_detail_and_risk(self):
        self.assertIn('/100', self.bot.handle('/car DEMO-1'))
        self.assertIn('затоп', self.bot.handle('/car DEMO-2').lower())
    def test_calculations(self):
        self.assertIn('12800.00', self.bot.handle('/calc 4000 500 300 1000 400 600 5000 1000 0 0'))
        self.assertIn('2000.00', self.bot.handle('/maxbid 3000 1000 0 0 0 0 0 0 0 0'))
    def test_invalid_input(self):
        for query in ('/cars --max-km nan','/cars --max-km -1','/cars --wat','/car','/calc nan 0 0 0 0 0 0 0 0 0','/cars "'):
            self.assertIn('Ошибка', self.bot.handle(query),query)
    def test_catalog_duplicates_and_type(self):
        for data in ([DEMO[0],DEMO[0]], {'bad':'data'}, [{'id':'BAD','title':5}], [{'id':'BAD','title':'Title','_mileage_km':float('inf')}], [{'id':'BAD','title':'Title','year':True}]):
            with self.assertRaises(ValueError): Catalog(data)
    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.json';p.write_text(json.dumps(DEMO));self.assertEqual(len(load_catalog(p).rows),3)
    def test_adapter_access(self):
        calls=[]
        a=TelegramAdapter(self.bot,123,lambda method,payload:calls.append((method,payload)))
        a.process({'message':{'chat':{'id':123,'type':'private'},'from':{'id':999},'text':'/cars'}})
        a.process({'message':{'chat':{'id':123,'type':'group'},'from':{'id':123},'text':'/cars'}})
        self.assertEqual(calls,[])
        a.process({'message':{'chat':{'id':123,'type':'private'},'from':{'id':123},'text':'/cars'}})
        self.assertEqual(calls[0][0],'sendMessage');self.assertIn('DEMO-1',calls[0][1]['text'])
    def test_adapter_fails_closed(self):
        with self.assertRaises(ValueError): TelegramAdapter(self.bot,0,lambda *_:None)
        with self.assertRaises(ValueError): TelegramAdapter(self.bot,True,lambda *_:None)

if __name__=='__main__': unittest.main()
