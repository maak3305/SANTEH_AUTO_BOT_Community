"""Conservative risk flags combining auction disclosures and Gemini photo analysis.

The score is a triage signal (higher means more risk), not a purchase recommendation.
"""
import re

HIGH_RISK_AUCTION = {
    "flood": ("Заявлено затопление / Water", 55),
    "water": ("Заявлено затопление / Water", 55),
    "fire": ("Заявлен пожар", 55),
    "burn": ("Заявлен пожар", 55),
}
TEXT_FLAGS = [
    (r"\b(frame|unibody|структурн\w*|лонжерон\w*|стойк\w*|геометри\w*)\b",
     "Упоминаются возможные структурные повреждения", 35),
    (r"\b(engine|transmission|двигател\w*|коробк\w*|трансмисс\w*)\b.{0,50}\b(damage|damaged|поврежд|неисправ)\w*",
     "Упоминаются возможные повреждения двигателя/трансмиссии", 25),
    (r"\b(suspension|подвеск\w*)\b.{0,50}\b(damage|damaged|поврежд|деформац)\w*",
     "Упоминаются возможные повреждения подвески", 20),
    (r"\b(fluid|leak|leaking|жидкост\w*|теч\w*)\b",
     "На фото/в описании упоминается жидкость или утечка", 15),
]
SEVERITY_FLAGS = [
    (r"\b(major|severe|extensive|сильн\w*|значительн\w*|серьёзн\w*|серьезн\w*)\b",
     "Указан значительный масштаб повреждений", 12),
]


