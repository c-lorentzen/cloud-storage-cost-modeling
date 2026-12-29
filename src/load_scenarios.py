# Honors Independent Study Project - College Algebra
# Program description: Load fictional business scenarios into MySQL.

from csv_validation import read_records
from models import validate_retrieval_rate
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

    # Match the business_scenarios table precision and growth constraints
    records = read_records(
        SCENARIOS_FILE,
        EXPECTED_FIELDS,
        {"Low Access", "Moderate Access", "High Access"},
        {
            "initial_storage_gb": (12, 4),
            "monthly_growth_rate": (8, 6),
            "retrieval_rate": (8, 6)
        },
        positive_fields=("initial_storage_gb", "monthly_growth_rate", "projection_months")
    )

    # Restrict the fraction of storage retrieved each month
    for record in records:
        validate_retrieval_rate(record["retrieval_rate"])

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