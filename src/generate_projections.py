# Honors Independent Study Project - College Algebra
# Program description: Generate and store monthly cloud storage projections.

import argparse
from decimal import Decimal, ROUND_HALF_UP
from database import get_connection
from models import calculate_monthly_projection, validate_number

# Define the numerical precision used by MySQL
PRECISION = Decimal("0.000001")
OVERFLOW_THRESHOLD = Decimal(10) ** 12 - PRECISION / 2

# Define the individual cost components
COST_FIELDS = [
    "storage_cost",
    "retrieval_cost",
    "class_a_cost",
    "class_b_cost"
]


def read_model_inputs(connection):
    """ Retrieve pricing parameters and business scenarios from MySQL. """

    with connection.cursor(dictionary=True) as cursor:

        # Retrieve the storage pricing parameters
        cursor.execute("SELECT * FROM storage_pricing")
        pricing_records = cursor.fetchall()

        # Retrieve the business scenarios
        cursor.execute("SELECT * FROM business_scenarios")
        scenarios = cursor.fetchall()

    # Verify that the required input records exist
    storage_classes = {
        pricing["storage_class"] for pricing in pricing_records
    }

    if len(pricing_records) != 2 or storage_classes != {"Standard", "Infrequent Access"}:
        raise ValueError("Missing or invalid storage pricing records.")

    scenario_names = {scenario["scenario_name"] for scenario in scenarios}
    if len(scenarios) != 3 or scenario_names != {
        "Low Access", "Moderate Access", "High Access"
    }:
        raise ValueError("Missing or invalid business scenarios.")

    return pricing_records, scenarios


def round_projection_value(value, field):
    """ Round a nonnegative value for the DECIMAL(18,6) projection columns. """

    validate_number(value, field)
    if value >= OVERFLOW_THRESHOLD:
        raise ValueError(f"{field} exceeds DECIMAL(18,6) after rounding.")

    return Decimal(value).quantize(PRECISION, rounding=ROUND_HALF_UP)


def generate_projections(pricing_records, scenarios):
    """ Generate monthly projections using the algebraic functions. """

    records = []

    # Reject ambiguous keys before generating or replacing any records
    if len({row["storage_class"] for row in pricing_records}) != len(pricing_records):
        raise ValueError("Duplicate storage class.")
    if len({row["scenario_id"] for row in scenarios}) != len(scenarios):
        raise ValueError("Duplicate scenario ID.")

    # Process each business scenario
    for scenario in scenarios:

        validate_number(
            scenario["projection_months"], "projection_months", positive=True, integer=True
        )

        # Process each storage class
        for pricing in pricing_records:

            # Generate projections from month 0 to the final month
            for month_number in range(scenario["projection_months"] + 1):

                # Apply the composite mathematical function
                costs = calculate_monthly_projection(
                    month_number,
                    scenario,
                    pricing
                )

                # Define the composite key before rounding the modeled values
                record = {
                    "scenario_id": scenario["scenario_id"],
                    "storage_class": pricing["storage_class"],
                    "month_number": month_number
                }

                # Round each volume and cost independently, then sum the charges
                for field in ["storage_volume_gb", "retrieval_volume_gb"] + COST_FIELDS:
                    record[field] = round_projection_value(costs[field], field)

                total = sum(record[field] for field in COST_FIELDS)
                record["total_monthly_cost"] = round_projection_value(
                    total, "total_monthly_cost"
                )

                records.append(record)

    return records


def projection_key(record):
    """ Return the composite primary key of a monthly projection. """

    return record["scenario_id"], record["storage_class"], record["month_number"]


def verify_projections(connection, expected_records):
    """ Read and compare every stored projection against fresh model results. """

    # Read in month order so verified rows can also be used for plotting
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute("SELECT * FROM monthly_projections ORDER BY month_number")
        projections = cursor.fetchall()

    expected = {projection_key(row): row for row in expected_records}
    if len(expected) != len(expected_records):
        raise ValueError("Duplicate expected projection key.")
    seen = set()

    # Compare exact six-place Decimal values, independent of row order
    for row in projections:
        key = projection_key(row)
        if key in seen:
            raise ValueError(f"Duplicate projection {key}.")
        if key not in expected:
            raise ValueError(f"Unexpected projection {key}.")
        seen.add(key)

        for field, value in expected[key].items():
            if row.get(field) != value:
                raise ValueError(f"Stale projection {key} in field {field}.")

    missing = expected.keys() - seen
    if missing:
        raise ValueError(f"Missing {len(missing)} projection(s), including {min(missing)}.")

    return projections


def save_projections(connection, records):
    """ Replace existing monthly projections with the calculated records. """

    if not records:
        raise ValueError("Cannot replace projections with an empty batch.")

    # Define the SQL insertion statement
    query = """
        INSERT INTO monthly_projections (
            scenario_id,
            storage_class,
            month_number,
            storage_volume_gb,
            retrieval_volume_gb,
            storage_cost,
            retrieval_cost,
            class_a_cost,
            class_b_cost,
            total_monthly_cost
        )
        VALUES (
            %(scenario_id)s,
            %(storage_class)s,
            %(month_number)s,
            %(storage_volume_gb)s,
            %(retrieval_volume_gb)s,
            %(storage_cost)s,
            %(retrieval_cost)s,
            %(class_a_cost)s,
            %(class_b_cost)s,
            %(total_monthly_cost)s
        )
    """

    with connection.cursor() as cursor:

        # Remove previous calculated projections
        cursor.execute("DELETE FROM monthly_projections")

        # Insert the newly calculated projections
        cursor.executemany(query, records)
        if cursor.rowcount != len(records):
            raise RuntimeError("Incomplete monthly projection insert.")


def main(argv=None):
    """ Execute the monthly projection pipeline. """

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument(
        "--verify", action="store_true",
        help="Compare stored projections with current MySQL inputs without writing."
    )
    args = parser.parse_args(argv)

    connection = get_connection()

    try:
        if not args.verify:
            connection.autocommit = False

        # Retrieve the model input parameters
        pricing_records, scenarios = read_model_inputs(connection)

        # Generate monthly projection records
        records = generate_projections(pricing_records, scenarios)

        # Verification never executes the replacement statements
        if args.verify:
            verify_projections(connection, records)
            print("Monthly projections verified successfully.")
        else:
            save_projections(connection, records)
            connection.commit()
            print("Monthly projections generated successfully.")

        print(f"Storage classes: {len(pricing_records)}")
        print(f"Business scenarios: {len(scenarios)}")
        print(f"Projection records: {len(records)}")

    except Exception:

        # Undo database changes if an error occurs
        if not args.verify:
            connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()