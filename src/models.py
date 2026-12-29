# Honors Independent Study Project - College Algebra
# Program description: Implement algebraic models for cloud storage costs.

from decimal import Decimal, ROUND_FLOOR


def validate_number(value, field, *, positive=False, integer=False):
    """ Require a finite, nonnegative model input with the specified domain. """

    if integer:
        if type(value) is not int:
            raise ValueError(f"{field} must be an integer.")
    elif type(value) is not int and not (
        isinstance(value, Decimal) and value.is_finite()
    ):
        raise ValueError(f"{field} must be a finite Decimal or integer.")

    if positive and value <= 0:
        raise ValueError(f"{field} must be positive.")
    if value < 0:
        raise ValueError(f"{field} cannot be negative.")


def validate_retrieval_rate(retrieval_rate):
    """ Require a finite monthly fraction between zero and one. """

    validate_number(retrieval_rate, "retrieval_rate")
    if retrieval_rate > 1:
        raise ValueError("retrieval_rate must be between 0 and 1.")


def validate_growth(initial_storage_gb, monthly_growth_rate):
    """ Check the positive growth assumptions used by the business scenarios. """

    validate_number(initial_storage_gb, "initial_storage_gb", positive=True)
    validate_number(monthly_growth_rate, "monthly_growth_rate", positive=True)

    # A factor rounded to one would make the logarithmic denominator zero
    if 1 + Decimal(monthly_growth_rate) == 1:
        raise ValueError("monthly_growth_rate is too small at this precision.")


def validate_storage_pricing(pricing, storage_class):
    """ Check the storage and retrieval terms used by each cost function. """

    if pricing.get("storage_class", storage_class) != storage_class:
        raise ValueError(f"Expected {storage_class} pricing.")

    validate_number(pricing["storage_rate_per_gb_month"], "storage_rate_per_gb_month")
    validate_number(pricing["retrieval_rate_per_gb"], "retrieval_rate_per_gb")
    validate_number(pricing.get("egress_rate_per_gb", 0), "egress_rate_per_gb")

    # The Infrequent Access model bills storage from the first GB
    allowance = pricing.get("free_storage_gb_month", 0)
    validate_number(allowance, "free_storage_gb_month")
    if storage_class == "Infrequent Access" and allowance != 0:
        raise ValueError("Infrequent Access requires zero free_storage_gb_month.")


def calculate_storage_volume(initial_storage_gb, monthly_growth_rate, month_number):
    """ Calculate the projected storage volume using exponential growth. """

    # Continuous time is also used by the logarithmic visualization
    validate_growth(initial_storage_gb, monthly_growth_rate)
    validate_number(month_number, "month_number")

    # Calculate the monthly growth factor
    growth_factor = 1 + Decimal(monthly_growth_rate)

    # Apply the exponential growth function
    storage_volume_gb = initial_storage_gb * growth_factor ** month_number

    return storage_volume_gb

def calculate_standard_storage_cost(
    storage_volume_gb,
    storage_rate_per_gb_month,
    free_storage_gb_month
):
    """ Calculate the Standard storage cost using a piecewise function. """

    # Validate both segments, including rates hidden by the allowance
    validate_number(storage_volume_gb, "storage_volume_gb")
    validate_number(storage_rate_per_gb_month, "storage_rate_per_gb_month")
    validate_number(free_storage_gb_month, "free_storage_gb_month")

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

    # Requests are billed in whole units
    validate_number(request_count, "request_count", integer=True)
    validate_number(free_requests, "free_requests", integer=True)
    validate_number(rate_per_million, "rate_per_million")

    # Calculate the number of billable requests
    billable_requests = max(0, request_count - free_requests)

    # Round billable requests up to the next million
    billable_millions = (billable_requests + 999999) // 1000000

    # Calculate the operation cost
    operation_cost = billable_millions * Decimal(rate_per_million)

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
    validate_number(storage_volume_gb, "storage_volume_gb")
    validate_retrieval_rate(retrieval_rate)
    validate_storage_pricing(pricing, "Infrequent Access")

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

