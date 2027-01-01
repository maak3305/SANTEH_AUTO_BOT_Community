"""Generate the Russian static page from the English page and bilingual labels."""
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[1] / 'docs'
ROOT = 'https://maak3305.github.io/SANTEH_AUTO_BOT_Community/'


def russian(source):
    def swap(match):
        return f'data-en="{match[3]}"{match[2]}>{match[1]}<'

    result = re.sub(r'data-ru="([^"]*)"([^>]*)>([^<]*)<', swap, source)
    return (result.replace('<html lang="en">', '<html lang="ru">')
            .replace('en_US', 'ru_RU')
            .replace('href="./"><svg', 'href="ru.html"><svg')
            .replace('id="lang" href="ru.html" hreflang="ru">RU',
                     'id="lang" href="./" hreflang="en">EN')
            .replace('aria-label="Lots"', 'aria-label="Лоты"')
            .replace('aria-label="Previous"', 'aria-label="Назад"')
            .replace('aria-label="Next"', 'aria-label="Далее"')
            .replace(f'rel="canonical" href="{ROOT}"', f'rel="canonical" href="{ROOT}ru.html"')
            .replace(f'property="og:url" content="{ROOT}"', f'property="og:url" content="{ROOT}ru.html"')
            .replace(f'"url":"{ROOT}"', f'"url":"{ROOT}ru.html"')
            .replace('Car auction bid calculator and import costs | SANTEH Auto',
                     'Калькулятор ставки и расходов на авто из США | SANTEH Auto')
            .replace('Estimate your maximum auction bid after fees, shipping, customs and repairs. Compare two routes and import CSV or JSON files in your browser.',
                     'Рассчитайте максимальную ставку на авто из США с учётом комиссии, доставки, таможни и ремонта. Сравните два маршрута и загрузите лоты из CSV или JSON.'))


if __name__ == '__main__':
    source = (DOCS / 'index.html').read_text(encoding='utf-8')
    (DOCS / 'ru.html').write_text(russian(source), encoding='utf-8')
