""" Render analytical figures offline with the noninteractive Agg backend. """

import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import matplotlib

matplotlib.use("Agg")

from model_inputs import model_inputs
from generate_projections import generate_projections
import visualize_models as plots


class TestVisualizations(unittest.TestCase):
    """ Check chart assumptions and render only into temporary directories. """

    def setUp(self):
        """ Supply the original model inputs and a simulated database result. """

        prices, self.scenarios = model_inputs()
        pricing = {row["storage_class"]: row for row in prices}
        self.standard = pricing["Standard"]
        self.infrequent = pricing["Infrequent Access"]
        self.records = generate_projections(prices, self.scenarios)

        directory = self.enterContext(TemporaryDirectory())
        self.output = Path(directory) / "figures"
        self.enterContext(patch.object(plots, "FIGURES_DIR", self.output))
        connect = self.enterContext(patch.object(plots, "get_connection"))
        self.connection = connect.return_value
        cursor = self.connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.side_effect = [
            prices, self.scenarios, sorted(self.records, key=lambda row: row["month_number"])
        ]
        self.show = self.enterContext(patch.object(plots.plt, "show"))
        self.enterContext(patch("builtins.print"))
        self.addCleanup(plots.plt.close, "all")

    def test_no_show(self):
        """ Render and decode all six PNGs without opening a window. """

        plots.main(["--no-show"])
        expected = {
            "standard_storage_cost.png", "infrequent_access_cost.png",
            "exponential_data_growth.png", "composite_monthly_costs.png",
            "break_even_points.png", "break_even_times.png"
        }
        self.assertEqual({path.name for path in self.output.iterdir()}, expected)
        for filename in expected:
            image = plots.plt.imread(self.output / filename)
            self.assertGreater(image.size, 0)
            self.assertGreater(image.max(), image.min())
        self.show.assert_not_called()
        self.assertEqual(plots.plt.get_fignums(), [])
        self.connection.close.assert_called_once_with()

    def test_interactive_default(self):
        """ Preserve the original show-and-close behavior for each graph. """

        with patch("matplotlib.figure.Figure.savefig"):
            plots.main([])
        self.assertEqual(self.show.call_count, 6)
        self.assertEqual(plots.plt.get_fignums(), [])

    def test_inconsistent_shared_parameters(self):
        """ Reject differing growth or operation inputs before drawing shared curves. """

        for field in ("initial_storage_gb", "monthly_growth_rate", "projection_months",
                      "class_a_requests", "class_b_requests"):
            scenarios = [row.copy() for row in self.scenarios]
            scenarios[-1][field] += 1
            if field in plots.GROWTH_FIELDS:
                with self.assertRaisesRegex(ValueError, field):
                    plots.plot_data_growth(scenarios)
            with self.assertRaisesRegex(ValueError, field):
                plots.plot_monthly_costs(self.records, scenarios)
            for plot in (plots.plot_break_even_points, plots.plot_break_even_times):
                with self.assertRaisesRegex(ValueError, field):
                    plot(self.standard, self.infrequent, scenarios)

    def test_different_standard_retrieval_charges(self):
        """ A single Standard curve cannot represent different retrieval charges. """

        self.standard["retrieval_rate_per_gb"] = Decimal("0.001")
        records = generate_projections([self.standard, self.infrequent], self.scenarios)
        with self.assertRaisesRegex(ValueError, "Standard"):
            plots.plot_monthly_costs(records, self.scenarios)
        with self.assertRaisesRegex(ValueError, "free retrieval"):
            plots.plot_break_even_points(self.standard, self.infrequent, self.scenarios)

    def test_standard_curve_includes_operations(self):
        """ Plot the fixed operation cost through the Standard free allowance. """

        for scenario in self.scenarios:
            scenario["class_a_requests"] = 1000001

        with patch.object(plots, "save_figure") as save:
            plots.plot_break_even_points(self.standard, self.infrequent, self.scenarios)

        figure = save.call_args.args[0]
        standard = figure.axes[0].lines[0]
        points = dict(zip(standard.get_xdata(), standard.get_ydata()))
        self.assertEqual(points[0], 4.50)
        self.assertEqual(points[10], 4.50)
        self.assertAlmostEqual(points[25], 4.725)

    def test_stale_projections_prevent_output(self):
        """ Do not mix old monthly records with current pricing or growth curves. """

        self.records[0]["total_monthly_cost"] += 1
        with self.assertRaisesRegex(ValueError, "Stale"):
            plots.main(["--no-show"])
        self.assertFalse(self.output.exists())
        self.connection.close.assert_called_once_with()
