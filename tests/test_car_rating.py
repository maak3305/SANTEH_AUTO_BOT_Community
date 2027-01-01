import unittest

from car_rating import format_car_rating, rate_car, sort_cars_by_rating


class CarRatingTests(unittest.TestCase):
    def test_worker_example_score_matches(self):
        car = {
            "year": 2017,
            "_mileage_km": 213724,
            "start_code": "Run and Drive",
            "primary_damage": "Left side",
        }
        result = rate_car(car)
        self.assertEqual(result["score"], 59)
        self.assertEqual(result["known_fields"], 4)
        self.assertEqual(result["coverage_percent"], 67)

    def test_gemini_absence_does_not_reduce_score_or_coverage(self):
        car = {"year": 2017, "_mileage_km": 213724, "start_code": "Run and Drive", "primary_damage": "Left side"}
        self.assertEqual(rate_car(car)["score"], 59)
        self.assertEqual(rate_car(car, {"status": "not_visible"})["score"], 68)
        self.assertEqual(rate_car(car)["coverage_percent"], 67)

    def test_detected_repair_range_is_included_only_when_valid(self):
        car = {"year": 2020, "_mileage_km": 80000, "start_code": "Run and Drive", "primary_damage": "Minor dents"}
        no_range = rate_car(car, {"status": "detected"})
        with_range = rate_car(car, {"status": "detected", "repair_high_usd": 2000})
        self.assertEqual(no_range["known_fields"], 4)
        self.assertEqual(with_range["known_fields"], 5)
        self.assertEqual(with_range["score"], 93)

    def test_repair_estimate_changes_rating_more_than_year_and_mileage_advantage(self):
        first = {
            "year": 2016, "_mileage_km": 217121, "start_code": "Run and Drive",
            "primary_damage": "Left side",
        }
        second = {
            "year": 2018, "_mileage_km": 123098, "start_code": "Run and Drive",
            "primary_damage": "Front end",
        }
        first_score = rate_car(first, {"status": "detected", "repair_high_usd": 700})["score"]
        second_score = rate_car(second, {"status": "detected", "repair_high_usd": 7000})["score"]
        self.assertEqual(first_score, 74)
        self.assertEqual(second_score, 53)
        self.assertGreaterEqual(first_score - second_score, 10)

    def test_damage_extent_and_repair_cost_distinguish_bmw_from_mercedes(self):
        bmw = {
            "year": 2018, "_mileage_km": 175387, "start_code": "Run / Drive",
            "primary_damage": "Front end",
        }
        bmw_analysis = {
            "status": "detected", "repair_high_usd": 2500,
            "damaged_parts": ["капот", "передний бампер"],
            "photo_findings": [{"severity": 2}],
        }
        mercedes = {
            "year": 2018, "_mileage_km": 92901, "start_code": "Run / Drive",
            "primary_damage": "Rear end",
        }
        mercedes_analysis = {
            "status": "detected", "repair_high_usd": 5500,
            "damaged_parts": ["передний бампер", "переднее правое крыло", "задний бампер", "заднее правое крыло"],
            "photo_findings": [{"severity": 3}, {"severity": 2}],
        }
        bmw_rating = rate_car(bmw, bmw_analysis)
        mercedes_rating = rate_car(mercedes, mercedes_analysis)
        self.assertEqual(bmw_rating["score"], 74)
        self.assertEqual(mercedes_rating["score"], 59)
        self.assertEqual(bmw_rating["coverage_percent"], 100)
        self.assertEqual(mercedes_rating["coverage_percent"], 100)
        self.assertEqual(bmw_rating["known_fields"], 6)
        self.assertEqual(mercedes_rating["known_fields"], 6)

    def test_missing_data_is_not_falsely_scored(self):
        result = rate_car({"title": "BMW 330i"})
        self.assertIsNone(result["score"])
        self.assertEqual(result["coverage_percent"], 0)
        self.assertEqual(result["label"], "недостаточно данных")

    def test_mileage_is_converted_from_miles_when_km_missing(self):
        result = rate_car({"odometer": 50000})
        self.assertEqual(result["known_fields"], 1)
        self.assertEqual(result["coverage_percent"], 17)

    def test_mileage_falls_back_when_odometer_is_explicitly_null(self):
        result = rate_car({"odometer": None, "mileage": 50000})
        self.assertEqual(result["known_fields"], 1)
        self.assertEqual(result["coverage_percent"], 17)

    def test_damage_cache_identity_ignores_punctuation_like_worker(self):
        plain = {"year": 2017}
        matched = {"year": 2017, "lot": "1-123"}
        ordered = sort_cars_by_rating(
            [plain, matched],
            {"1_123": {"status": "not_visible"}},
        )
        self.assertIs(ordered[0], matched)

    def test_stationary_does_not_receive_start_points(self):
        result = rate_car({"start_code": "Stationary"})
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["known_fields"], 1)

    def test_formatter_uses_same_label_and_coverage(self):
        text = format_car_rating(rate_car({"year": 2020}))
        self.assertIn("100/100", text)
        self.assertIn("1/6 (17%)", text)

    def test_sort_places_highest_rating_first(self):
        low = {"year": 2014, "odometer": 150000}
        high = {"year": 2022, "_mileage_km": 40000, "start_code": "Run and Drive", "primary_damage": "Minor dents"}
        ordered = sort_cars_by_rating([low, high])
        self.assertIs(ordered[0], high)
        self.assertIs(ordered[-1], low)

    def test_false_photo_findings_do_not_reduce_damage_scope_score(self):
        car = {"year": 2018, "_mileage_km": 90000, "start_code": "Run and Drive", "primary_damage": "Front end"}
        clean = {"status": "detected", "repair_high_usd": 2000, "damaged_parts": ["bumper"],
                 "photo_findings": [{"damage_visible": True, "severity": 1}]}
        unrelated = {"status": "detected", "repair_high_usd": 2000, "damaged_parts": ["bumper"],
                     "photo_findings": [{"damage_visible": True, "severity": 1},
                                        {"damage_visible": False, "severity": 3}]}
        self.assertEqual(rate_car(car, clean)["score"], rate_car(car, unrelated)["score"])

    def test_low_confidence_ai_does_not_count_as_confirmed_rating_coverage(self):
        car = {"year": 2018, "_mileage_km": 90000, "start_code": "Run and Drive", "primary_damage": "Front end"}
        analysis = {"status": "detected", "confidence": "low", "repair_high_usd": 1200,
                    "damaged_parts": ["bumper"]}
        result = rate_car(car, analysis)
        self.assertEqual(result["known_fields"], 4)
        self.assertEqual(result["coverage_percent"], 67)

    def test_not_visible_partial_coverage_does_not_award_clean_scope_points(self):
        car = {"year": 2018, "_mileage_km": 90000, "start_code": "Run and Drive",
               "primary_damage": "Front end", "image_count": 17}
        result = rate_car(car, {"status": "not_visible", "images_analyzed": 5})
        self.assertEqual(result["known_fields"], 4)

    def test_repair_score_is_smooth_around_old_threshold(self):
        car = {"year": 2018, "_mileage_km": 90000, "start_code": "Run and Drive", "primary_damage": "Front end"}
        lower = rate_car(car, {"status": "detected", "repair_high_usd": 2490})["score"]
        upper = rate_car(car, {"status": "detected", "repair_high_usd": 2510})["score"]
        self.assertLessEqual(abs(lower - upper), 1)


if __name__ == "__main__":
    unittest.main()
