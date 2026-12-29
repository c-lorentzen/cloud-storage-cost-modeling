# Honors Independent Study Project - College Algebra
# Program description: Verify the algebraic models using unit tests.

import sys
import unittest
from pathlib import Path
from decimal import Decimal

# Allow imports from the src directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from models import (
    calculate_storage_volume,
    calculate_standard_storage_cost,
    calculate_operation_cost,
    calculate_infrequent_access_cost,
    calculate_monthly_projection,
    calculate_break_even_volume,
    calculate_break_even_time
)


class TestModels(unittest.TestCase):
    """ Verify the mathematical functions implemented in models.py. """

    def setUp(self):
        """ Define common parameters for the mathematical tests. """

        self.scenario = {
            "initial_storage_gb": Decimal("500"),
            "monthly_growth_rate": Decimal("0.05"),
            "projection_months": 36,
            "retrieval_rate": Decimal("0.05"),
            "class_a_requests": 100000,
            "class_b_requests": 1000000
        }

        self.standard_pricing = {
            "storage_class": "Standard",
            "storage_rate_per_gb_month": Decimal("0.015"),
            "retrieval_rate_per_gb": Decimal("0.00"),
            "free_storage_gb_month": 10,
            "class_a_rate_per_million": Decimal("4.50"),
            "class_b_rate_per_million": Decimal("0.36"),
            "free_class_a_requests": 1000000,
            "free_class_b_requests": 10000000
        }

        self.infrequent_pricing = {
            "storage_class": "Infrequent Access",
            "storage_rate_per_gb_month": Decimal("0.010"),
            "retrieval_rate_per_gb": Decimal("0.010"),
            "free_storage_gb_month": 0,
            "class_a_rate_per_million": Decimal("9.00"),
            "class_b_rate_per_million": Decimal("0.90"),
            "free_class_a_requests": 0,
            "free_class_b_requests": 0
        }


    def test_exponential_growth(self):
        """ Verify initial and projected storage volumes. """

        expected_values = {
            0: Decimal("500"),
            1: Decimal("525"),
            2: Decimal("551.25"),
            36: Decimal("2895.908068")
        }

        for month, expected in expected_values.items():

            result = calculate_storage_volume(
                self.scenario["initial_storage_gb"],
                self.scenario["monthly_growth_rate"],
                month
            )

            self.assertAlmostEqual(result, expected, places=6)


    def test_standard_storage_cost(self):
        """ Verify the piecewise function and its boundary. """

        expected_values = {
            0: Decimal("0"),
            5: Decimal("0"),
            10: Decimal("0"),
            11: Decimal("0.015"),
            500: Decimal("7.35")
        }

        for volume, expected in expected_values.items():

            result = calculate_standard_storage_cost(
                Decimal(volume),
                Decimal("0.015"),
                10
            )

            self.assertEqual(result, expected)


    def test_invalid_storage_volume(self):
        """ Verify that negative storage volumes are rejected. """

        with self.assertRaises(ValueError):

            calculate_standard_storage_cost(
                Decimal("-1"),
                Decimal("0.015"),
                10
            )


    def test_operation_cost(self):
        """ Verify operation allowances and billing rounding. """

        rate = Decimal("9.00")

        # Verify requests within the free allowance
        self.assertEqual(
            calculate_operation_cost(100000, 1000000, rate),
            Decimal("0")
        )

        # Verify rounding to one million requests
        self.assertEqual(
            calculate_operation_cost(100000, 0, rate),
            Decimal("9.00")
        )

        # Verify the exact billing boundary
        self.assertEqual(
            calculate_operation_cost(1000000, 0, rate),
            Decimal("9.00")
        )

        # Verify rounding to two million requests
        self.assertEqual(
            calculate_operation_cost(1000001, 0, rate),
            Decimal("18.00")
        )


    def test_infrequent_access_cost(self):
        """ Verify monthly costs under all retrieval scenarios. """

        expected_values = {
            Decimal("0.05"): Decimal("15.15"),
            Decimal("0.25"): Decimal("16.15"),
            Decimal("0.75"): Decimal("18.65")
        }

        for retrieval_rate, expected in expected_values.items():

            costs = calculate_infrequent_access_cost(
                Decimal("500"),
                retrieval_rate,
                100000,
                1000000,
                self.infrequent_pricing
            )

            self.assertEqual(
                costs["total_monthly_cost"],
                expected
            )


    def test_composite_functions(self):
        """ Verify the integration of growth and cost functions. """

        # Calculate both storage alternatives for month 1
        standard = calculate_monthly_projection(
            1,
            self.scenario,
            self.standard_pricing
        )

        infrequent = calculate_monthly_projection(
            1,
            self.scenario,
            self.infrequent_pricing
        )

        self.assertEqual(
            standard["storage_volume_gb"],
            Decimal("525")
        )

        self.assertEqual(
            standard["total_monthly_cost"],
            Decimal("7.725")
        )

        self.assertEqual(
            infrequent["total_monthly_cost"],
            Decimal("15.4125")
        )


    def test_break_even_volume(self):
        """ Verify valid and invalid break-even points. """

        expected_values = {
            Decimal("0.05"): Decimal("2233.333333"),
            Decimal("0.25"): Decimal("4020"),
            Decimal("0.50"): None,
            Decimal("0.75"): None
        }

        for retrieval_rate, expected in expected_values.items():

            self.scenario["retrieval_rate"] = retrieval_rate

            result = calculate_break_even_volume(
                self.scenario,
                self.standard_pricing,
                self.infrequent_pricing
            )

            if expected is None:
                self.assertIsNone(result)

            else:
                self.assertAlmostEqual(
                    result,
                    expected,
                    places=6
                )


    def test_break_even_time(self):
        """ Verify logarithmic solutions and first cheaper months. """

        expected_values = {
            Decimal("0.05"): (Decimal("30.6751"), 31),
            Decimal("0.25"): (Decimal("42.7223"), 43),
            Decimal("0.75"): (None, None)
        }

        for retrieval_rate, expected in expected_values.items():

            self.scenario["retrieval_rate"] = retrieval_rate

            break_even_volume = calculate_break_even_volume(
                self.scenario,
                self.standard_pricing,
                self.infrequent_pricing
            )

            time, month = calculate_break_even_time(
                break_even_volume,
                self.scenario["initial_storage_gb"],
                self.scenario["monthly_growth_rate"]
            )

            if expected[0] is None:
                self.assertIsNone(time)

            else:
                self.assertAlmostEqual(
                    time,
                    expected[0],
                    places=4
                )

            self.assertEqual(month, expected[1])


    def test_exact_break_even_month(self):
        """ Verify that equal costs do not count as savings. """

        # Define a theoretical crossover at exactly month 2
        time, month = calculate_break_even_time(
            Decimal("605"),
            Decimal("500"),
            Decimal("0.10")
        )

        self.assertAlmostEqual(time, Decimal("2"), places=6)

        # Month 3 must be the first strictly cheaper month
        self.assertEqual(month, 3)


    def test_storage_and_operation_boundaries(self):
        """ Check fractional GB and whole requests on both sides of each boundary. """

        for volume, expected in (("9.999", "0"), ("10", "0"), ("10.001", "0.000015")):
            cost = calculate_standard_storage_cost(Decimal(volume), Decimal("0.015"), 10)
            self.assertEqual(cost, Decimal(expected))

        rate = Decimal("4.50")
        for extra, units in ((-1, 0), (0, 0), (1, 1), (999999, 1), (1000000, 1), (1000001, 2)):
            cost = calculate_operation_cost(1000000 + extra, 1000000, rate)
            self.assertEqual(cost, units * rate)

    def test_slope_threshold_and_absent_intersections(self):
        """ Check equal slopes, near-parallel slopes and the Standard segment boundary. """

        for rate, expected in (("0", 2010), ("0.499999", 1005000000),
                               ("0.50", None), ("0.500001", None), ("1", None)):
            scenario = dict(self.scenario, retrieval_rate=Decimal(rate))
            volume = calculate_break_even_volume(
                scenario, self.standard_pricing, self.infrequent_pricing
            )
            self.assertEqual(volume, expected)

        # With no operations, the intersection can be at or below the allowance
        scenario = dict(self.scenario, class_a_requests=0, class_b_requests=0,
                        retrieval_rate=Decimal("1"))
        for rate in ("0", "0.01"):
            pricing = dict(self.infrequent_pricing, storage_rate_per_gb_month=Decimal("0"),
                           retrieval_rate_per_gb=Decimal("0"))
            standard = dict(self.standard_pricing, retrieval_rate_per_gb=Decimal(rate))
            self.assertIsNone(calculate_break_even_volume(scenario, standard, pricing))

    def test_unsupported_pricing(self):
        """ Reject reversed classes and a second free storage segment. """

        with self.assertRaises(ValueError):
            calculate_break_even_volume(self.scenario, self.infrequent_pricing, self.standard_pricing)
        pricing = dict(self.infrequent_pricing, free_storage_gb_month=1)
        with self.assertRaises(ValueError):
            calculate_break_even_volume(self.scenario, self.standard_pricing, pricing)
        with self.assertRaises(ValueError):
            calculate_monthly_projection(0, self.scenario, pricing)

    def test_invalid_prices_and_allowances(self):
        """ Reject invalid rates even when a free allowance covers the usage. """

        for pricing in (self.standard_pricing, self.infrequent_pricing):
            for field in pricing.keys() - {"storage_class"}:
                for invalid in (-1, Decimal("NaN"), Decimal("Infinity")):
                    with self.subTest(field=field, value=invalid):
                        bad = dict(pricing, **{field: invalid})
                        with self.assertRaises(ValueError):
                            calculate_monthly_projection(0, self.scenario, bad)

    def test_invalid_scenario_inputs(self):
        """ Check both storage classes and the crossover solver. """

        for field in ("retrieval_rate", "class_a_requests", "class_b_requests"):
            invalid = [-1, Decimal("sNaN"), Decimal("Infinity")]
            invalid.append(Decimal("1.01") if field == "retrieval_rate" else Decimal("0.5"))
            for value in invalid:
                scenario = dict(self.scenario, **{field: value})
                with self.assertRaises(ValueError):
                    calculate_break_even_volume(scenario, self.standard_pricing, self.infrequent_pricing)
                for pricing in (self.standard_pricing, self.infrequent_pricing):
                    with self.assertRaises(ValueError):
                        calculate_monthly_projection(1, scenario, pricing)

    def test_invalid_domains(self):
        """ Reject non-finite values, invalid growth and undefined logarithms. """

        for value in (-1, 0, Decimal("NaN"), Decimal("-Infinity"), Decimal("Infinity")):
            with self.assertRaises(ValueError):
                calculate_storage_volume(value, Decimal("0.05"), 1)
            with self.assertRaises(ValueError):
                calculate_storage_volume(500, value, 1)
            with self.assertRaises(ValueError):
                calculate_break_even_time(value, 500, Decimal("0.05"))
            with self.assertRaises(ValueError):
                calculate_break_even_time(600, value, Decimal("0.05"))
            with self.assertRaises(ValueError):
                calculate_break_even_time(600, 500, value)
            if value != 0:
                with self.assertRaises(ValueError):
                    calculate_standard_storage_cost(value, Decimal("0.015"), 10)
                with self.assertRaises(ValueError):
                    calculate_infrequent_access_cost(value, 0, 0, 0, self.infrequent_pricing)

        with self.assertRaises(ValueError):
            calculate_break_even_time(600, 500, Decimal("1e-50"))

    def test_discrete_and_continuous_time(self):
        """ Allow fractional graph samples while restricting monthly projections. """

        self.assertEqual(calculate_storage_volume(500, Decimal("0.21"), Decimal("0.5")), 550)
        for month in (-1, 37, True, Decimal("0.5"), Decimal("NaN")):
            with self.assertRaises(ValueError):
                calculate_monthly_projection(month, self.scenario, self.standard_pricing)
        for month in (-1, Decimal("Infinity"), Decimal("NaN")):
            with self.assertRaises(ValueError):
                calculate_storage_volume(500, Decimal("0.05"), month)

        # Equality at the baseline is not a saving, a prior crossover is
        self.assertEqual(calculate_break_even_time(500, 500, Decimal("0.05")), (0, 1))
        self.assertEqual(calculate_break_even_time(400, 500, Decimal("0.05"))[1], 0)


if __name__ == "__main__":
    unittest.main()