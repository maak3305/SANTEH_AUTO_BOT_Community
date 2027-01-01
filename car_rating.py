"""Heuristic ratings for the standalone Community Edition.

This is a preliminary condition score, not a market valuation or purchase advice.
Only available criteria contribute to the denominator; missing AI analysis is not
treated as a negative finding. Coverage is reported separately.
"""
import re


def is_run_drive(value):
    """Match complete affirmative auction codes, never a substring of a denial."""
    code = str(value or "").strip().casefold()
    return re.fullmatch(r"runs?(?:\s*[/&]\s*|\s+and\s+|\s+)drives?", code) is not None


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if number > 0 else None
    match = re.search(r"\d+(?:\.\d+)?", str(value).replace(",", ""))
    if not match:
        return None
    try:
        number = float(match.group(0))
    except ValueError:
        return None
    return number if number > 0 else None


def _photo_coverage_ratio(damage_analysis, car=None):
    try:
        raw_available = damage_analysis.get("images_available")
        if raw_available is None and isinstance(car, dict):
            raw_available = car.get("image_count")
            if not raw_available:
                images = car.get("images")
                raw_available = len(images) if isinstance(images, (list, dict)) else 0
        available = int(raw_available)
        analyzed = int(damage_analysis.get("images_analyzed", 0))
    except (TypeError, ValueError):
        return None
    return analyzed / available if available > 0 else None


def _repair_points(high):
    anchors = ((0, 35), (1000, 35), (2500, 30), (4000, 22), (6000, 12), (8000, 5), (12000, 0))
    if high >= anchors[-1][0]:
        return 0.0
    for (left_cost, left_points), (right_cost, right_points) in zip(anchors, anchors[1:]):
        if high <= right_cost:
            fraction = (high - left_cost) / (right_cost - left_cost)
            return round(left_points + (right_points - left_points) * fraction, 2)
    return 0.0


def _damage_scope_points(damage_analysis, car=None):
    """Score only confirmed visible severity and adequate negative-photo coverage."""
    status = str(damage_analysis.get("status") or "").lower()
    if status == "not_visible":
        coverage = _photo_coverage_ratio(damage_analysis, car)
        if coverage is not None and coverage < 0.5:
            return None, None
        return 15, "Gemini: видимые повреждения на проанализированных фото не обнаружены +15/15"

    raw_parts = damage_analysis.get("damaged_parts")
    if not isinstance(raw_parts, list):
        return None, None
    parts = {str(part).strip().casefold() for part in raw_parts if str(part).strip()}
    if not parts:
        return None, None

    severities = []
    findings = damage_analysis.get("photo_findings")
    if isinstance(findings, list):
        for finding in findings:
            if not isinstance(finding, dict) or finding.get("damage_visible") is False:
                continue
            try:
                severity = float(finding.get("severity"))
            except (TypeError, ValueError):
                continue
            if 1 <= severity <= 3:
                severities.append(severity)
    max_severity = max(severities, default=1)
    points = max(0, 15 - max(0, len(parts) - 1) * 2.5 - max(0, max_severity - 1) * 2.5)
    return points, (
        f"Gemini: масштаб видимых повреждений ({len(parts)} дет., "
        f"макс. severity {max_severity:g}) +{points:g}/15"
    )


