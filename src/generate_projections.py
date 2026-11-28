# Honors Independent Study Project - College Algebra
# Program description: Generate and store monthly cloud storage projections.

from decimal import Decimal, ROUND_HALF_UP
from database import get_connection
from models import calculate_monthly_projection

# Define the numerical precision used by MySQL
PRECISION = Decimal("0.000001")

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

    if storage_classes != {"Standard", "Infrequent Access"}:
        raise ValueError("Missing or invalid storage pricing records.")

    if len(scenarios) != 3:
        raise ValueError("Expected three business scenarios.")

    return pricing_records, scenarios


def generate_projections(pricing_records, scenarios):
    """ Generate monthly projections using the algebraic functions. """

    records = []

    # Process each business scenario
    for scenario in scenarios:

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

                # Round projected volumes to six decimal places
                storage_volume_gb = costs["storage_volume_gb"].quantize(
                    PRECISION,
                    rounding=ROUND_HALF_UP
                )

                retrieval_volume_gb = costs["retrieval_volume_gb"].quantize(
                    PRECISION,
                    rounding=ROUND_HALF_UP
                )

                # Round individual cost components
                for field in COST_FIELDS:
                    costs[field] = costs[field].quantize(
                        PRECISION,
                        rounding=ROUND_HALF_UP
                    )

                # Calculate the total using the rounded cost components
                total_monthly_cost = sum(
                    costs[field] for field in COST_FIELDS
                )

                # Create the monthly projection record
                record = {
                    "scenario_id": scenario["scenario_id"],
                    "storage_class": pricing["storage_class"],
                    "month_number": month_number,
                    "storage_volume_gb": storage_volume_gb,
                    "retrieval_volume_gb": retrieval_volume_gb,
                    "storage_cost": costs["storage_cost"],
                    "retrieval_cost": costs["retrieval_cost"],
                    "class_a_cost": costs["class_a_cost"],
                    "class_b_cost": costs["class_b_cost"],
                    "total_monthly_cost": total_monthly_cost
                }

                records.append(record)

    return records


def save_projections(connection, records):
    """ Replace existing monthly projections with the calculated records. """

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


def main():
    """ Execute the monthly projection pipeline. """

    connection = get_connection()
    connection.autocommit = False

    try:

        # Retrieve the model input parameters
        pricing_records, scenarios = read_model_inputs(connection)

        # Generate monthly projection records
        records = generate_projections(pricing_records, scenarios)

        # Save the calculated projections in MySQL
        save_projections(connection, records)

        # Commit the database changes
        connection.commit()

        print("Monthly projections generated successfully.")
        print(f"Storage classes: {len(pricing_records)}")
        print(f"Business scenarios: {len(scenarios)}")
        print(f"Projection records: {len(records)}")

    except Exception:

        # Undo database changes if an error occurs
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()