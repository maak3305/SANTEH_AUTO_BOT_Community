"""English output for catalog-only reports."""
from risk_assessment import assess_risk
from car_rating import rate_car

HELP_EN = """Commands
/cars [search] [--max-km 150000] [--run-drive]
/car ID
/compare ID ID [ID ID]
/route country port inland freight port_cost final_delivery
/calc price fee inland freight port final_delivery customs repair other fee_percent
/maxbid budget fee fee_percent inland freight port final_delivery customs repair other
Use one currency. Estimates are preliminary."""

COSTS = {
    'Покупка на аукционе': 'Auction price',
    'Фиксированная комиссия аукциона': 'Fixed fee',
    'Комиссия аукциона, %': 'Variable fee amount',
    'Доставка по США': 'Inland transport',
    'Морской фрахт': 'Sea freight',
    'Расходы в Клайпеде': 'Port costs',
    'Доставка до Беларуси': 'Final delivery',
    'Таможня (введённая оценка)': 'Customs estimate',
    'Ремонт (введённая оценка)': 'Repair estimate',
    'Прочие расходы': 'Other expenses',
}
FLAGS = {
    'Заявлено затопление / Water': 'Flood or water damage reported',
    'Заявлен пожар': 'Fire reported',
    'Возможное срабатывание подушек безопасности': 'Possible airbag deployment',
    'Упоминаются возможные структурные повреждения': 'Possible structural damage',
    'Упоминаются возможные повреждения двигателя/трансмиссии': 'Possible engine or transmission damage',
    'Упоминаются возможные повреждения подвески': 'Possible suspension damage',
    'На фото/в описании упоминается жидкость или утечка': 'Possible fluid leak',
    'Указан значительный масштаб повреждений': 'Severe damage reported',
    'Автомобиль не запускается / Stationary': 'Stationary vehicle',
    'AI-анализ фотографий ещё не выполнен': 'Photos have not been assessed',
}


def summary(car, en):
    rating = rate_car(car)
    risk = assess_risk(car)
    return dict(car, condition=rating['score'], coverage=rating['coverage_percent'],
                risk=risk['level'], risk_points=risk['score'],
                flags=[FLAGS.get(f, 'Review auction disclosure') for f in risk['flags']] if en else risk['flags'],
                risk_label=risk['level'] if en else risk['label'])


def report(car, en):
    item = summary(car, en)
    score = item['condition'] if item['condition'] is not None else '—'
    labels = ('Condition', 'Coverage', 'Risk') if en else ('Состояние', 'Полнота данных', 'Риск')
    return (f"{item['id']} | {item['title']}\n"
            f"{item.get('_mileage_km', '—')} {'km' if en else 'км'} · {item.get('primary_damage', '—')}\n"
            f"{labels[0]}: {score}/100 · {labels[1]}: {item['coverage']}%\n"
            f"{labels[2]}: {item['risk_label']} · " + ' · '.join(item['flags']))