def rate_car(car, damage_analysis=None):
    """Return a repair- and damage-extent-sensitive condition score with coverage."""
    damage_analysis = damage_analysis if isinstance(damage_analysis, dict) else {}
    score = 0.0
    available_max = 0.0
    known = 0
    details = []

    year = _number(car.get("year"))
    if year is not None and 1980 <= year <= 2035:
        known += 1
        available_max += 10
        points = 10 if year >= 2018 else 8.5 if year >= 2017 else 7 if year >= 2016 else 5 if year >= 2014 else 3
        score += points
        details.append(f"год +{points:g}/10")

    mileage = _number(car.get("_mileage_km"))
    if mileage is None:
        raw_value = car.get("odometer")
        if raw_value is None:
            raw_value = car.get("mileage")
        raw = _number(raw_value)
        if raw is not None and raw < 999999:
            mileage = raw * 1.60934
    if mileage is not None and mileage <= 1_000_000:
        known += 1
        available_max += 15
        points = 15 if mileage <= 50_000 else 12.75 if mileage <= 100_000 else 10.5 if mileage <= 150_000 else 7.5 if mileage <= 200_000 else 3.75 if mileage <= 250_000 else 0
        score += points
        details.append(f"пробег +{points:g}/15")

    start = " ".join(str(car.get("start_code") or "").casefold().split())
    if start:
        known += 1
        available_max += 10
        points = 0
        if is_run_drive(start):
            points = 10
        elif start in {"starts", "runs", "engine starts", "engine runs", "starts only"}:
            points = 6
        score += points
        details.append(f"статус запуска +{points:g}/10")

    damage = (str(car.get("primary_damage") or "") + " " + str(car.get("loss_type") or "")).lower()
    if damage.strip():
        known += 1
        available_max += 15
        points = 15 if re.search(r"minor|hail|царап|град|scratch|dent", damage, re.I) else 9 if re.search(r"rear|зад", damage, re.I) else 7.2 if re.search(r"side|бок", damage, re.I) else 6 if re.search(r"front|перед", damage, re.I) else 3
        score += points
        details.append(f"тип повреждения +{points:g}/15")

    status = str(damage_analysis.get("status") or "").lower()
    if status == "detected":
        raw_high = damage_analysis.get("repair_high_usd")
        try:
            high = float(raw_high)
        except (TypeError, ValueError):
            high = float("nan")
        if raw_high is not None and high >= 0 and high < float("inf"):
            if str(damage_analysis.get("confidence") or "").lower() != "low":
                known += 1
                available_max += 35
                points = _repair_points(high)
                score += points
                details.append(f"Gemini: верхняя оценка ремонта +{points:g}/35")
            else:
                details.append("Gemini: низкая уверенность; AI-критерии не включены в рейтинг")

    if str(damage_analysis.get("confidence") or "").lower() != "low":
        scope_points, scope_detail = _damage_scope_points(damage_analysis, car)
        if scope_points is not None:
            known += 1
            available_max += 15
            score += scope_points
            details.append(scope_detail)
        if str(damage_analysis.get("confidence") or "").lower() == "medium":
            details.append("Уверенность Gemini: средняя")


    condition_score = int(score / available_max * 100 + 0.5) if available_max else None
    if condition_score is None:
        label = "недостаточно данных"
    elif condition_score >= 80:
        label = "хорошее"
    elif condition_score >= 65:
        label = "среднее"
    else:
        label = "требует внимания"

    return {
        "score": condition_score,
        "label": label,
        "known_fields": known,
        "total_fields": 6,
        "coverage_percent": round(known / 6 * 100),
        "details": details,
    }

def format_car_rating(rating):
    score = "—" if rating["score"] is None else str(rating["score"])
    return (
        f"⭐ Предварительная оценка: {score}/100 — {rating['label']}\n"
        f"📊 Полнота данных: {rating['known_fields']}/"
        f"{rating['total_fields']} ({rating['coverage_percent']}%)"
    )


def sort_cars_by_rating(cars, damage_cache=None):
    """Sort like the Worker: score first, then coverage; stable for ties."""
    damage_cache = damage_cache or {}

    def normalize_identity(value):
        return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())

    def analysis_for(car):
        candidates = {
            normalize_identity(car.get(field))
            for field in ("lot", "vin", "url")
            if car.get(field)
        }
        for key, value in damage_cache.items():
            if normalize_identity(key) in candidates and isinstance(value, dict):
                return value
        return None

    return sorted(
        cars,
        key=lambda car: (
            rate_car(car, analysis_for(car))["score"] if rate_car(car, analysis_for(car))["score"] is not None else -1,
            rate_car(car, analysis_for(car))["coverage_percent"],
        ),
        reverse=True,
    )
