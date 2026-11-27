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


if __name__ == "__main__":
    main()