# Honors Independent Study Project - College Algebra
# Program description: Generate visualizations of the algebraic models.

from decimal import Decimal
import matplotlib.pyplot as plt
from database import get_connection, PROJECT_ROOT
from generate_projections import read_model_inputs
from models import (
    calculate_standard_storage_cost,
    calculate_infrequent_access_cost,
    calculate_storage_volume,
    calculate_break_even_volume,
    calculate_break_even_time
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

def plot_monthly_costs(projections, scenarios):
    """ Compare monthly costs using the composite function results. """

    # Sort scenarios by retrieval rate
    scenarios = sorted(
        scenarios,
        key=lambda scenario: scenario["retrieval_rate"]
    )

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Retrieve Standard projections from the Low Access scenario
    standard_records = [
        record for record in projections
        if record["storage_class"] == "Standard"
        and record["scenario_id"] == scenarios[0]["scenario_id"]
    ]

    # Retrieve monthly values and costs
    months = [
        record["month_number"] for record in standard_records
    ]

    standard_costs = [
        float(record["total_monthly_cost"])
        for record in standard_records
    ]

    # Plot the Standard cost function
    ax.plot(
        months,
        standard_costs,
        color="steelblue",
        linewidth=2.5,
        label="Standard"
    )

    # Define colors for the retrieval scenarios
    colors = ["seagreen", "darkorange", "firebrick"]

    # Plot Infrequent Access costs for each scenario
    for scenario, color in zip(scenarios, colors):

        # Retrieve the corresponding projection records
        records = [
            record for record in projections
            if record["storage_class"] == "Infrequent Access"
            and record["scenario_id"] == scenario["scenario_id"]
        ]

        months = [
            record["month_number"] for record in records
        ]

        monthly_costs = [
            float(record["total_monthly_cost"])
            for record in records
        ]

        # Plot the composite cost function
        ax.plot(
            months,
            monthly_costs,
            color=color,
            linewidth=2.5,
            label=f"IA - {scenario['scenario_name']}"
        )

    # Configure the graph
    ax.set_title("Composite Monthly Storage Cost Functions")
    ax.set_xlabel("Elapsed Months")
    ax.set_ylabel("Monthly Cost (USD)")

    ax.set_xticks(range(0, scenarios[0]["projection_months"] + 1, 6))
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "composite_monthly_costs.png"

    fig.savefig(output_file, dpi=300, bbox_inches="tight")

    print(f"Figure saved: {output_file}")

    # Display and close the figure
    plt.show()
    plt.close(fig)

def plot_break_even_points(standard_pricing, infrequent_pricing, scenarios):
    """ Visualize the intersections between the storage cost functions. """

    # Define the storage volume domain
    storage_volumes = list(range(0, 5001, 25))

    # Sort scenarios by retrieval rate
    scenarios = sorted(
        scenarios,
        key=lambda scenario: scenario["retrieval_rate"]
    )

    # Calculate Standard storage costs
    standard_costs = []

    for volume in storage_volumes:

        storage_cost = calculate_standard_storage_cost(
            Decimal(volume),
            standard_pricing["storage_rate_per_gb_month"],
            standard_pricing["free_storage_gb_month"]
        )

        standard_costs.append(float(storage_cost))

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Plot the Standard cost function
    ax.plot(
        storage_volumes,
        standard_costs,
        color="steelblue",
        linewidth=2.5,
        label="Standard"
    )

    # Define colors for the retrieval scenarios
    colors = ["seagreen", "darkorange", "firebrick"]

    # Plot the Infrequent Access cost functions
    for scenario, color in zip(scenarios, colors):

        monthly_costs = []

        for volume in storage_volumes:

            costs = calculate_infrequent_access_cost(
                Decimal(volume),
                scenario["retrieval_rate"],
                scenario["class_a_requests"],
                scenario["class_b_requests"],
                infrequent_pricing
            )

            monthly_costs.append(
                float(costs["total_monthly_cost"])
            )

        ax.plot(
            storage_volumes,
            monthly_costs,
            color=color,
            linewidth=2.5,
            label=f"IA - {scenario['scenario_name']}"
        )

        # Calculate the algebraic break-even volume
        break_even_volume = calculate_break_even_volume(
            scenario,
            standard_pricing,
            infrequent_pricing
        )

        # Identify valid intersections within the graph
        if break_even_volume is not None and break_even_volume <= 5000:

            # Calculate the monthly cost at the intersection
            break_even_cost = calculate_standard_storage_cost(
                break_even_volume,
                standard_pricing["storage_rate_per_gb_month"],
                standard_pricing["free_storage_gb_month"]
            )

            # Mark the intersection
            ax.scatter(
                float(break_even_volume),
                float(break_even_cost),
                color=color,
                edgecolor="black",
                zorder=5
            )

            # Annotate the break-even point
            ax.annotate(
                f"{break_even_volume:,.2f} GB",
                xy=(float(break_even_volume), float(break_even_cost)),
                xytext=(-15, -30),
                textcoords="offset points",
                ha="right",
                arrowprops={"arrowstyle": "->", "color": color}
            )

    # Calculate the final projected storage volume
    scenario = scenarios[0]

    final_storage_volume = calculate_storage_volume(
        scenario["initial_storage_gb"],
        scenario["monthly_growth_rate"],
        scenario["projection_months"]
    )

    # Highlight the end of the projection period
    ax.axvline(
        float(final_storage_volume),
        color="gray",
        linestyle="--",
        linewidth=1.5,
        label=f"Month {scenario['projection_months']} Volume"
    )

    # Configure the graph
    ax.set_title("Algebraic Break-Even Analysis")
    ax.set_xlabel("Monthly Storage Volume (GB)")
    ax.set_ylabel("Monthly Cost (USD)")

    ax.set_xlim(0, 5000)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "break_even_points.png"

    fig.savefig(output_file, dpi=300, bbox_inches="tight")

    print(f"Figure saved: {output_file}")

    # Display and close the figure
    plt.show()
    plt.close(fig)

def plot_break_even_times(standard_pricing, infrequent_pricing, scenarios):
    """ Visualize the logarithmic break-even times. """

    # Sort scenarios by retrieval rate
    scenarios = sorted(
        scenarios,
        key=lambda scenario: scenario["retrieval_rate"]
    )

    # Retrieve the shared growth parameters
    initial_storage_gb = scenarios[0]["initial_storage_gb"]
    monthly_growth_rate = scenarios[0]["monthly_growth_rate"]
    projection_months = scenarios[0]["projection_months"]

    # Extend the graph beyond the projection period
    graph_months = 48

    # Generate fractional months for the continuous growth curve
    months = [
        Decimal(month) / 10
        for month in range(graph_months * 10 + 1)
    ]

    # Calculate the corresponding storage volumes
    storage_volumes = []

    for month_number in months:

        storage_volume = calculate_storage_volume(
            initial_storage_gb,
            monthly_growth_rate,
            month_number
        )

        storage_volumes.append(float(storage_volume))

    # Convert months for visualization
    months = [float(month) for month in months]

    # Identify the end of the projection period
    projection_index = projection_months * 10

    # Create the figure
    fig, ax = plt.subplots(figsize=(9, 5))

    # Plot the growth function within the projection period
    ax.plot(
        months[:projection_index + 1],
        storage_volumes[:projection_index + 1],
        color="steelblue",
        linewidth=2.5,
        label="Projected Data Growth"
    )

    # Plot the theoretical growth beyond the projection period
    ax.plot(
        months[projection_index:],
        storage_volumes[projection_index:],
        color="steelblue",
        linestyle="--",
        linewidth=2,
        label="Extrapolated Growth"
    )

    # Highlight the original projection period
    ax.axvspan(
        0,
        projection_months,
        color="steelblue",
        alpha=0.05
    )

    # Mark the end of the projection period
    ax.axvline(
        projection_months,
        color="gray",
        linestyle="--",
        label=f"Month {projection_months}"
    )

    # Define colors for the retrieval scenarios
    colors = ["seagreen", "darkorange", "firebrick"]

    # Calculate and visualize each break-even time
    for scenario, color in zip(scenarios, colors):

        break_even_volume = calculate_break_even_volume(
            scenario,
            standard_pricing,
            infrequent_pricing
        )

        break_even_time, first_cheaper_month = calculate_break_even_time(
            break_even_volume,
            initial_storage_gb,
            monthly_growth_rate
        )

        # Plot valid break-even points within the graph
        if break_even_time is not None and 0 <= break_even_time <= graph_months:

            x = float(break_even_time)
            y = float(break_even_volume)

            # Draw horizontal and vertical reference lines
            ax.hlines(
                y, 0, x,
                color=color,
                linestyle=":"
            )

            ax.vlines(
                x, 0, y,
                color=color,
                linestyle=":"
            )

            # Mark the break-even point
            ax.scatter(x, y, color=color, zorder=5)

            # Annotate the logarithmic solution
            ax.annotate(
                f"{scenario['scenario_name']}\n"
                f"{break_even_time:.2f} months\n"
                f"{break_even_volume:,.2f} GB",
                xy=(x, y),
                xytext=(-20, 20),
                textcoords="offset points",
                ha="right",
                arrowprops={"arrowstyle": "->", "color": color}
            )

    # Configure the graph
    ax.set_title("Logarithmic Break-Even Time Analysis")
    ax.set_xlabel("Elapsed Months")
    ax.set_ylabel("Storage Volume (GB)")

    ax.set_xlim(0, graph_months)
    ax.set_ylim(bottom=0)
    ax.set_xticks(range(0, graph_months + 1, 6))
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")

    # Adjust the figure layout
    fig.tight_layout()

    # Save the figure
    output_file = FIGURES_DIR / "break_even_times.png"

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

        # Retrieve the calculated monthly projections
        with connection.cursor(dictionary=True) as cursor:

            cursor.execute("""
                SELECT *
                FROM monthly_projections
                ORDER BY month_number
            """)

            projections = cursor.fetchall()

        # Verify that calculated projections exist
        if not projections:
            raise ValueError("Monthly projections not found.")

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

    # Generate the composite monthly cost graph
    plot_monthly_costs(projections, scenarios)

    # Generate the algebraic break-even graph
    plot_break_even_points(
        standard_pricing,
        infrequent_pricing,
        scenarios
    )

    # Generate the logarithmic break-even time graph
    plot_break_even_times(
        standard_pricing,
        infrequent_pricing,
        scenarios
    )


if __name__ == "__main__":
    main()
