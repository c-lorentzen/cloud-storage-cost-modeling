# Honors Independent Study Project - College Algebra
# Program description: Generate visualizations of the algebraic models.

from decimal import Decimal
import matplotlib.pyplot as plt
from database import get_connection, PROJECT_ROOT
from generate_projections import read_model_inputs
from models import (
    calculate_standard_storage_cost,
    calculate_infrequent_access_cost,
    calculate_storage_volume
)

# Define the directory for generated figures
FIGURES_DIR = PROJECT_ROOT / "figures"


def plot_standard_storage_cost(pricing):
    """ Generate the graph of the Standard piecewise cost function. """

    # Retrieve the pricing parameters
    storage_rate = pricing["storage_rate_per_gb_month"]
    free_storage = pricing["free_storage_gb_month"]

    # Define the storage volume domain
    storage_volumes = list(range(0, 101))

    # Calculate the corresponding storage costs
    storage_costs = []

    for volume in storage_volumes:

        storage_cost = calculate_standard_storage_cost(
            Decimal(volume),
            storage_rate,
            free_storage
        )

        storage_costs.append(float(storage_cost))

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Plot the piecewise storage cost function
    ax.plot(
        storage_volumes,
        storage_costs,
        color="steelblue",
        linewidth=2.5,
        label="Standard Storage Cost"
    )

    # Highlight the free storage allowance
    ax.axvspan(
        0,
        free_storage,
        color="seagreen",
        alpha=0.15,
        label="Free Storage Allowance"
    )

    # Identify the transition point
    ax.axvline(
        x=free_storage,
        color="firebrick",
        linestyle="--",
        linewidth=1.5
    )

    ax.scatter(
        free_storage,
        0,
        color="firebrick",
        zorder=5
    )

    # Annotate the transition point
    ax.annotate(
        f"Transition Point ({free_storage}, 0)",
        xy=(free_storage, 0),
        xytext=(25, 0.20),
        arrowprops={"arrowstyle": "->"}
    )

    # Configure the graph
    ax.set_title("Standard Storage Cost - Piecewise Function")
    ax.set_xlabel("Monthly Storage Volume (GB)")
    ax.set_ylabel("Monthly Cost (USD)")

    ax.set_xlim(0, 100)
    ax.set_ylim(bottom=-0.05)
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "standard_storage_cost.png"

    fig.savefig(output_file, dpi=300, bbox_inches="tight")

    print(f"Figure saved: {output_file}")

    # Display and close the figure
    plt.show()
    plt.close(fig)

def plot_infrequent_access_cost(pricing, scenarios):
    """ Generate the linear cost functions for Infrequent Access. """

    # Define the storage volume domain
    storage_volumes = list(range(0, 3001, 25))

    # Sort scenarios by retrieval rate
    scenarios = sorted(
        scenarios,
        key=lambda scenario: scenario["retrieval_rate"]
    )

    # Define a color for each retrieval scenario
    colors = ["seagreen", "steelblue", "firebrick"]

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Generate the linear function for each scenario
    for scenario, color in zip(scenarios, colors):

        monthly_costs = []

        # Calculate monthly costs for each storage volume
        for volume in storage_volumes:

            costs = calculate_infrequent_access_cost(
                Decimal(volume),
                scenario["retrieval_rate"],
                scenario["class_a_requests"],
                scenario["class_b_requests"],
                pricing
            )

            monthly_costs.append(
                float(costs["total_monthly_cost"])
            )

        # Calculate the retrieval percentage for the legend
        retrieval_percentage = scenario["retrieval_rate"] * 100

        # Plot the linear cost function
        ax.plot(
            storage_volumes,
            monthly_costs,
            color=color,
            linewidth=2.5,
            label=(
                f"{scenario['scenario_name']} "
                f"({retrieval_percentage:.0f}%)"
            )
        )

    # Configure the graph
    ax.set_title("Infrequent Access - Linear Cost Functions")
    ax.set_xlabel("Monthly Storage Volume (GB)")
    ax.set_ylabel("Monthly Cost (USD)")

    ax.set_xlim(0, 3000)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "infrequent_access_cost.png"

    fig.savefig(output_file, dpi=300, bbox_inches="tight")

    print(f"Figure saved: {output_file}")

    # Display and close the figure
    plt.show()
    plt.close(fig)

def plot_data_growth(scenarios):
    """ Generate the exponential data growth visualization. """

    # Retrieve the shared business growth parameters
    scenario = scenarios[0]

    initial_storage_gb = scenario["initial_storage_gb"]
    monthly_growth_rate = scenario["monthly_growth_rate"]
    projection_months = scenario["projection_months"]

    # Verify that all scenarios share the same growth parameters
    for scenario in scenarios:

        if (
            scenario["initial_storage_gb"] != initial_storage_gb or
            scenario["monthly_growth_rate"] != monthly_growth_rate or
            scenario["projection_months"] != projection_months
        ):
            raise ValueError("Business growth parameters are not identical.")

    # Define the monthly projection domain
    months = list(range(0, projection_months + 1))

    storage_volumes = []

    # Calculate the projected storage volume for each month
    for month_number in months:

        storage_volume = calculate_storage_volume(
            initial_storage_gb,
            monthly_growth_rate,
            month_number
        )

        storage_volumes.append(float(storage_volume))

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Plot the exponential growth function
    ax.plot(
        months,
        storage_volumes,
        color="steelblue",
        linewidth=2.5,
        label="Projected Data Growth"
    )

    # Highlight the storage volume at annual intervals
    selected_months = list(range(0, projection_months + 1, 12))

    for month_number in selected_months:

        storage_volume = storage_volumes[month_number]

        ax.scatter(
            month_number,
            storage_volume,
            color="firebrick",
            zorder=5
        )

        # Annotate the selected storage volume
        ax.annotate(
            f"{storage_volume:,.2f} GB",
            xy=(month_number, storage_volume),
            xytext=(0, 12),
            textcoords="offset points",
            ha="center"
        )

    # Configure the graph
    ax.set_title("Exponential Data Growth")
    ax.set_xlabel("Elapsed Months")
    ax.set_ylabel("Storage Volume (GB)")

    ax.set_xticks(range(0, projection_months + 1, 6))
    ax.set_ylim(0, max(storage_volumes) * 1.15)
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "exponential_data_growth.png"

    fig.savefig(output_file, dpi=300, bbox_inches="tight")

    print(f"Figure saved: {output_file}")

    # Display and close the figure
    plt.show()
    plt.close(fig)

def main():
    """ Retrieve model parameters and generate mathematical figures. """

    # Ensure the figures directory exists
    FIGURES_DIR.mkdir(exist_ok=True)

    # Establish the database connection
    connection = get_connection()

    try:

        # Retrieve pricing and business scenario parameters
        pricing_records, scenarios = read_model_inputs(connection)

    finally:
        connection.close()

    # Organize pricing records by storage class
    pricing_by_class = {
        pricing["storage_class"]: pricing
        for pricing in pricing_records
    }

    # Retrieve the pricing parameters for each storage class
    standard_pricing = pricing_by_class["Standard"]
    infrequent_pricing = pricing_by_class["Infrequent Access"]

    # Generate the mathematical figures
    plot_standard_storage_cost(standard_pricing)

    plot_infrequent_access_cost(
        infrequent_pricing,
        scenarios
    )

    # Generate the exponential data growth graph
    plot_data_growth(scenarios)


if __name__ == "__main__":
    main()
