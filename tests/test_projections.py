""" Check the stored precision and financial conclusions against the CSV baseline. """

import unittest
from decimal import Decimal, ROUND_HALF_UP, localcontext
from unittest.mock import MagicMock
from model_inputs import model_inputs
from generate_projections import generate_projections, verify_projections
from models import calculate_break_even_time, calculate_break_even_volume


class TestProjections(unittest.TestCase):
    """ Verify the complete projection series without MySQL. """

    def setUp(self):
        """ Generate the records from the original CSV files. """

        self.prices, self.scenarios = model_inputs()
        self.records = generate_projections(self.prices, self.scenarios)

    def test_baseline_inputs(self):
        """ Protect the original parameters behind the financial results. """

        self.assertEqual(len(self.prices), 2)
        self.assertEqual(len(self.scenarios), 3)
        rates = {"Low Access": "0.05", "Moderate Access": "0.25", "High Access": "0.75"}
        for row in self.scenarios:
            self.assertEqual(row["initial_storage_gb"], Decimal("500"))
            self.assertEqual(row["monthly_growth_rate"], Decimal("0.05"))
            self.assertEqual(row["projection_months"], 36)
            self.assertEqual(row["retrieval_rate"], Decimal(rates[row["scenario_name"]]))
            self.assertEqual(row["class_a_requests"], 100000)
            self.assertEqual(row["class_b_requests"], 1000000)

    def test_projection_coverage_and_reconciliation(self):
        """ Require each composite key once and all seven six-place values. """

        expected_keys = {
            (scenario["scenario_id"], storage_class, month)
            for scenario in self.scenarios
            for storage_class in ("Standard", "Infrequent Access")
            for month in range(37)
        }
        keys = [(r["scenario_id"], r["storage_class"], r["month_number"])
                for r in self.records]
        self.assertEqual(len(keys), 222)
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(set(keys), expected_keys)

        components = ("storage_cost", "retrieval_cost", "class_a_cost", "class_b_cost")
        values = components + ("storage_volume_gb", "retrieval_volume_gb", "total_monthly_cost")
        for record in self.records:
            for field in values:
                value = record[field]
                self.assertIsInstance(value, Decimal)
                self.assertTrue(value.is_finite())
                self.assertGreaterEqual(value, 0)
                self.assertEqual(value.as_tuple().exponent, -6)
            self.assertEqual(record["total_monthly_cost"], sum(record[k] for k in components))

    def test_monthly_components(self):
        """ Independently compound monthly storage and apply the original tariffs. """

        def rounded(value):
            return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

        rows = {
            (row["scenario_id"], row["month_number"], row["storage_class"]): row
            for row in self.records
        }
        with localcontext() as context:
            context.prec = 110
            for scenario in self.scenarios:
                volume = Decimal("500")
                for month in range(37):
                    retrieved = volume * scenario["retrieval_rate"]
                    expected = {
                        "Standard": (rounded((volume - 10) * Decimal("0.015")), 0, 0, 0),
                        "Infrequent Access": (
                            rounded(volume / 100), rounded(retrieved / 100),
                            Decimal("9"), Decimal("0.90")
                        )
                    }
                    for storage_class, costs in expected.items():
                        row = rows[scenario["scenario_id"], month, storage_class]
                        self.assertEqual(row["storage_volume_gb"], rounded(volume))
                        self.assertEqual(row["retrieval_volume_gb"], rounded(retrieved))
                        self.assertEqual(
                            (row["storage_cost"], row["retrieval_cost"],
                             row["class_a_cost"], row["class_b_cost"]), costs
                        )
                    volume *= Decimal("1.05")

    def test_round_half_up_before_total(self):
        """ Two half-microdollar charges must each round upward. """

        scenario = dict(self.scenarios[0], initial_storage_gb=Decimal("0.0001"),
                        retrieval_rate=Decimal("1"), class_a_requests=0, class_b_requests=0)
        pricing = dict(next(p for p in self.prices if p["storage_class"] == "Infrequent Access"),
                       storage_rate_per_gb_month=Decimal("0.005"),
                       retrieval_rate_per_gb=Decimal("0.005"))
        baseline = generate_projections([pricing], [scenario])[0]
        self.assertEqual(baseline["total_monthly_cost"], Decimal("0.000002"))

    def test_month_36_and_cumulative_costs(self):
        """ Compare fixed reference totals and Standard minus IA savings as in SQL 07. """

        # IA month 36, monthly savings, IA months 1-36, cumulative savings
        expected = {
            "Low Access": ("40.307035", "2.981586", "884.697733", "-135.386693"),
            "Moderate Access": ("46.098851", "-2.810230", "985.325868", "-236.014828"),
            "High Access": ("60.578392", "-17.289771", "1236.896220", "-487.585180")
        }
        for scenario in self.scenarios:
            name = scenario["scenario_name"]
            monthly, savings, cumulative, total_savings = map(Decimal, expected[name])
            costs = {"Standard": {}, "Infrequent Access": {}}
            for row in self.records:
                if row["scenario_id"] == scenario["scenario_id"]:
                    costs[row["storage_class"]][row["month_number"]] = row["total_monthly_cost"]
                    if row["month_number"] == 36:
                        self.assertEqual(row["storage_volume_gb"], Decimal("2895.908068"))

            standard, ia = costs["Standard"], costs["Infrequent Access"]
            self.assertEqual(standard[36], Decimal("43.288621"))
            self.assertEqual(ia[36], monthly)
            self.assertEqual(standard[36] - ia[36], savings)

            # Month zero has an illustrative cost but is never billed
            self.assertGreater(standard[0], 0)
            self.assertGreater(ia[0], 0)
            billed = range(1, 37)
            standard_total = sum(standard[m] for m in billed)
            ia_total = sum(ia[m] for m in billed)
            self.assertEqual(standard_total, Decimal("749.311040"))
            self.assertEqual(ia_total, cumulative)
            self.assertEqual(standard_total - ia_total, total_savings)
            self.assertLess(standard_total, ia_total)
            first = next((m for m in billed if ia[m] < standard[m]), None)
            self.assertEqual(first, 31 if name == "Low Access" else None)

    def test_break_even_regression(self):
        """ Compare to post-allowance intersections and high-precision base-10 logs. """

        prices = {p["storage_class"]: p for p in self.prices}
        expected = {
            "Low Access": ("2233.333333333333333333333333", "30.675084697223295851670236", 31),
            "Moderate Access": ("4020", "42.722321571871463320733289", 43)
        }
        for scenario in self.scenarios:
            volume = calculate_break_even_volume(
                scenario, prices["Standard"], prices["Infrequent Access"]
            )
            time, month = calculate_break_even_time(
                volume, scenario["initial_storage_gb"], scenario["monthly_growth_rate"]
            )
            if scenario["scenario_name"] == "High Access":
                self.assertEqual((volume, time, month), (None, None, None))
            else:
                target, months, first = expected[scenario["scenario_name"]]
                self.assertAlmostEqual(volume, Decimal(target), places=22)
                self.assertAlmostEqual(time, Decimal(months), places=22)
                self.assertEqual(month, first)

    def test_invalid_batches(self):
        """ Reject duplicate input keys and empty or fractional horizons. """

        for horizon in (0, -1, Decimal("1.5")):
            with self.assertRaises(ValueError):
                generate_projections(self.prices, [dict(self.scenarios[0], projection_months=horizon)])
        with self.assertRaises(ValueError):
            generate_projections(self.prices * 2, self.scenarios)
        with self.assertRaises(ValueError):
            generate_projections(self.prices, self.scenarios * 2)

    def test_projection_column_overflow(self):
        """ Reject a series that would exceed MySQL precision before saving. """

        scenario = dict(self.scenarios[0], initial_storage_gb=Decimal("99999999"),
                        monthly_growth_rate=Decimal("9"), projection_months=5)
        with self.assertRaisesRegex(ValueError, "storage_volume_gb"):
            generate_projections(self.prices, [scenario])

    def test_inconsistent_stored_records(self):
        """ Detect every form of mismatch without relying on database constraints. """

        first, *rest = self.records
        cases = {
            "Missing": rest,
            "Duplicate": [first] + self.records,
            "Unexpected": [dict(first, month_number=37)] + rest,
            "Stale": [dict(first, retrieval_volume_gb=Decimal("25.000001"))] + rest
        }
        for problem, rows in cases.items():
            with self.subTest(problem=problem):
                connection = MagicMock()
                cursor = connection.cursor.return_value.__enter__.return_value
                cursor.fetchall.return_value = rows
                with self.assertRaisesRegex(ValueError, problem):
                    verify_projections(connection, self.records)
