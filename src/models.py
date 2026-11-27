# Honors Independent Study Project - College Algebra
# Program description: Implement algebraic models for cloud storage costs.

from decimal import Decimal


def calculate_storage_volume(initial_storage_gb, monthly_growth_rate, month_number):
    """ Calculate the projected storage volume using exponential growth. """

    # Calculate the monthly growth factor
    growth_factor = 1 + monthly_growth_rate

    # Apply the exponential growth function
    storage_volume_gb = initial_storage_gb * growth_factor ** month_number

    return storage_volume_gb

def calculate_standard_storage_cost(
    storage_volume_gb,
    storage_rate_per_gb_month,
    free_storage_gb_month
):
    """ Calculate the Standard storage cost using a piecewise function. """

    # Validate the storage volume
    if storage_volume_gb < 0:
        raise ValueError("Storage volume cannot be negative.")

    # Apply the free storage allowance
    if storage_volume_gb <= free_storage_gb_month:
        storage_cost = Decimal("0")

    else:
        # Calculate the billable storage volume
        billable_storage_gb = storage_volume_gb - free_storage_gb_month

        # Calculate the monthly storage cost
        storage_cost = billable_storage_gb * storage_rate_per_gb_month

    return storage_cost

def calculate_operation_cost(
    request_count,
    free_requests,
    rate_per_million
):
    """ Calculate the cost of monthly Class A or Class B operations. """

    # Calculate the number of billable requests
    billable_requests = max(0, request_count - free_requests)

    # Round billable requests up to the next million
    billable_millions = (billable_requests + 999999) // 1000000

    # Calculate the operation cost
    operation_cost = billable_millions * rate_per_million

    return operation_cost

def calculate_infrequent_access_cost(
    storage_volume_gb,
    retrieval_rate,
    class_a_requests,
    class_b_requests,
    pricing
):
    """ Calculate the monthly cost components for Infrequent Access. """

    # Validate the mathematical input parameters
    if storage_volume_gb < 0:
        raise ValueError("Storage volume cannot be negative.")

    if not 0 <= retrieval_rate <= 1:
        raise ValueError("Invalid retrieval rate.")

    # Calculate the monthly storage cost
    storage_cost = (
        storage_volume_gb * pricing["storage_rate_per_gb_month"]
    )

    # Calculate the monthly retrieval volume
    retrieval_volume_gb = storage_volume_gb * retrieval_rate

    # Calculate the monthly retrieval cost
    retrieval_cost = (
        retrieval_volume_gb * pricing["retrieval_rate_per_gb"]
    )

    # Calculate the Class A operation cost
    class_a_cost = calculate_operation_cost(
        class_a_requests,
        pricing["free_class_a_requests"],
        pricing["class_a_rate_per_million"]
    )

    # Calculate the Class B operation cost
    class_b_cost = calculate_operation_cost(
        class_b_requests,
        pricing["free_class_b_requests"],
        pricing["class_b_rate_per_million"]
    )

    # Calculate the total monthly cost
    total_monthly_cost = (
        storage_cost + retrieval_cost + class_a_cost + class_b_cost
    )

    # Return the calculated cost components
    return {
        "retrieval_volume_gb": retrieval_volume_gb,
        "storage_cost": storage_cost,
        "retrieval_cost": retrieval_cost,
        "class_a_cost": class_a_cost,
        "class_b_cost": class_b_cost,
        "total_monthly_cost": total_monthly_cost
    }

def main():
    """ Verify the algebraic functions using selected test values. """

    # Define test parameters
    initial_storage_gb = Decimal("500")
    monthly_growth_rate = Decimal("0.05")

    # Define selected months for verification
    test_months = [0, 1, 2, 12, 24, 36]

    # Calculate and display projected storage volumes
    for month_number in test_months:

        storage_volume_gb = calculate_storage_volume(
            initial_storage_gb,
            monthly_growth_rate,
            month_number
        )

        print(f"Month {month_number:2}: {storage_volume_gb:,.4f} GB")

    # Verify the Standard storage cost function
    print("\nStandard Storage Cost Verification")

    # Define test pricing parameters
    storage_rate_per_gb_month = Decimal("0.015")
    free_storage_gb_month = Decimal("10")

    # Define storage volumes for verification
    test_volumes = [0, 5, 10, 11, 100, 500, 1000, 3000]

    for volume in test_volumes:

        storage_volume_gb = Decimal(volume)

        storage_cost = calculate_standard_storage_cost(
            storage_volume_gb,
            storage_rate_per_gb_month,
            free_storage_gb_month
        )

        print(f"{storage_volume_gb:>5} GB: ${storage_cost:,.4f}")

    # Verify the Infrequent Access cost function
    print("\nInfrequent Access Cost Verification")

    # Define test pricing parameters
    pricing = {
        "storage_rate_per_gb_month": Decimal("0.010"),
        "retrieval_rate_per_gb": Decimal("0.010"),
        "class_a_rate_per_million": Decimal("9.00"),
        "class_b_rate_per_million": Decimal("0.90"),
        "free_class_a_requests": 0,
        "free_class_b_requests": 0
    }

    # Define test business parameters
    storage_volume_gb = Decimal("500")
    class_a_requests = 100000
    class_b_requests = 1000000

    # Define retrieval scenarios for verification
    retrieval_scenarios = {
        "Low Access": Decimal("0.05"),
        "Moderate Access": Decimal("0.25"),
        "High Access": Decimal("0.75")
    }

    # Calculate the monthly cost for each scenario
    for scenario_name, retrieval_rate in retrieval_scenarios.items():

        costs = calculate_infrequent_access_cost(
            storage_volume_gb,
            retrieval_rate,
            class_a_requests,
            class_b_requests,
            pricing
        )

        # Display the calculated monthly cost components
        print(f"\n{scenario_name}")
        print(f"Storage cost: ${costs['storage_cost']:.2f}")
        print(f"Retrieval cost: ${costs['retrieval_cost']:.2f}")
        print(f"Class A cost: ${costs['class_a_cost']:.2f}")
        print(f"Class B cost: ${costs['class_b_cost']:.2f}")
        print(f"Total cost: ${costs['total_monthly_cost']:.2f}")


if __name__ == "__main__":
    main()