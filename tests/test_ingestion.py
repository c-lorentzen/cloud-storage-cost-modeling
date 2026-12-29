""" Exercise both CSV readers with temporary copies of the baseline inputs. """

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from model_inputs import PROJECT_ROOT
import load_pricing
import load_scenarios


class TestIngestion(unittest.TestCase):
    """ Confirm bad input is rejected before attempting persistence. """

    def setUp(self):
        """ Redirect both loaders to temporary files. """

        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.sources = {}
        for module, attribute, reader in (
            (load_pricing, "PRICING_FILE", load_pricing.read_pricing_data),
            (load_scenarios, "SCENARIOS_FILE", load_scenarios.read_scenarios)
        ):
            original = getattr(module, attribute)
            self.assertEqual(original.parent, PROJECT_ROOT / "data")
            path = Path(directory.name) / original.name
            self.enterContext(patch.object(module, attribute, path))
            with original.open(encoding="utf-8-sig", newline="") as file:
                self.sources[reader] = (path, list(csv.reader(file)))

    def assert_invalid(self, reader, rows, message):
        """ Check that the error identifies the offending field or record. """

        path, _ = self.sources[reader]
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows(rows)
        with self.assertRaisesRegex(ValueError, message):
            reader()

    def test_structure_and_names(self):
        """ Reject missing columns, malformed rows and invalid record sets. """

        for reader, (_, rows) in self.sources.items():
            with self.subTest(reader=reader.__name__):
                self.assert_invalid(reader, [rows[0][:-1]] + rows[1:], rows[0][-1])
                self.assert_invalid(reader, [rows[0], rows[1][:-1]], "line 2")
                self.assert_invalid(reader, [rows[0], rows[1] + ["extra"]], "line 2")
                self.assert_invalid(reader, rows + [rows[1]], "duplicate")
                self.assert_invalid(reader, rows[:-1], "missing.*" + rows[-1][0])
                self.assert_invalid(reader, [rows[0], ["Unknown"] + rows[1][1:]], "unexpected")

    def test_invalid_numeric_fields(self):
        """ Reject invalid syntax, domains and values that MySQL would round or clip. """

        for reader, (_, rows) in self.sources.items():
            for index, field in enumerate(rows[0][1:], start=1):
                invalid = ["", "invalid", "-1", "NaN", "Infinity", "-Infinity",
                           "0.0000001", "4294967296"]
                if field in ("initial_storage_gb", "monthly_growth_rate", "projection_months"):
                    invalid.append("0")
                if field == "retrieval_rate":
                    invalid.append("1.01")
                for value in invalid:
                    with self.subTest(field=field, value=value):
                        changed = rows[1].copy()
                        changed[index] = value
                        self.assert_invalid(reader, [rows[0], changed] + rows[2:], field)

    def test_unsupported_infrequent_allowance(self):
        """ Reject an allowance that the linear storage model cannot apply. """

        reader = load_pricing.read_pricing_data
        _, rows = self.sources[reader]
        row = next(row for row in rows if row[0] == "Infrequent Access")
        row[rows[0].index("free_storage_gb_month")] = "1"
        self.assert_invalid(reader, rows, "free_storage_gb_month")
