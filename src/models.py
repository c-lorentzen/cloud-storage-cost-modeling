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


def main():
    """ Verify the exponential data growth function. """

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


if __name__ == "__main__":
    main()