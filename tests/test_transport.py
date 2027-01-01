import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError
from community_bot import TelegramTransport, NoRedirect, run_telegram, BotCommands, Catalog

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.token='1'*8+':'+'A'*40  # deliberately synthetic
        self.transport=TelegramTransport(self.token)
    def test_request_is_fixed_https_and_json(self):
        with patch.object(self.transport._opener,'open',return_value=io.BytesIO(b'{"ok":true,"result":[]}')) as call:
            self.assertEqual(self.transport('getUpdates',{'offset':12}),[])
            request=call.call_args.args[0]
            self.assertEqual(request.full_url,'https://api.telegram.org/bot'+self.token+'/getUpdates')
            self.assertEqual(json.loads(request.data),{'offset':12})
            self.assertEqual(request.method,'POST')
    def test_errors_do_not_expose_token(self):
        with patch.object(self.transport._opener,'open',side_effect=URLError(self.token)):
            with self.assertRaises(RuntimeError) as e: self.transport('getUpdates',{})
        self.assertNotIn(self.token,str(e.exception))
    def test_rejects_other_method_and_redirect(self):
        with self.assertRaises(ValueError): self.transport('deleteWebhook',{})
        self.assertIsNone(NoRedirect().redirect_request(None,None,301,'moved',{},'https://example.invalid/'))
    def test_delivery_uncertain_not_replayed_in_session(self):
        calls=[]
        def fake(method,payload):
            calls.append((method,payload))
            if method=='sendMessage': raise RuntimeError('synthetic failure')
            if len(calls)==1:
                return [{'update_id':5,'message':{'chat':{'id':123,'type':'private'},'from':{'id':123},'text':'/help'}}]
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt): run_telegram(BotCommands(Catalog([])),123,fake)
        self.assertEqual([x[0] for x in calls],['getUpdates','sendMessage','getUpdates'])
        self.assertEqual(calls[-1][1]['offset'],6)
