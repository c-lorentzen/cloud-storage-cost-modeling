# Honors Independent Study Project - College Algebra
# Program description: Generate visualizations of the algebraic models.

from decimal import Decimal
import matplotlib.pyplot as plt
from database import get_connection, PROJECT_ROOT
from models import calculate_standard_storage_cost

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


def main():
    """ Retrieve pricing parameters and generate mathematical figures. """

    # Ensure the figures directory exists
    FIGURES_DIR.mkdir(exist_ok=True)

    # Establish the database connection
    connection = get_connection()

    try:
        with connection.cursor(dictionary=True) as cursor:

            # Retrieve the Standard pricing parameters
            cursor.execute("""
                SELECT *
                FROM storage_pricing
                WHERE storage_class = 'Standard'
            """)

            standard_pricing = cursor.fetchone()

    finally:
        connection.close()

    # Verify that the pricing record exists
    if standard_pricing is None:
        raise ValueError("Standard pricing record not found.")

    # Generate the Standard storage cost graph
    plot_standard_storage_cost(standard_pricing)


if __name__ == "__main__":
    main()