""" Mock connector interactions only. These tests never connect to MySQL. """

import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch
from model_inputs import model_inputs
import generate_projections
import load_pricing
import load_scenarios


class TestDatabaseTransactions(unittest.TestCase):
    """ Exercise transaction boundaries and cleanup with mock connections. """

    def setUp(self):
        """ Use real input rows and mock all database entry points. """

        self.prices, self.scenarios = model_inputs()
        self.records = generate_projections.generate_projections(self.prices, self.scenarios)
        self.loaders = (
            (load_pricing, load_pricing.load_pricing_data, self.prices),
            (load_scenarios, load_scenarios.load_scenarios, load_scenarios.read_scenarios())
        )
        self.enterContext(patch("builtins.print"))

    def mock_connection(self, module):
        """ Return the mock connection and its context-managed cursor. """

        connect = self.enterContext(patch.object(module, "get_connection"))
        connection = connect.return_value
        cursor = connection.cursor.return_value
        cursor.__enter__.return_value = cursor
        return connection, cursor

    def assert_closed(self, connection, cursor, count=1):
        """ Each cursor context must exit and its connection must close. """

        self.assertEqual(cursor.__enter__.call_count, count)
        self.assertEqual(cursor.__exit__.call_count, count)
        connection.close.assert_called_once_with()

    def test_loader_commits_and_parameters(self):
        """ Verify each upsert binds the original record separately. """

        for module, loader, records in self.loaders:
            connection, cursor = self.mock_connection(module)
            loader(records)
            self.assertEqual(cursor.execute.call_count, len(records))
            for call, record in zip(cursor.execute.call_args_list, records):
                query, parameters = call.args
                self.assertIn("ON DUPLICATE KEY UPDATE", query)
                self.assertEqual(parameters, record)
                for field in record:
                    self.assertIn(f"%({field})s", query)
            connection.commit.assert_called_once_with()
            connection.rollback.assert_not_called()
            self.assert_closed(connection, cursor)

    def test_loader_rollbacks(self):
        """ Fail after one successful upsert and propagate the error. """

        for module, loader, records in self.loaders:
            connection, cursor = self.mock_connection(module)
            cursor.execute.side_effect = [None, RuntimeError("Second row failed")]
            with self.assertRaisesRegex(RuntimeError, "Second row"):
                loader(records)
            connection.rollback.assert_called_once_with()
            connection.commit.assert_not_called()
            self.assert_closed(connection, cursor)

    def test_projection_refresh_commit(self):
        """ Require a transactional delete and a single parameterized batch. """

        connection, cursor = self.mock_connection(generate_projections)
        cursor.fetchall.side_effect = [self.prices, self.scenarios]
        cursor.rowcount = len(self.records)
        generate_projections.main([])

        self.assertFalse(connection.autocommit)
        cursor.execute.assert_called_with("DELETE FROM monthly_projections")
        cursor.executemany.assert_called_once()
        query, records = cursor.executemany.call_args.args
        self.assertEqual(records, self.records)
        for field in records[0]:
            self.assertIn(f"%({field})s", query)
        connection.commit.assert_called_once_with()
        connection.rollback.assert_not_called()
        self.assert_closed(connection, cursor, 2)

    def test_failed_replacement_rolls_back(self):
        """ Reject both an insert exception and an incomplete batch after DELETE. """

        for failure in (RuntimeError("Insert failed"), None):
            with self.subTest(failure=failure):
                connection, cursor = self.mock_connection(generate_projections)
                cursor.fetchall.side_effect = [self.prices, self.scenarios]
                cursor.executemany.side_effect = failure
                cursor.rowcount = len(self.records) - 1
                with self.assertRaises(RuntimeError):
                    generate_projections.main([])
                cursor.execute.assert_called_with("DELETE FROM monthly_projections")
                cursor.executemany.assert_called_once()
                connection.commit.assert_not_called()
                connection.rollback.assert_called_once_with()
                self.assert_closed(connection, cursor, 2)

    def test_invalid_inputs_prevent_delete(self):
        """ Refuse a missing scenario before attempting the refresh. """

        connection, cursor = self.mock_connection(generate_projections)
        cursor.fetchall.side_effect = [self.prices, self.scenarios[:-1]]
        with self.assertRaises(ValueError):
            generate_projections.main([])
        self.assertEqual(cursor.execute.call_count, 2)
        cursor.executemany.assert_not_called()
        connection.rollback.assert_called_once_with()
        self.assert_closed(connection, cursor)

    def test_read_only_verification(self):
        """ Verify unordered results and detect changes in either input table. """

        for change in ("none", "pricing", "scenario"):
            with self.subTest(change=change):
                prices, scenarios = model_inputs()
                if change == "pricing":
                    prices[0]["storage_rate_per_gb_month"] += Decimal("0.001")
                if change == "scenario":
                    scenarios[-1]["initial_storage_gb"] += 1

                connection, cursor = self.mock_connection(generate_projections)
                cursor.fetchall.side_effect = [prices, scenarios, self.records[::-1]]
                if change == "none":
                    generate_projections.main(["--verify"])
                else:
                    with self.assertRaisesRegex(ValueError, "Stale"):
                        generate_projections.main(["--verify"])

                self.assertEqual(cursor.execute.call_count, 3)
                for call in cursor.execute.call_args_list:
                    self.assertTrue(call.args[0].startswith("SELECT "))
                cursor.executemany.assert_not_called()
                connection.commit.assert_not_called()
                connection.rollback.assert_not_called()
                self.assert_closed(connection, cursor, 2)
