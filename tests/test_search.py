import json
import re
import unittest
from xml.etree import ElementTree
from scripts.localize import DOCS, ROOT, russian


class SearchPages(unittest.TestCase):
    def test_static_languages(self):
        en = (DOCS / 'index.html').read_text(encoding='utf-8')
        ru = (DOCS / 'ru.html').read_text(encoding='utf-8')
        self.assertEqual(ru, russian(en), 'Run python scripts/localize.py')
        self.assertIn('6 019,42', ru)
        self.assertIn('6,019.42', en)
        for lang, page, url in [('en', en, ROOT), ('ru', ru, ROOT+'ru.html')]:
            self.assertIn(f'<html lang="{lang}">', page)
            self.assertIn(f'rel="canonical" href="{url}"', page)
            self.assertIn(f'property="og:url" content="{url}"', page)
            for code, path in [('en',''), ('ru','ru.html'), ('x-default','')]:
                self.assertIn(f'rel="alternate" hreflang="{code}" href="{ROOT}{path}"', page)
            data = json.loads(re.search(r'application/ld\+json">(.+?)</script>',page,re.S)[1])
            self.assertEqual(data['url'], url)
            self.assertIn(data['description'], page.split('<script')[0])
            self.assertEqual(page.count('<h1 '),1)

    def test_sitemap_and_preview(self):
        tree = ElementTree.parse(DOCS / 'sitemap.xml')
        self.assertEqual([el.text for el in tree.findall('.//{*}loc')], [ROOT,ROOT+'ru.html'])
        for name in ['icon.png','preview.png']:
            self.assertTrue((DOCS / name).read_bytes().startswith(b'\x89PNG'))
