# Honors Independent Study Project - College Algebra
# Program description: Load fictional business scenarios into MySQL.

import csv
from decimal import Decimal
from database import get_connection, PROJECT_ROOT

# Define the business scenarios data file
SCENARIOS_FILE = PROJECT_ROOT / "data" / "business_scenarios.csv"

# Define the expected CSV fields
EXPECTED_FIELDS = [
    "scenario_name",
    "initial_storage_gb",
    "monthly_growth_rate",
    "projection_months",
    "retrieval_rate",
    "class_a_requests",
    "class_b_requests"
]


def read_scenarios():
    """ Read and validate business scenarios from the CSV file. """

    records = []

    # Open the CSV file
    with open(SCENARIOS_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        # Validate the CSV structure
        if reader.fieldnames != EXPECTED_FIELDS:
            raise ValueError("Invalid business scenarios CSV structure.")

        # Process each business scenario
        for row in reader:

            # Convert numerical parameters to appropriate data types
            row["initial_storage_gb"] = Decimal(row["initial_storage_gb"])
            row["monthly_growth_rate"] = Decimal(row["monthly_growth_rate"])
            row["retrieval_rate"] = Decimal(row["retrieval_rate"])

            row["projection_months"] = int(row["projection_months"])
            row["class_a_requests"] = int(row["class_a_requests"])
            row["class_b_requests"] = int(row["class_b_requests"])

            # Validate decimal values
            decimal_fields = [
                "initial_storage_gb",
                "monthly_growth_rate",
                "retrieval_rate"
            ]

            for field in decimal_fields:
                if not row[field].is_finite():
                    raise ValueError(f"Invalid numerical value: {field}")

            # Validate growth parameters
            if (
                row["initial_storage_gb"] <= 0 or
                row["monthly_growth_rate"] <= 0 or
                row["projection_months"] <= 0
            ):
                raise ValueError("Invalid growth parameters.")

            # Validate the monthly retrieval rate
            if not 0 <= row["retrieval_rate"] <= 1:
                raise ValueError("Invalid retrieval rate.")

            # Validate monthly operation quantities
            if row["class_a_requests"] < 0 or row["class_b_requests"] < 0:
                raise ValueError("Invalid operation quantities.")

            records.append(row)

    # Verify the expected business scenarios
    scenario_names = {row["scenario_name"] for row in records}

    expected_scenarios = {
        "Low Access",
        "Moderate Access",
        "High Access"
    }

    if len(records) != 3 or scenario_names != expected_scenarios:
        raise ValueError("Invalid business scenario records.")

    return records


def load_scenarios(records):
    """ Insert or update business scenarios in MySQL. """

    connection = get_connection()

    # Define the SQL statement
    query = """
        INSERT INTO business_scenarios (
            scenario_name,
            initial_storage_gb,
            monthly_growth_rate,
            projection_months,
            retrieval_rate,
            class_a_requests,
            class_b_requests
        )
        VALUES (
            %(scenario_name)s,
            %(initial_storage_gb)s,
            %(monthly_growth_rate)s,
            %(projection_months)s,
            %(retrieval_rate)s,
            %(class_a_requests)s,
            %(class_b_requests)s
        )
        ON DUPLICATE KEY UPDATE
            initial_storage_gb = %(initial_storage_gb)s,
            monthly_growth_rate = %(monthly_growth_rate)s,
            projection_months = %(projection_months)s,
            retrieval_rate = %(retrieval_rate)s,
            class_a_requests = %(class_a_requests)s,
            class_b_requests = %(class_b_requests)s
    """

    try:
        with connection.cursor() as cursor:

            # Insert or update each business scenario
            for record in records:
                cursor.execute(query, record)

        # Save the database changes
        connection.commit()

    except Exception:
        # Undo changes if an error occurs
        connection.rollback()
        raise

    finally:
        connection.close()


def main():
    """ Execute the business scenarios ingestion process. """

    # Read and validate the business scenarios
    records = read_scenarios()

    # Load the records into MySQL
    load_scenarios(records)

    print("Business scenarios loaded successfully.")
    print(f"Records processed: {len(records)}")


if __name__ == "__main__":
    main()