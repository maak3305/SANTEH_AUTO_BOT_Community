"""Transparent vehicle import cost estimates and maximum auction-bid calculations."""
import math

def _amount(value, field_name):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field_name}» должно быть числом.") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"Поле «{field_name}» должно быть конечным неотрицательным числом.")
    return number

def _fee_percent(value):
    percent = _amount(value, "Комиссия аукциона, %")
    if percent > 100:
        raise ValueError("Процент комиссии не может превышать 100%.")
    return percent

def calculate_total(auction_price, auction_fee, usa_delivery, sea_freight,
                    klaipeda_costs, belarus_delivery, customs_amount,
                    repair_estimate=0, other_costs=0, auction_fee_percent=0):
    price = _amount(auction_price, "Цена покупки")
    fee_percent = _fee_percent(auction_fee_percent)
    expenses = {
        "Покупка на аукционе": price,
        "Фиксированная комиссия аукциона": _amount(auction_fee, "Комиссия аукциона"),
        "Комиссия аукциона, %": round(price * fee_percent / 100, 2),
        "Доставка по США": _amount(usa_delivery, "Доставка по США"),
        "Морской фрахт": _amount(sea_freight, "Морской фрахт"),
        "Расходы в Клайпеде": _amount(klaipeda_costs, "Расходы в Клайпеде"),
        "Доставка до Беларуси": _amount(belarus_delivery, "Доставка до Беларуси"),
        "Таможня (введённая оценка)": _amount(customs_amount, "Таможня"),
        "Ремонт (введённая оценка)": _amount(repair_estimate, "Ремонт"),
        "Прочие расходы": _amount(other_costs, "Прочие расходы"),
    }
    return {"expenses": expenses, "total": round(sum(expenses.values()), 2)}

def calculate_max_bid(budget, auction_fee, auction_fee_percent, usa_delivery,
                      sea_freight, klaipeda_costs, belarus_delivery,
                      customs_amount, repair_estimate=0, other_costs=0):
    limit = _amount(budget, "Общий бюджет")
    fee_percent = _fee_percent(auction_fee_percent)
    fixed_expenses = {
        "Фиксированная комиссия аукциона": _amount(auction_fee, "Комиссия аукциона"),
        "Доставка по США": _amount(usa_delivery, "Доставка по США"),
        "Морской фрахт": _amount(sea_freight, "Морской фрахт"),
        "Расходы в Клайпеде": _amount(klaipeda_costs, "Расходы в Клайпеде"),
        "Доставка до Беларуси": _amount(belarus_delivery, "Доставка до Беларуси"),
        "Таможня (введённая оценка)": _amount(customs_amount, "Таможня"),
        "Ремонт (введённая оценка)": _amount(repair_estimate, "Ремонт"),
        "Прочие расходы": _amount(other_costs, "Прочие расходы"),
    }
    fixed_total = sum(fixed_expenses.values())
    remaining = limit - fixed_total
    feasible = remaining >= 0
    max_bid = max(0.0, remaining / (1 + fee_percent / 100)) if feasible else 0.0
    percent_fee = max_bid * fee_percent / 100
    total = fixed_total + max_bid + percent_fee
    return {
        "budget": round(limit, 2), "fixed_expenses": fixed_expenses,
        "fixed_total": round(fixed_total, 2), "max_bid": round(max_bid, 2),
        "auction_percent_fee_at_max": round(percent_fee, 2),
        "total_at_max_bid": round(total, 2),
        "remaining_budget": round(max(0.0, limit-total), 2),
        "feasible": feasible, "auction_fee_percent": fee_percent,
    }