def assess_risk(car, analysis=None):
    analysis = analysis if isinstance(analysis, dict) else {}
    auction_text = " ".join(
        str(car.get(key) or "") for key in ("primary_damage", "loss_type")
    ).lower()
    findings = analysis.get("photo_findings")
    photo_notes = " ".join(
        str(item.get("note_ru") or "") for item in findings
        if isinstance(item, dict)
    ) if isinstance(findings, list) else ""
    ai_text = " ".join(
        str(analysis.get(key) or "")
        for key in ("summary_ru", "damaged_parts", "caveats_ru")
    ).lower() + " " + photo_notes.lower()
    combined = f"{auction_text} {ai_text}".lower()
    score = 0
    flags = []

    def add(flag, points):
        nonlocal score
        if flag not in flags:
            flags.append(flag)
            score += points

    for keyword, (label, points) in HIGH_RISK_AUCTION.items():
        if re.search(rf"\b{keyword}\b", auction_text):
            add(label, points)
    # Russian auction descriptions often use the reversed phrase order:
    # "Сработали подушки". Keep this check explicit and independent of word boundaries.
    if re.search(r"подушк\w*", combined, re.IGNORECASE) and re.search(
        r"(сработ\w*|раскрыл\w*)", combined, re.IGNORECASE
    ):
        add("Возможное срабатывание подушек безопасности", 35)

    for pattern, label, points in TEXT_FLAGS + SEVERITY_FLAGS:
        if re.search(pattern, combined, re.IGNORECASE):
            add(label, points)

    start_code = str(car.get("start_code") or "").lower()
    if "stationary" in start_code or "не запуска" in start_code:
        add("Автомобиль не запускается / Stationary", 20)

    confidence = str(analysis.get("confidence") or "").lower()
    status = analysis.get("status")
    images = analysis.get("images_analyzed", 0)
    try:
        images = int(images)
    except (TypeError, ValueError):
        images = 0
    if status == "insufficient_data":
        add("Gemini не смог надёжно оценить фотографии", 20)
    elif status == "detected" and confidence != "low":
        add("Gemini обнаружил видимые повреждения", 10)
    elif status == "detected":
        add("Низкая уверенность Gemini: результат требует ручной проверки", 0)

    if status == "detected":
        raw_high = analysis.get("repair_high_usd")
        try:
            repair_high = float(raw_high)
        except (TypeError, ValueError):
            repair_high = float("nan")
        if confidence != "low" and raw_high is not None and repair_high >= 0 and repair_high < float("inf"):
            anchors = ((0, 0), (2500, 0), (4000, 10), (6000, 18), (8000, 25), (12000, 30))
            repair_points = 0
            if repair_high >= anchors[-1][0]:
                repair_points = anchors[-1][1]
            else:
                for (left_cost, left_points), (right_cost, right_points) in zip(anchors, anchors[1:]):
                    if repair_high <= right_cost:
                        fraction = (repair_high - left_cost) / (right_cost - left_cost)
                        repair_points = round(left_points + (right_points - left_points) * fraction)
                        break
            if repair_points:
                add("Высокая верхняя оценка ремонта Gemini", repair_points)

        if isinstance(findings, list):
            warning = re.compile(
                r"(?:приборн\w*|панел\w*).{0,45}(?:ошибк\w*|предупрежден\w*|горит|сигнал\w*|индикатор\w*|ламп\w*)|"
                r"(?:ошибк\w*|предупрежден\w*|горит|сигнал\w*|индикатор\w*|ламп\w*).{0,45}(?:приборн\w*|панел\w*)|"
                r"warning light|check engine|malfunction|airbag warning|steering warning|engine warning",
                re.IGNORECASE,
            )
            if any(
                isinstance(item, dict) and warning.search(str(item.get("note_ru") or ""))
                for item in findings
            ):
                add("На фото замечен сигнал/ошибка приборной панели — требуется диагностика (не диагноз)", 10)

    elif status == "not_visible" and any(
        re.search(rf"\b{word}\b", auction_text) for word in ("flood", "water", "fire")
    ):
        add("Фото не подтверждают и не опровергают опасное аукционное повреждение", 10)

    parts = analysis.get("damaged_parts")
    if status == "detected" and confidence != "low" and isinstance(parts, list):
        unique_parts = {str(part).strip().casefold() for part in parts if str(part).strip()}
        if len(unique_parts) >= 4:
            add("Gemini выявил повреждения четырёх и более деталей", 10)
        elif len(unique_parts) >= 3:
            add("Gemini выявил повреждения нескольких деталей", 5)

    findings = analysis.get("photo_findings")
    if status == "detected" and confidence != "low" and isinstance(findings, list):
        severities = []
        for finding in findings:
            if isinstance(finding, dict):
                if finding.get("damage_visible") is False:
                    continue
                try:
                    severity = float(finding.get("severity"))
                except (TypeError, ValueError):
                    continue
                if 1 <= severity <= 3:
                    severities.append(severity)
        if severities and max(severities) >= 3:
            add("На фото есть признаки выраженного повреждения", 5)

    coverage_ratio = None
    try:
        raw_available = analysis.get("images_available")
        if raw_available is None:
            raw_available = car.get("image_count")
            if not raw_available:
                images_list = car.get("images")
                raw_available = len(images_list) if isinstance(images_list, (list, dict)) else 0
        available_images = int(raw_available)
        if available_images > 0:
            coverage_ratio = images / available_images
    except (TypeError, ValueError):
        available_images = 0
    if analysis and images == 0:
        add("Нет подтверждённого количества успешно проанализированных фото", 15)
    elif analysis and images < 2:
        add("Для оценки использовано менее двух фотографий", 10)
    if analysis and available_images > images:
        add(f"Проанализирована только часть фото ({images} из {available_images}); вывод предварительный", 0)

    score = min(score, 100)
    if score >= 70:
        level, label = "critical", "КРИТИЧЕСКИЙ РИСК"
    elif score >= 45:
        level, label = "high", "ВЫСОКИЙ РИСК"
    elif score >= 20:
        level, label = "moderate", "ТРЕБУЕТ ВНИМАНИЯ"
    elif analysis and status in {"not_visible", "detected"} and images >= 2 and (coverage_ratio is None or coverage_ratio >= 0.5) and str(analysis.get("confidence") or "").lower() != "low":
        level, label = "low", "НИЗКИЙ ВИДИМЫЙ РИСК"
    else:
        level, label = "unknown", "РИСК НЕ ОПРЕДЕЛЁН"

    if not analysis:
        add("AI-анализ фотографий ещё не выполнен", 0)
        if level == "unknown":
            label = "РИСК НЕ ОПРЕДЕЛЁН"

    return {
        "score": score,
        "level": level,
        "label": label,
        "flags": flags,
        "disclaimer": "Это эвристические баллы внимания, не вероятность и не процент риска; не диагноз и не рекомендация покупать.",
    }


def format_risk_assessment(car, analysis=None):
    result = assess_risk(car, analysis)
    if result["level"] == "unknown":
        lines = ["🚦 РИСК ЛОТА: НЕДОСТАТОЧНО ДАННЫХ"]
    else:
        lines = [f"🚦 РИСК ЛОТА: {result['label']} ({result['score']} баллов)"]
    lines.extend(f"• {flag}" for flag in result["flags"])
    lines.append(result["disclaimer"])
    return "\n".join(lines)