def calculate_monthly_projection(month_number, scenario, pricing):
    """ Calculate monthly storage volumes and costs using composite functions. """

    # Validate the projection period
    validate_number(month_number, "month_number", integer=True)
    validate_number(
        scenario["projection_months"], "projection_months", positive=True, integer=True
    )
    if month_number > scenario["projection_months"]:
        raise ValueError("Invalid projection month.")

    # Calculate the projected storage volume
    storage_volume_gb = calculate_storage_volume(
        scenario["initial_storage_gb"],
        scenario["monthly_growth_rate"],
        month_number
    )

    # Calculate the monthly cost according to the storage class
    if pricing["storage_class"] == "Standard":

        validate_retrieval_rate(scenario["retrieval_rate"])
        validate_storage_pricing(pricing, "Standard")

        storage_cost = calculate_standard_storage_cost(
            storage_volume_gb,
            pricing["storage_rate_per_gb_month"],
            pricing["free_storage_gb_month"]
        )

        # Calculate retrieval volume and cost
        retrieval_volume_gb = (
            storage_volume_gb * scenario["retrieval_rate"]
        )

        retrieval_cost = (
            retrieval_volume_gb * pricing["retrieval_rate_per_gb"]
        )

        # Calculate monthly operation costs
        class_a_cost = calculate_operation_cost(
            scenario["class_a_requests"],
            pricing["free_class_a_requests"],
            pricing["class_a_rate_per_million"]
        )

        class_b_cost = calculate_operation_cost(
            scenario["class_b_requests"],
            pricing["free_class_b_requests"],
            pricing["class_b_rate_per_million"]
        )

        # Calculate the total monthly cost
        total_monthly_cost = (
            storage_cost + retrieval_cost + class_a_cost + class_b_cost
        )

        costs = {
            "retrieval_volume_gb": retrieval_volume_gb,
            "storage_cost": storage_cost,
            "retrieval_cost": retrieval_cost,
            "class_a_cost": class_a_cost,
            "class_b_cost": class_b_cost,
            "total_monthly_cost": total_monthly_cost
        }

    elif pricing["storage_class"] == "Infrequent Access":

        costs = calculate_infrequent_access_cost(
            storage_volume_gb,
            scenario["retrieval_rate"],
            scenario["class_a_requests"],
            scenario["class_b_requests"],
            pricing
        )

    else:
        raise ValueError("Invalid storage class.")

    # Include the projected storage volume in the results
    costs["storage_volume_gb"] = storage_volume_gb

    return costs

def calculate_break_even_volume(
    scenario,
    standard_pricing,
    infrequent_pricing
):
    """ Find the crossover strictly above the Standard free allowance.

    Requests and retrieval fractions are fixed. Standard bills only excess
    storage and Infrequent Access has no free storage. Return None for
    equal or steeper Infrequent Access slopes, or intersections at or below
    the allowance. Savings start strictly above the returned volume.
    """

    # Check the assumptions of the two linear segments
    validate_storage_pricing(standard_pricing, "Standard")
    validate_storage_pricing(infrequent_pricing, "Infrequent Access")
    validate_retrieval_rate(scenario["retrieval_rate"])

    # Get the monthly retrieval rate
    retrieval_rate = scenario["retrieval_rate"]

    # Calculate the slope of the Standard cost function
    standard_slope = (
        standard_pricing["storage_rate_per_gb_month"] +
        retrieval_rate * standard_pricing["retrieval_rate_per_gb"]
    )

    # Calculate the slope of the Infrequent Access cost function
    infrequent_slope = (
        infrequent_pricing["storage_rate_per_gb_month"] +
        retrieval_rate * infrequent_pricing["retrieval_rate_per_gb"]
    )

    # Calculate Standard operation costs
    standard_class_a = calculate_operation_cost(
        scenario["class_a_requests"],
        standard_pricing["free_class_a_requests"],
        standard_pricing["class_a_rate_per_million"]
    )

    standard_class_b = calculate_operation_cost(
        scenario["class_b_requests"],
        standard_pricing["free_class_b_requests"],
        standard_pricing["class_b_rate_per_million"]
    )

    # Calculate Infrequent Access operation costs
    infrequent_class_a = calculate_operation_cost(
        scenario["class_a_requests"],
        infrequent_pricing["free_class_a_requests"],
        infrequent_pricing["class_a_rate_per_million"]
    )

    infrequent_class_b = calculate_operation_cost(
        scenario["class_b_requests"],
        infrequent_pricing["free_class_b_requests"],
        infrequent_pricing["class_b_rate_per_million"]
    )

    # Calculate the y-intercept of the Standard linear segment
    standard_intercept = (
        standard_class_a + standard_class_b -
        standard_pricing["free_storage_gb_month"] *
        standard_pricing["storage_rate_per_gb_month"]
    )

    # Calculate the y-intercept of the Infrequent Access function
    infrequent_intercept = infrequent_class_a + infrequent_class_b

    # Calculate the difference between both slopes
    slope_difference = standard_slope - infrequent_slope

    # Check whether Infrequent Access can become cheaper as storage grows
    if slope_difference <= 0:
        return None

    # Calculate the intersection of both linear functions
    break_even_volume = (
        (infrequent_intercept - standard_intercept) /
        slope_difference
    )

    # Verify that the intersection belongs to the Standard linear segment
    if break_even_volume <= standard_pricing["free_storage_gb_month"]:
        return None

    return break_even_volume

