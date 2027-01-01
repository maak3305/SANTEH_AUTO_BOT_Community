"""Offline community command engine and opt-in owner-only Telegram adapter."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shlex
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from calculator import calculate_total, calculate_max_bid
from car_rating import rate_car, format_car_rating
from risk_assessment import format_risk_assessment
from presentation import report, HELP_EN, COSTS
from catalogs import read_rows, MAX_ROWS, MAX_CATALOG_BYTES

MAX_TEXT = 250
MAX_RESULTS = 15
HELP = '''Команды:
/cars [поиск] [--max-km 150000] [--run-drive] — каталог
/compare ID ID [ID ID] — сравнение
/car ID — оценка автомобиля и рисков
/route страна порт доставка_США фрахт расходы_порта доставка_до_дома
/calc цена комиссия доставка_США фрахт порт доставка_до_дома таможня ремонт прочее комиссия_%
/maxbid бюджет комиссия комиссия_% доставка_США фрахт порт доставка_до_дома таможня ремонт прочее
Все суммы вводятся в одной валюте. Оценка предварительная.'''


def nonnegative(value):
    if isinstance(value, bool):
        raise ValueError('Ожидается число')
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError('Ожидается число') from None
    if not math.isfinite(result) or not 0 <= result <= 1e12:
        raise ValueError('Число должно быть конечным и неотрицательным')
    return result


class Catalog:
    def __init__(self, rows):
        if not isinstance(rows, list) or len(rows) > MAX_ROWS:
            raise ValueError('Каталог должен быть массивом (не более 1000 записей)')
        self.rows = {}
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError('Запись должна быть объектом')
            car_id, title = row.get('id'), row.get('title')
            if not isinstance(car_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', car_id):
                raise ValueError('Некорректный ID')
            if car_id in self.rows:
                raise ValueError('Повторяющийся ID')
            if not isinstance(title, str) or not title.strip() or len(title) > MAX_TEXT:
                raise ValueError('Некорректное название')
            car = {'id': car_id, 'title': ' '.join(title.split())}
            if not car['title']:
                raise ValueError('Пустое название')
            for k in ('year', '_mileage_km'):
                if row.get(k) is not None:
                    n = nonnegative(row[k]); car[k] = n
                    if k == 'year' and (not n.is_integer() or not 1980 <= n <= 2035):
                        raise ValueError('Некорректный год')
                    if k == '_mileage_km' and n > 1_000_000:
                        raise ValueError('Некорректный пробег')
            for k in ('primary_damage', 'loss_type', 'start_code'):
                value = row.get(k)
                if value is not None:
                    if not isinstance(value, str) or len(value) > MAX_TEXT:
                        raise ValueError('Некорректное текстовое поле')
                    car[k] = ' '.join(value.split())
            self.rows[car_id] = car

    def find(self, query='', max_km=None, run_drive=False):
        result = []
        for car in self.rows.values():
            if query.casefold() not in car['title'].casefold():
                continue
            km = car.get('_mileage_km')
            if max_km is not None and (km is None or km > max_km):
                continue
            if run_drive and not ('run' in car.get('start_code','').lower() and 'drive' in car.get('start_code','').lower()):
                continue
            result.append(car)
        return result


def load_catalog(path, reader=read_rows):
    """Trusted adapters supply raw rows. All sources share validation."""
    return Catalog(reader(path))


class BotCommands:
    def __init__(self, catalog, lang='ru'):
        self.catalog = catalog
        self.en = lang == 'en'
        self.help = HELP_EN if self.en else HELP

    def handle(self, text):
        en = self.en
        if not isinstance(text, str) or len(text) > 1024:
            return 'Error: command too long' if en else 'Ошибка: слишком длинная команда'
        try:
            words = shlex.split(text)
            if not words:
                return self.help
            command, *args = words
            command = command.lower()
            if command in ('/start','/help'):
                return self.help
            if command == '/cars':
                search = []; max_km = None; run_drive = False
                while args:
                    arg = args.pop(0)
                    if arg == '--max-km':
                        if not args: raise ValueError('укажите пробег')
                        max_km = nonnegative(args.pop(0))
                    elif arg == '--run-drive':
                        run_drive = True
                    elif arg.startswith('--'):
                        raise ValueError('неизвестный фильтр')
                    else: search.append(arg)
                rows = self.catalog.find(' '.join(search),max_km,run_drive)
                if not rows: return 'No matches.' if en else 'Нет подходящих автомобилей.'
                result = [f'Found: {len(rows)} (showing {min(len(rows),MAX_RESULTS)})' if en else f'Найдено: {len(rows)} (показано {min(len(rows),MAX_RESULTS)})']
                for car in rows[:MAX_RESULTS]:
                    km = car.get('_mileage_km'); rating = rate_car(car)['score']
                    result.append(f"{car['id']} | {car['title'][:140]} | {int(km) if km is not None else '—'} {'km' if en else 'км'} | {rating if rating is not None else '—'}/100")
                return '\n'.join(result)
            if command in ('/car', '/compare'):
                valid_count = len(args) == 1 if command == '/car' else 2 <= len(args) <= 4
                if not valid_count or len(set(args)) != len(args) or any(k not in self.catalog.rows for k in args):
                    raise ValueError('Invalid selection')
                if not en and command == '/car':
                    car = self.catalog.rows[args[0]]
                    return '\n'.join([f"{car['id']} | {car['title']}", format_car_rating(rate_car(car)), format_risk_assessment(car)])
                note = ('Preliminary scores only. Risk points are not probabilities. Inspect before buying.'
                        if en else 'Оценка предварительная. Баллы риска не означают вероятность. Нужен осмотр.')
                return '\n\n'.join([*(report(self.catalog.rows[k], en) for k in args), note])
            if command == '/route':
                if len(args) != 6 or not all(v.strip() and v.isprintable() for v in args[:2]):
                    raise ValueError('Invalid route')
                country, port = args[:2]
                shipping = sum(nonnegative(v) for v in args[2:])
                label = 'Shipping only' if en else 'Только доставка'
                return f"US → {port} → {country} | {label}: {shipping:.2f}"
            if command in ('/calc','/maxbid'):
                if len(args)!=10: raise ValueError('необходимо 10 значений; /help')
                values = [nonnegative(a) for a in args]
                if command == '/calc':
                    result=calculate_total(*values)
                    return '\n'.join([*(f'{COSTS[k] if en else k}: {v:.2f}' for k,v in result['expenses'].items()), f"{'Total' if en else 'Итого'}: {result['total']:.2f}"])
                result=calculate_max_bid(*values)
                if not result['feasible']: return 'Fixed costs exceed budget.' if en else 'Фиксированные расходы превышают бюджет.'
                return f"{'Maximum bid' if en else 'Максимальная ставка'}: {result['max_bid']:.2f}\n{'Total' if en else 'Итого'}: {result['total_at_max_bid']:.2f}"
            return self.help
        except (ValueError, OverflowError):
            return 'Error: check arguments. /help' if en else 'Ошибка: проверьте параметры команды. /help'


class TelegramAdapter:
    def __init__(self, commands, owner_id, transport):
        if type(owner_id) is not int or owner_id <= 0:
            raise ValueError('Укажите собственный положительный Telegram user ID')
        self.commands, self.owner_id, self.transport = commands, owner_id, transport

    def process(self, update):
        if not isinstance(update,dict): return
        msg = update.get('message')
        if not isinstance(msg,dict): return
        chat = msg.get('chat'); sender = msg.get('from')
        if not isinstance(chat,dict) or not isinstance(sender,dict): return
        if chat.get('type') != 'private' or type(chat.get('id')) is not int or type(sender.get('id')) is not int or chat['id'] != self.owner_id or sender['id'] != self.owner_id:
            return
        if not isinstance(msg.get('text'),str): return
        response = self.commands.handle(msg['text'])
        self.transport('sendMessage',{'chat_id':self.owner_id,'text':response[:4000]})


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class TelegramTransport:
    """Fixed official Telegram endpoint, with errors stripped of URL/token."""
    def __init__(self, token):
        if not isinstance(token,str) or not re.fullmatch(r'\d{5,20}:[A-Za-z0-9_-]{20,100}',token):
            raise ValueError('Нужен собственный корректный токен Telegram')
        self._token = token
        self._opener = build_opener(NoRedirect())

    def __call__(self,method,payload):
        if method not in ('getUpdates','sendMessage'):
            raise ValueError('Неподдерживаемый метод')
        req=Request(f'https://api.telegram.org/bot{self._token}/{method}',data=json.dumps(payload).encode('utf-8'),headers={'Content-Type':'application/json'},method='POST')
        try:
            with self._opener.open(req,timeout=40) as r:
                raw=r.read(MAX_CATALOG_BYTES+1)
            if len(raw)>MAX_CATALOG_BYTES: raise ValueError('large response')
            result=json.loads(raw)
            if not isinstance(result,dict) or result.get('ok') is not True: raise ValueError('api error')
            return result.get('result')
        except (URLError, OSError, ValueError):
            raise RuntimeError('Telegram API недоступен или вернул ошибку') from None


def run_telegram(commands,owner_id,transport):
    adapter=TelegramAdapter(commands,owner_id,transport)
    offset=0
    while True:
        try:
            updates=transport('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':['message']})
        except RuntimeError:
            print('Telegram API error; retry in 10 s',file=sys.stderr)
            time.sleep(10);continue
        if not isinstance(updates,list):
            raise RuntimeError('Некорректный ответ Telegram')
        for update in updates:
            if not isinstance(update,dict) or type(update.get('update_id')) is not int: continue
            offset=max(offset,update['update_id']+1)
            # Never automatically replay a possibly sent message after a lost response.
            try: adapter.process(update)
            except RuntimeError: print('Telegram delivery uncertain; not retrying',file=sys.stderr)


def main(argv=None):
    p=argparse.ArgumentParser(description='SANTEH AUTO BOT Community Edition')
    p.add_argument('--catalog',default=str(Path(__file__).parent/'examples'/'catalog.json'))
    mode=p.add_mutually_exclusive_group();mode.add_argument('--command');mode.add_argument('--telegram',action='store_true')
    p.add_argument('--lang', choices=('en', 'ru'), default='ru')
    mode.add_argument('--web', action='store_true')
    args=p.parse_args(argv)
    try:
        commands=BotCommands(load_catalog(args.catalog), args.lang)
        if args.web:
            from web_demo import serve
            return serve(commands.catalog, args.lang)
        if args.telegram:
            owner=os.environ.get('TELEGRAM_ALLOWED_USER_ID','')
            if not re.fullmatch(r'[1-9][0-9]{0,18}',owner): raise ValueError('Настройте TELEGRAM_ALLOWED_USER_ID')
            transport=TelegramTransport(os.environ.get('TELEGRAM_BOT_TOKEN',''))
            run_telegram(commands,int(owner),transport)
        elif args.command is not None: print(commands.handle(args.command))
        else:
            print(commands.help)
            for line in sys.stdin: print(commands.handle(line.strip()))
    except (OSError,ValueError,RuntimeError) as e:
        if args.lang == 'en':
            print('Startup failed. Check the catalog, optional XLSX dependency, port or Telegram settings.', file=sys.stderr)
            return 1
        print(f'Не удалось запустить: {e}',file=sys.stderr);return 1
    except KeyboardInterrupt:
        return 0
    return 0


if __name__=='__main__': raise SystemExit(main())
