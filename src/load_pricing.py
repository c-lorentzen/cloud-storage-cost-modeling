# Honors Independent Study Project - College Algebra
# Program description: Load Cloudflare R2 pricing data into MySQL.

from csv_validation import read_records
from models import validate_storage_pricing
from database import get_connection, PROJECT_ROOT

# Define the pricing data file
PRICING_FILE = PROJECT_ROOT / "data" / "r2_pricing.csv"

# Define decimal pricing fields
DECIMAL_FIELDS = [
    "storage_rate_per_gb_month",
    "class_a_rate_per_million",
    "class_b_rate_per_million",
    "retrieval_rate_per_gb",
    "egress_rate_per_gb"
]

# Define integer fields
INTEGER_FIELDS = [
    "free_storage_gb_month",
    "free_class_a_requests",
    "free_class_b_requests",
    "min_storage_days"
]


def read_pricing_data():
    """ Read and validate pricing records from the CSV file. """

    # Pricing rates are stored as DECIMAL(10,4)
    records = read_records(
        PRICING_FILE,
        ["storage_class"] + DECIMAL_FIELDS + INTEGER_FIELDS,
        {"Standard", "Infrequent Access"},
        {field: (10, 4) for field in DECIMAL_FIELDS}
    )

    # Check that the rates and allowances match the supported models
    for record in records:
        validate_storage_pricing(record, record["storage_class"])

    return records


def load_pricing_data(records):
    """ Insert or update pricing records in the MySQL database. """

    connection = get_connection()

    # Define the SQL statement
    query = """
        INSERT INTO storage_pricing (
            storage_class,
            storage_rate_per_gb_month,
            class_a_rate_per_million,
            class_b_rate_per_million,
            retrieval_rate_per_gb,
            egress_rate_per_gb,
            free_storage_gb_month,
            free_class_a_requests,
            free_class_b_requests,
            min_storage_days
        )
        VALUES (
            %(storage_class)s,
            %(storage_rate_per_gb_month)s,
            %(class_a_rate_per_million)s,
            %(class_b_rate_per_million)s,
            %(retrieval_rate_per_gb)s,
            %(egress_rate_per_gb)s,
            %(free_storage_gb_month)s,
            %(free_class_a_requests)s,
            %(free_class_b_requests)s,
            %(min_storage_days)s
        )
        ON DUPLICATE KEY UPDATE
            storage_rate_per_gb_month = %(storage_rate_per_gb_month)s,
            class_a_rate_per_million = %(class_a_rate_per_million)s,
            class_b_rate_per_million = %(class_b_rate_per_million)s,
            retrieval_rate_per_gb = %(retrieval_rate_per_gb)s,
            egress_rate_per_gb = %(egress_rate_per_gb)s,
            free_storage_gb_month = %(free_storage_gb_month)s,
            free_class_a_requests = %(free_class_a_requests)s,
            free_class_b_requests = %(free_class_b_requests)s,
            min_storage_days = %(min_storage_days)s
    """

    try:
        with connection.cursor() as cursor:

            # Insert or update each pricing record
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
    """ Execute the pricing data ingestion process. """

    # Read and validate the pricing data
    records = read_pricing_data()

    # Load the records into MySQL
    load_pricing_data(records)

    print("Pricing data loaded successfully.")
    print(f"Records processed: {len(records)}")


if __name__ == "__main__":
    main()