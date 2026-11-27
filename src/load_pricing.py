# Honors Independent Study Project - College Algebra
# Program description: Load Cloudflare R2 pricing data into MySQL.

import csv
from decimal import Decimal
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

    records = []

    # Open the CSV file
    with open(PRICING_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        # Validate the CSV column names
        expected_fields = ["storage_class"] + DECIMAL_FIELDS + INTEGER_FIELDS

        if reader.fieldnames != expected_fields:
            raise ValueError("Invalid pricing CSV structure.")

        # Process each pricing record
        for row in reader:

            # Convert pricing rates to exact decimal values
            for field in DECIMAL_FIELDS:
                row[field] = Decimal(row[field])

                if not row[field].is_finite() or row[field] < 0:
                    raise ValueError(f"Invalid pricing value: {field}")

            # Convert allowances and duration to integers
            for field in INTEGER_FIELDS:
                row[field] = int(row[field])

                if row[field] < 0:
                    raise ValueError(f"Invalid integer value: {field}")

            records.append(row)

    # Verify the expected storage classes
    storage_classes = {row["storage_class"] for row in records}

    if len(records) != 2 or storage_classes != {"Standard", "Infrequent Access"}:
        raise ValueError("Invalid storage class records.")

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