def calculate_break_even_time(
    break_even_volume,
    initial_storage_gb,
    monthly_growth_rate
):
    """ Calculate the break-even time and first cheaper month. """

    validate_growth(initial_storage_gb, monthly_growth_rate)

    # Check whether a valid break-even volume exists
    if break_even_volume is None:
        return None, None

    # Calculate the storage ratio and growth factor
    validate_number(break_even_volume, "break_even_volume", positive=True)
    storage_ratio = Decimal(break_even_volume) / initial_storage_gb
    growth_factor = 1 + Decimal(monthly_growth_rate)

    # Apply the natural logarithm to calculate the break-even time
    break_even_time = storage_ratio.ln() / growth_factor.ln()

    # Find the first whole month strictly above the break-even volume
    first_cheaper_month = max(
        0,
        int(break_even_time.to_integral_value(rounding=ROUND_FLOOR))
    )

    # Verify the storage volume at the selected month
    while calculate_storage_volume(
        initial_storage_gb,
        monthly_growth_rate,
        first_cheaper_month
    ) <= break_even_volume:

        first_cheaper_month += 1

    return break_even_time, first_cheaper_month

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

    # Verify the composite functions
    print("\nComposite Functions Verification")

    # Define Standard pricing parameters for verification
    standard_pricing = {
        "storage_class": "Standard",
        "storage_rate_per_gb_month": Decimal("0.015"),
        "retrieval_rate_per_gb": Decimal("0.000"),
        "free_storage_gb_month": 10,
        "class_a_rate_per_million": Decimal("4.50"),
        "class_b_rate_per_million": Decimal("0.36"),
        "free_class_a_requests": 1000000,
        "free_class_b_requests": 10000000
    }

    # Reuse the Infrequent Access pricing dictionary
    pricing["storage_class"] = "Infrequent Access"

    # Define the business parameters
    scenario = {
        "initial_storage_gb": Decimal("500"),
        "monthly_growth_rate": Decimal("0.05"),
        "projection_months": 36,
        "class_a_requests": 100000,
        "class_b_requests": 1000000
    }

    # Define selected months for verification
    test_months = [0, 12, 24, 31, 36]

    # Verify both storage classes for each retrieval scenario
    for scenario_name, retrieval_rate in retrieval_scenarios.items():

        scenario["retrieval_rate"] = retrieval_rate

        print(f"\n{scenario_name}")

        for month_number in test_months:

            standard = calculate_monthly_projection(
                month_number,
                scenario,
                standard_pricing
            )

            infrequent = calculate_monthly_projection(
                month_number,
                scenario,
                pricing
            )

            # Display the projected storage volume and monthly costs
            print(
                f"Month {month_number:2} | "
                f"Storage: {standard['storage_volume_gb']:,.2f} GB | "
                f"Standard: ${standard['total_monthly_cost']:.2f} | "
                f"IA: ${infrequent['total_monthly_cost']:.2f}"
            )

    # Verify the algebraic break-even calculation
    print("\nBreak-Even Volume Verification")

    for scenario_name, retrieval_rate in retrieval_scenarios.items():

        scenario["retrieval_rate"] = retrieval_rate

        # Calculate the break-even storage volume
        break_even_volume = calculate_break_even_volume(
            scenario,
            standard_pricing,
            pricing
        )

        # Display the result for each retrieval scenario
        if break_even_volume is None:
            print(f"{scenario_name}: No valid break-even point.")

        else:
            print(
                f"{scenario_name}: "
                f"{break_even_volume:,.2f} GB"
            )
    
    # Verify the logarithmic break-even time function
    print("\nLogarithmic Break-Even Time Verification")

    for scenario_name, retrieval_rate in retrieval_scenarios.items():

        scenario["retrieval_rate"] = retrieval_rate

        # Calculate the break-even storage volume
        break_even_volume = calculate_break_even_volume(
            scenario,
            standard_pricing,
            pricing
        )

        # Calculate the break-even time
        break_even_time, first_cheaper_month = calculate_break_even_time(
            break_even_volume,
            scenario["initial_storage_gb"],
            scenario["monthly_growth_rate"]
        )

        print(f"\n{scenario_name}")

        # Check whether a valid break-even point exists
        if break_even_time is None:
            print("No valid break-even time.")

        else:
            print(f"Break-even time: {break_even_time:.4f} months")
            print(f"First cheaper month: {first_cheaper_month}")

            # Determine whether the crossover occurs within our projection
            if first_cheaper_month <= scenario["projection_months"]:
                print("Within the projection period.")

            else:
                print("Beyond the projection period.")

if __name__ == "__main__":
    main()