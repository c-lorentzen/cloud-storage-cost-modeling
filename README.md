# Algebraic Modeling of Cloud Data Storage Costs and Growth Using Python

## Project Overview

This project was developed as an Honors Independent Study Project
for MAC 1105 - College Algebra at Santa Fe College.

It investigates how exponential data growth and different retrieval
rates influence the monthly costs of Cloudflare R2 Standard and
Infrequent Access storage.

The project integrates algebraic modeling, Python programming,
relational database design, data ingestion, SQL analysis, and
mathematical visualization.

## Research Question

How do the monthly costs of Cloudflare R2 Standard and Infrequent
Access storage change as a small business's data grows over time?

## Mathematical Concepts

- Linear functions
- Piecewise functions
- Exponential growth
- Composite functions
- Systems of equations
- Inequalities and rational functions
- Logarithmic functions

## Technologies

- Python 3.13
- MySQL
- MySQL Workbench
- Matplotlib
- Python Decimal
- MySQL Connector/Python
- python-dotenv
- unittest
- Mermaid
- Git and GitHub

## Model Parameters

| Parameter | Value |
|---|---:|
| Initial storage volume | 500 GB |
| Monthly growth rate | 5% |
| Projection period | 36 months |
| Monthly Class A requests | 100,000 |
| Monthly Class B requests | 1,000,000 |

Three retrieval scenarios were evaluated:

| Scenario | Monthly retrieval rate |
|---|---:|
| Low Access | 5% |
| Moderate Access | 25% |
| High Access | 75% |

The business parameters are fictional. Pricing parameters are
based on Cloudflare R2's published pricing documentation.

## Technical Workflow

![Technical Workflow](figures/project_workflow.png)

## Database Architecture

The MySQL database consists of three relational tables:

- `storage_pricing`: Cloudflare R2 pricing parameters.
- `business_scenarios`: Fictional business assumptions.
- `monthly_projections`: Calculated monthly volumes and costs.

![Entity Relationship Diagram](figures/database_erd.png)

The projection pipeline generates 222 records by combining
three business scenarios, two storage classes, and 37 monthly
observations, including the initial baseline.

## Key Results

### Data Growth

The projected storage volume increases from 500 GB to
approximately 2,895.91 GB over 36 months.

![Exponential Data Growth](figures/exponential_data_growth.png)

### Monthly Cost Comparison

![Composite Monthly Costs](figures/composite_monthly_costs.png)

Monthly costs at month 36:

| Scenario | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $43.29 | $40.31 |
| Moderate Access | $43.29 | $46.10 |
| High Access | $43.29 | $60.58 |

### Break-Even Analysis

![Break-Even Points](figures/break_even_points.png)

| Scenario | Break-Even Volume | Break-Even Time | First Cheaper Month |
|---|---:|---:|---:|
| Low Access | 2,233.33 GB | 30.68 months | 31 |
| Moderate Access | 4,020.00 GB | 42.72 months | 43 |
| High Access | N/A | N/A | N/A |

The Moderate Access crossover occurs beyond the original
36-month projection period.

### Cumulative Costs

| Scenario | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $749.31 | $884.70 |
| Moderate Access | $749.31 | $985.33 |
| High Access | $749.31 | $1,236.90 |

Although Infrequent Access becomes cheaper in month 31 under
the Low Access scenario, Standard remains the least expensive
fixed storage alternative over the entire 36-month period.

## Project Structure

```text
cloud-storage-cost-modeling/
├── data/
│   ├── r2_pricing.csv
│   └── business_scenarios.csv
├── docs/
│   ├── cloud_storage_model.mwb
│   ├── project_workflow.mmd
│   └── runbook.md
├── figures/
├── sql/
├── src/
│   ├── database.py
│   ├── load_pricing.py
│   ├── load_scenarios.py
│   ├── models.py
│   ├── generate_projections.py
│   └── visualize_models.py
├── tests/
│   └── test_models.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Mathematical Validation

Nine automated unit tests validate the seven mathematical
functions, including numerical results, piecewise boundaries,
operation billing, and logarithmic break-even calculations.

Run the tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

## Reproducibility

For complete setup and execution instructions, see the
[Project Execution Runbook](docs/runbook.md).

The project uses reusable Python functions, structured CSV
inputs, parameterized SQL statements, and transactional
database loading.

Dependencies are recorded in `requirements.txt`.

Database credentials must be configured locally using
`.env.example` as a template. Actual credentials are excluded
from version control.

## Limitations

- Business data and growth assumptions are fictional.
- Pricing and retrieval rates remain constant throughout the model.
- Storage and retrieval billing-unit rounding is excluded.
- Early deletion fees, taxes, and additional services are excluded.
- The model compares fixed storage alternatives without migration.

The results represent mathematical projections rather than
actual Cloudflare invoices.

## Data Source

Cloudflare R2 Pricing Documentation:

https://developers.cloudflare.com/r2/pricing/

## Author

**Cristhian Guido Lorentzen Burgos**

Honors Independent Study Project  
MAC 1105 - College Algebra  
Santa Fe College  
Fall 2026
