# Project Execution Runbook

This document provides instructions for configuring and
reproducing the cloud storage cost modeling project.

## 1. Prerequisites

Install the following software:

- Python 3.13
- MySQL Server
- MySQL Workbench
- Git or GitHub Desktop

A local MySQL administrator account is required for the
initial database configuration.

## 2. Repository Setup

Clone or download the repository and open its root
directory in a terminal.

All Python commands in this document must be executed
from the repository root.

## 3. Python Environment Setup

Create a virtual environment:

```powershell
py -3.13 -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
python -m pip install -r requirements.txt
```

Verify the installed dependencies:

```powershell
python -m pip check
```

## 4. MySQL Database Setup

Open MySQL Workbench using an administrator connection.

Execute the following SQL scripts in order:

| Order | Script | Purpose |
|---:|---|---|
| 1 | `sql/01_create_database.sql` | Create the database |
| 2 | `sql/02_create_user.sql` | Create the project user and grant privileges |
| 3 | `sql/03_create_storage_pricing.sql` | Create the pricing table |
| 4 | `sql/04_create_business_scenarios.sql` | Create the scenarios table |
| 5 | `sql/05_create_monthly_projections.sql` | Create the projections table |

Before executing the user creation script, replace the
password placeholder in the Workbench editor with a
secure local password.

Do not save actual passwords in version-controlled
SQL files.

If the project user already exists, verify its password
and privileges before continuing. CREATE USER IF NOT EXISTS
does not update an existing account's password.

## 5. Environment Configuration

Create a local .env file using the provided template:

```powershell
Copy-Item .env.example .env
```

Configure the following variables in the local file:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=cloud_storage_user
DB_PASSWORD="YOUR_PASSWORD"
DB_NAME=cloud_storage_cost_db
```

Replace YOUR_PASSWORD with the password configured
during database setup.

The .env file must remain excluded from version control.

Do not overwrite an existing .env file containing valid
local configuration.

## 6. Database Connection Verification

Execute:

```powershell
python .\src\database.py
```

Verify that the connection uses the intended project
database and dedicated MySQL user.

## 7. Data Ingestion

Load the Cloudflare R2 pricing parameters:

```powershell
python .\src\load_pricing.py
```

Load the fictional business scenarios:

```powershell
python .\src\load_scenarios.py
```

Expected database records:

| Table | Records |
|---|---:|
| storage_pricing | 2 |
| business_scenarios | 3 |

## 8. Mathematical Model Validation

Execute the automated unit tests:

```powershell
python -m unittest discover -s tests -v
```

Expected result:

```text
Ran 9 tests

OK
```

All tests should pass before generating projections.

## 9. Generate Monthly Projections

Execute:

```powershell
python .\src\generate_projections.py
```

Expected projection records:

- 3 business scenarios
- 2 storage classes
- 37 monthly observations per combination
- 222 total projection records

Month 0 represents the initial baseline.

The projection script refreshes the existing calculated
records using a database transaction.

## 10. SQL Analytical Queries

Open the dedicated project connection in MySQL Workbench.

Select cloud_storage_cost_db as the default schema.

Execute the following analytical scripts:

- `sql/06_compare_storage_pricing.sql`
- `sql/07_analyze_monthly_projections.sql`

Verify the pricing parameters, monthly cost comparisons,
first cheaper months, and cumulative costs.

Expected cumulative costs over months 1-36:

| Scenario | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $749.31 | $884.70 |
| Moderate Access | $749.31 | $985.33 |
| High Access | $749.31 | $1,236.90 |

## 11. Generate Mathematical Visualizations

Execute:

```powershell
python .\src\visualize_models.py
```

Close each displayed graph to continue to the next one.

The following figures will be generated or updated
inside the figures directory:

- standard_storage_cost.png
- infrequent_access_cost.png
- exponential_data_growth.png
- composite_monthly_costs.png
- break_even_points.png
- break_even_times.png

The database ERD and technical workflow diagram are
maintained separately using MySQL Workbench and Mermaid.

## 12. Troubleshooting

### Missing Python Dependencies

Verify that the virtual environment is active and execute:

```powershell
python -m pip install -r requirements.txt
```

### MySQL Connection Error

Verify that:

- MySQL Server is running.
- The .env file exists.
- Database credentials are correct.
- The project user has the required privileges.
- The database and tables have been created.

### Missing Projection Records

Execute both data ingestion scripts before running
generate_projections.py.

### Incorrect or Outdated Results

Restore the original CSV input parameters and execute
the ingestion, projection, and visualization scripts again.

## 13. Reproducibility Notes

The original CSV inputs and recorded dependencies are
maintained in version control.

The mathematical calculations use Python Decimal to
maintain numerical precision.

The project uses fictional business parameters and a
snapshot of Cloudflare R2 pricing. Results represent
mathematical projections rather than actual invoices.

Database credentials and virtual environment files
must not be committed to GitHub.