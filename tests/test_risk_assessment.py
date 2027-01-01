import unittest

from risk_assessment import assess_risk, format_risk_assessment


class RiskAssessmentTests(unittest.TestCase):
    def test_flood_is_high_risk_even_when_photos_look_clear(self):
        result = assess_risk(
            {"primary_damage": "Water"},
            {"status": "not_visible", "images_analyzed": 5},
        )
        self.assertIn(result["level"], {"high", "critical"})
        self.assertTrue(any("затопление" in flag.lower() for flag in result["flags"]))

    def test_airbag_and_structural_flags_raise_risk(self):
        result = assess_risk(
            {"primary_damage": "Front End"},
            {"status": "detected", "images_analyzed": 5,
             "summary_ru": "Сработали подушки, возможны повреждения лонжерона"},
        )
        self.assertGreaterEqual(result["score"], 70)
        self.assertEqual(result["level"], "critical")

    def test_high_repair_estimate_raises_risk_separately_from_condition_rating(self):
        car = {"primary_damage": "Front End"}
        low = assess_risk(car, {
            "status": "detected", "images_analyzed": 5,
            "summary_ru": "Указан значительный масштаб повреждений",
            "repair_high_usd": 700,
        })
        high = assess_risk(car, {
            "status": "detected", "images_analyzed": 5,
            "summary_ru": "Указан значительный масштаб повреждений",
            "repair_high_usd": 7000,
        })
        self.assertEqual(low["score"], 22)
        self.assertEqual(high["score"], 44)
        self.assertEqual(high["level"], "moderate")
        self.assertTrue(any("ремонт" in flag.lower() for flag in high["flags"]))

    def test_not_visible_is_not_claimed_as_car_is_undamaged(self):
        result = assess_risk(
            {"primary_damage": "Front End"},
            {"status": "not_visible", "images_analyzed": 5},
        )
        self.assertEqual(result["level"], "low")
        self.assertIn("не рекомендация покупать", result["disclaimer"])

    def test_insufficient_data_is_a_warning(self):
        result = assess_risk({}, {"status": "insufficient_data", "images_analyzed": 1})
        self.assertEqual(result["level"], "moderate")

    def test_detected_low_repair_damage_is_low_visible_risk_not_unknown(self):
        result = assess_risk(
            {"primary_damage": "Front End"},
            {
                "status": "detected", "images_analyzed": 5,
                "repair_high_usd": 2500,
                "damaged_parts": ["капот", "передний бампер"],
                "photo_findings": [{"severity": 2}],
            },
        )
        self.assertEqual(result["score"], 10)
        self.assertEqual(result["level"], "low")
        self.assertEqual(result["label"], "НИЗКИЙ ВИДИМЫЙ РИСК")

    def test_multiple_damaged_parts_and_severe_photo_finding_raise_risk(self):
        result = assess_risk(
            {"primary_damage": "Rear End"},
            {
                "status": "detected", "images_analyzed": 5,
                "repair_high_usd": 5500,
                "damaged_parts": ["передний бампер", "переднее правое крыло", "задний бампер", "заднее правое крыло"],
                "photo_findings": [{"severity": 3}, {"severity": 2}],
            },
        )
        self.assertEqual(result["score"], 41)
        self.assertEqual(result["level"], "moderate")

    def test_no_analysis_is_unknown(self):
        result = assess_risk({"primary_damage": "Front End"})
        self.assertEqual(result["level"], "unknown")

    def test_unknown_risk_does_not_show_a_numeric_score(self):
        message = format_risk_assessment({"primary_damage": "Front End"})
        self.assertIn("РИСК ЛОТА: НЕДОСТАТОЧНО ДАННЫХ", message)
        self.assertNotIn("/100", message)

    def test_risk_format_labels_score_as_points_not_percent(self):
        message = format_risk_assessment({}, {"status": "detected", "images_analyzed": 5, "confidence": "high"})
        self.assertIn("баллов", message)
        self.assertNotIn("/100", message)
        self.assertIn("не вероятность", message)

    def test_false_photo_finding_severity_is_ignored(self):
        car = {"primary_damage": "Front End"}
        visible_only = assess_risk(car, {"status": "detected", "images_analyzed": 5,
            "photo_findings": [{"damage_visible": True, "severity": 1}]})
        with_unrelated = assess_risk(car, {"status": "detected", "images_analyzed": 5,
            "photo_findings": [{"damage_visible": True, "severity": 1},
                               {"damage_visible": False, "severity": 3}]})
        self.assertEqual(visible_only["score"], with_unrelated["score"])

    def test_dashboard_warning_in_photo_note_is_a_separate_caution(self):
        analysis = {"status": "detected", "images_analyzed": 5, "images_available": 17,
            "photo_findings": [{"damage_visible": True, "severity": 1,
                                "note_ru": "На приборной панели горит ошибка рулевого управления."}]}
        result = assess_risk({}, analysis)
        self.assertTrue(any("приборной панели" in flag.lower() for flag in result["flags"]))
        self.assertIn("не диагноз", result["disclaimer"])


    def test_low_confidence_gemini_does_not_add_unverified_damage_risk_points(self):
        result = assess_risk({}, {
            "status": "detected", "confidence": "low", "images_analyzed": 5,
            "repair_high_usd": 12000, "damaged_parts": ["a", "b", "c", "d"],
            "photo_findings": [{"damage_visible": True, "severity": 3}]
        })
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["level"], "unknown")
        self.assertTrue(any("низкая уверенность" in flag.lower() for flag in result["flags"]))







if __name__ == "__main__":
    unittest.main()
