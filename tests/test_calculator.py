import unittest
from calculator import calculate_max_bid, calculate_total

class VehicleCalculatorTests(unittest.TestCase):
    def test_total_has_no_implicit_customs_discount(self):
        result = calculate_total(5000, 800, 300, 1200, 400, 300, 5000, 2500, 500, 5)
        self.assertEqual(result["expenses"]["Таможня (введённая оценка)"], 5000)
        self.assertEqual(result["expenses"]["Комиссия аукциона, %"], 250)
        self.assertEqual(result["total"], 16250)

    def test_max_bid_with_percentage_fee(self):
        result = calculate_max_bid(15000, 800, 5, 300, 1200, 400, 300, 3000, 2500, 500)
        self.assertTrue(result["feasible"])
        self.assertEqual(result["fixed_total"], 9000)
        self.assertEqual(result["max_bid"], 5714.29)
        self.assertLessEqual(result["total_at_max_bid"], 15000)

    def test_budget_below_fixed_costs(self):
        result = calculate_max_bid(1000, 800, 5, 300, 1200, 400, 300, 3000, 2500, 500)
        self.assertFalse(result["feasible"])
        self.assertEqual(result["max_bid"], 0)

    def test_reject_invalid_values(self):
        for bad in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                calculate_total(bad, 0, 0, 0, 0, 0, 0)
        with self.assertRaises(ValueError):
            calculate_max_bid(10000, 0, 101, 0, 0, 0, 0, 0)

if __name__ == "__main__":
    unittest.main()
