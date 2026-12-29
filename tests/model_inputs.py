""" Load the repository inputs without opening a database connection. """

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from load_pricing import read_pricing_data
from load_scenarios import read_scenarios


def model_inputs():
    """ Supply distinct scenario IDs in place of MySQL AUTO_INCREMENT. """

    scenarios = read_scenarios()
    for scenario_id, scenario in enumerate(scenarios, start=1):
        scenario["scenario_id"] = scenario_id

    return read_pricing_data(), scenarios
