# Cloud Storage Cost Modeling

**Engineering Economics & Quantitative Decision Support**

A Python and MySQL analytical system that models exponential data growth, evaluates alternative cloud storage costs, and identifies financial break-even thresholds under different business retrieval scenarios.

## Project Overview

A hypothetical small business stores historical records, transaction data, application backups and operational reports. It expects its storage needs to grow by 5% each month. Should it pay more per GB for Cloudflare R2 Standard or accept retrieval and request charges in exchange for a lower storage rate with Infrequent Access (IA)?

**Standard costs less over three years in every modeled scenario.** At 5% retrieval, IA first wins the monthly comparison in month 31. Choosing IA from the start still costs **$135.39 more** over 36 months.

This Honors Contract case study connects an industrial engineering decision about competing cost structures with a reproducible data pipeline. Python models the workload, MySQL preserves the inputs and results, and SQL and Matplotlib show how the decision changes with time and usage.

### Contents

1. [Project Overview](#project-overview)
2. [Research Question and Objectives](#research-question-and-objectives)
3. [Key Findings](#key-findings)
4. [Technology Stack](#technology-stack)
5. [Data Sources and Model Assumptions](#data-sources-and-model-assumptions)
6. [System Architecture](#system-architecture)
7. [Database Architecture](#database-architecture)
8. [Mathematical Modeling](#mathematical-modeling)
9. [Python Implementation](#python-implementation)
10. [SQL Analytical Queries](#sql-analytical-queries)
11. [Results and Business Interpretation](#results-and-business-interpretation)
12. [Testing and Technical Verification](#testing-and-technical-verification)
13. [Repository Structure](#repository-structure)
14. [Reproducibility](#reproducibility)
15. [Limitations](#limitations)
16. [Supporting Documentation and Academic Context](#supporting-documentation-and-academic-context)

## Research Question and Objectives

**How does the fraction of stored data retrieved each month affect which storage class is more economical as the business grows?**

- Project average monthly storage from a common starting volume.
- Hold request counts constant to isolate the effect of retrieval on monthly costs.
- Find the storage volume at which the two bills are equal and the first whole month in which IA costs less.
- Compare the total cost of keeping each class for the full 36 months.

## Key Findings

Storage grows from **500 GB to 2,895.91 GB**. Only the Low Access workload reaches its crossover during the projection.

| Monthly retrieval | First cheaper IA month | Lower-cost class over 36 months |
|---|---:|---|
| Low Access · 5% | 31 | Standard |
| Moderate Access · 25% | 43, extrapolated | Standard |
| High Access · 75% | None | Standard |

The [financial results](#results-and-business-interpretation) compare the final monthly bill with the cost of the entire commitment.

## Technology Stack

| Technology | Role |
|---|---|
| Python 3.13, `csv`, `Decimal` | Parse inputs, calculate costs and solve crossover equations |
| MySQL, MySQL Workbench | Define relationships, enforce constraints and analyze projections |
| MySQL Connector/Python, `python-dotenv` | Connect using local settings and bind SQL parameters |
| Matplotlib | Generate six analytical charts interactively or in batch |
| `unittest`, `unittest.mock` | Test financial results, validation, persistence calls and rendering offline |

## Data Sources and Model Assumptions

The [pricing CSV](data/r2_pricing.csv) holds tariffs and allowances. The [business scenario CSV](data/business_scenarios.csv) holds hypothetical usage. The equations live in Python, so the same calculation can evaluate different inputs within the supported model. The pipeline reads the inputs loaded into MySQL.

### Pricing snapshot

The academic report cites [Cloudflare R2 pricing documentation](https://developers.cloudflare.com/r2/pricing/) dated **October 30, 2026**. The actual date the rates were collected has not been independently established. The following USD rates describe the modeled snapshot and may differ from current prices.

| Pricing parameter | Standard | IA |
|---|---:|---:|
| Storage per GB-month | $0.015 | $0.010 |
| Free storage per month | 10 GB-month | 0 |
| Class A per million requests | $4.50 | $9.00 |
| Free Class A requests per month | 1,000,000 | 0 |
| Class B per million requests | $0.36 | $0.90 |
| Free Class B requests per month | 10,000,000 | 0 |
| Retrieval per GB | $0.00 | $0.010 |
| Egress per GB | $0.00 | $0.00 |
| Minimum storage duration | 0 days | 30 days |

### Hypothetical workload

All three scenarios start at **500 GB**, compound at **5% per month** for **36 months**, and generate **100,000 Class A** and **1,000,000 Class B** requests each month. The projected volume approximates average storage for that month.

Retrieval is a fraction of stored volume, independent of the number of requests. At 500 GB, Low Access retrieves 25 GB (5%), Moderate Access retrieves 125 GB (25%) and High Access retrieves 375 GB (75%). The retrieved volume grows with storage even though each fraction stays constant.

## System Architecture

![Technical workflow from two CSV inputs through validation, MySQL, Python cost models and verification to SQL reports and six charts](figures/project_workflow.png)

1. **Ingest.** Python validates the pricing and scenario CSVs, then inserts or updates rows in two MySQL input tables.
2. **Calculate.** The generator reads both tables. For each scenario and class, it applies the growth and cost functions from month 0 through month 36.
3. **Persist.** The generator prepares the full batch in memory and replaces the previous projections in one transaction.
4. **Verify.** A read-only check recomputes expected records from the current database inputs and compares keys and values with stored rows.
5. **Analyze and visualize.** SQL compares prices and financial outcomes. Matplotlib independently reads and verifies the projections before drawing the charts.

The automated suite checks these components separately from the execution sequence. See the [architecture guide](docs/architecture.md) for the full data flow.

## Database Architecture

![Database entity-relationship diagram showing pricing and scenarios as parents of monthly projections, with keys and MySQL column types](figures/database_erd.png)

| Entity and schema | Primary key | Purpose |
|---|---|---|
| [storage_pricing](sql/03_create_storage_pricing.sql) | `storage_class` | One tariff and allowance schedule per class |
| [business_scenarios](sql/04_create_business_scenarios.sql) | `scenario_id` | One set of growth, retrieval and request assumptions per unique scenario name |
| [monthly_projections](sql/05_create_monthly_projections.sql) | `scenario_id`, `storage_class`, `month_number` | One volume and cost breakdown per scenario, class and month |

Both parent tables have a one-to-many relationship with projections. Foreign keys require every projection to reference an existing scenario and storage class. The three-column composite key prevents duplicate observations while allowing both classes to be compared for the same month.

MySQL stores rates as `DECIMAL(10,4)`, growth and retrieval fractions as `DECIMAL(8,6)`, and projection values as `DECIMAL(18,6)`. `CHECK` constraints enforce positive growth parameters, bounded retrieval, nonnegative charges and volumes, and equality between the total and its four components.

The [database setup](sql/01_create_database.sql) and [account script](sql/02_create_user.sql) separate administration from application access. The dedicated account receives SELECT, INSERT, UPDATE and DELETE privileges on the project database. [database.py](src/database.py) loads local connection settings when opening a connection. The [data dictionary](docs/architecture.md#data-dictionary) describes each column.

## Mathematical Modeling

Let $x$ be average storage in GB for a month, $q$ the fraction retrieved that month and $t$ elapsed months. Costs are in USD. These equations simplify the [general Python models](src/models.py) using the original inputs. The [methodology](docs/methodology.md) gives the general formulas and derivations.

### Piecewise Standard storage cost

The first 10 GB-month are free. Standard also covers both request counts and charges nothing for retrieval under the snapshot. The monthly cost is therefore

$$
S(x)=
\begin{cases}
0 & 0\le x\le 10 \\
0.015(x-10) & x>10
\end{cases}
$$

![Standard cost stays at zero through 10 GB and rises by 0.015 USD per additional GB-month](figures/standard_storage_cost.png)

At the starting volume, Standard bills 490 GB-month for **$7.35**. The entire projected workload stays above the free allowance.

### Linear Infrequent Access cost

IA bills all stored GB and adds a retrieval charge on $qx$ GB. Each request class rounds up separately to the next million after allowances. The workload incurs one Class A block at $9.00 and one Class B block at $0.90 each month.

$$
I(x,q)=0.010x+0.010qx+9.90=0.010(1+q)x+9.90
$$

| Scenario | Monthly IA cost | Cost per additional stored GB-month |
|---|---|---:|
| Low Access | $0.0105x+9.90$ | $0.0105 |
| Moderate Access | $0.0125x+9.90$ | $0.0125 |
| High Access | $0.0175x+9.90$ | $0.0175 |

![Three IA cost lines start at the same monthly request charge and steepen as retrieval increases](figures/infrequent_access_cost.png)

All three lines start at **$9.90** because requests are held constant. At 75% retrieval, each extra stored GB already costs more than Standard’s $0.015 marginal rate.

### Exponential data growth

Each month adds 5% of the accumulated volume. Multiplying the previous volume by 1.05 gives

$$
D(t)=500(1.05)^t
$$

![Storage grows from 500 GB to 897.93 GB at month 12, 1,612.55 GB at month 24 and 2,895.91 GB at month 36](figures/exponential_data_growth.png)

The first month adds 25 GB. By month 36, the same growth rate has taken storage to **2,895.91 GB**, an increase of approximately 479.18%.

### Composite monthly cost functions

Substitute the projected volume $D(t)$ for $x$ in each cost function. For integer months 0 through 36, the workload stays above 10 GB, so the linear segment of Standard applies throughout.

| Alternative | Monthly cost as a function of time |
|---|---|
| Standard, all scenarios | $7.50(1.05)^t-0.15$ |
| IA, Low Access | $5.25(1.05)^t+9.90$ |
| IA, Moderate Access | $6.25(1.05)^t+9.90$ |
| IA, High Access | $8.75(1.05)^t+9.90$ |

![Monthly cost curves showing Low Access IA crossing below Standard between months 30 and 31 while the other IA curves remain above it](figures/composite_monthly_costs.png)

One Standard curve represents all scenarios because their growth and requests match and Standard retrieval is free. Only the Low Access IA curve falls below it within three years.

### Algebraic break-even analysis

Above the allowance, equate the monthly bills to find the storage threshold.

$$
0.015x-0.15=0.010(1+q)x+9.90
$$

$$
x^*=\frac{10.05}{0.005-0.010q}
$$

The numerator combines IA’s fixed request charge with the value of Standard’s allowance. The denominator measures how much less IA charges for each additional GB-month. The solver looks for a threshold **above 10 GB** with a positive denominator, where IA becomes cheaper as storage increases.

![Monthly cost intersections at 2,233.33 GB and 4,020 GB with the month-36 volume between them](figures/break_even_points.png)

For this snapshot, a crossover requires $0\le q<0.50$. At 50% retrieval the slopes are equal and IA costs $10.05 more above the allowance. At higher retrieval rates the gap widens. Within the allowance Standard costs zero. The threshold depends on these tariffs.

### Logarithmic break-even time

To find when the business reaches a crossover volume, set $D(t)=x^*$, divide by 500 and take logarithms.

$$
t^*=\frac{\ln(x^*/500)}{\ln(1.05)}
$$

![Continuous break-even times at 30.68 and 42.72 months, with dashed growth beyond the month-36 horizon](figures/break_even_times.png)

The continuous solution marks equal bills. The first cheaper whole month is the first integer month with storage **strictly above** the threshold. An exact tie at a whole month defers the advantage to the following month. The dashed extension shows why Moderate Access reaches its threshold only after the projection ends.

## Python Implementation

| Module | Responsibility |
|---|---|
| [database.py](src/database.py) | Open a MySQL connection and provide a connectivity check |
| [csv_validation.py](src/csv_validation.py) | Check headers, row widths, required names, duplicates, numeric domains and database precision |
| [load_pricing.py](src/load_pricing.py) | Validate class tariffs and load pricing by storage class |
| [load_scenarios.py](src/load_scenarios.py) | Validate usage assumptions and load scenarios by unique name |
| [models.py](src/models.py) | Evaluate growth, billing and crossover functions |
| [generate_projections.py](src/generate_projections.py) | Read inputs, build rounded records, refresh or verify stored projections |
| [visualize_models.py](src/visualize_models.py) | Validate shared chart assumptions and render six PNGs |

### From equations to functions

The seven calculation functions in [models.py](src/models.py) separate individual billing rules from the time series and the crossover calculation.

| Function | Model operation |
|---|---|
| `calculate_storage_volume` | Compound initial GB over elapsed months, including fractional time for plotting |
| `calculate_standard_storage_cost` | Apply the free allowance before charging for excess storage |
| `calculate_operation_cost` | Deduct free requests and bill whole million-request blocks |
| `calculate_infrequent_access_cost` | Return retrieved GB, storage, retrieval, both request charges and total cost |
| `calculate_monthly_projection` | Combine growth and class-specific charges at a valid integer month |
| `calculate_break_even_volume` | Intersect the two cost lines when IA has the lower slope and the intersection lies above the allowance |
| `calculate_break_even_time` | Solve the growth equation and check the first strictly cheaper month |

For example, the operation function uses integer arithmetic to round **up**. One request beyond a free allowance activates one block. Exactly one million billable requests still occupy one block.

```python
billable_requests = max(0, request_count - free_requests)

# Round billable requests up to the next million
billable_millions = (billable_requests + 999999) // 1000000
```

The logarithmic calculation uses the ratio of crossover volume to initial volume and the monthly growth factor.

```python
break_even_time = storage_ratio.ln() / growth_factor.ln()
```

### Precision and persistence

The model rejects non-finite values, negative quantities, invalid growth parameters and retrieval fractions outside zero through one. It computes charges from unrounded volumes using `Decimal`. The generator rounds volumes and each charge to six decimal places using `ROUND_HALF_UP`, then sums the four rounded charges.

Each loader binds values to parameterized SQL and uses `ON DUPLICATE KEY UPDATE` to refresh matching inputs. Each input batch has its own transaction. Projection replacement starts only after calculation succeeds. A failed or incomplete insert triggers rollback of the replacement, including the deletion of prior rows.

The `--verify` option compares fresh calculations with persisted records and detects missing, unexpected, duplicate or stale rows. It reads MySQL inputs, so CSV edits become visible only after ingestion. The plotter verifies projections before writing figures and supports `--no-show` for unattended runs.

## SQL Analytical Queries

[Script 06](sql/06_compare_storage_pricing.sql) organizes nine pricing parameters into rows. Conditional aggregation with `MAX(CASE WHEN ... END)` places Standard and IA values in adjacent columns for direct comparison.

### Projection coverage

The original inputs produce the following record counts, including the starting observation in each series.

| Scenario | Standard | IA |
|---|---:|---:|
| Low Access | 37 | 37 |
| Moderate Access | 37 | 37 |
| High Access | 37 | 37 |

**3 scenarios × 2 classes × 37 observations = 222 records.** Six month-zero rows describe starting conditions. The remaining 216 observations represent billed months.

### Monthly and cumulative comparisons

[Script 07](sql/07_analyze_monthly_projections.sql) joins the projection table to itself by scenario ID and month. Filtering each side to a different storage class creates 111 matched pairs. The three queries answer different questions.

1. **How large is the monthly difference?** Subtract IA from Standard. A positive value favors IA.
2. **When does IA first cost less?** Select the earliest month satisfying the strict inequality below.
3. **Which fixed choice costs less overall?** Filter to `s.month_number > 0`, sum each class’s monthly totals by scenario and compare the sums before rounding for display.

```sql
    MIN(
        CASE
            WHEN ia.total_monthly_cost < s.total_monthly_cost
            THEN s.month_number
        END
    ) AS 'First Cheaper Month'
```

The second query returns `NULL` for both Moderate and High Access. SQL sees only stored months. The mathematical model distinguishes a future crossover from a case with no positive crossover.

## Results and Business Interpretation

### Break-even comparison

| Scenario | Break-even volume | Continuous time | First cheaper IA month |
|---|---:|---:|---:|
| Low Access | 2,233.33 GB | 30.68 months | 31 |
| Moderate Access | 4,020.00 GB | 42.72 months | 43 |
| High Access | None | None | None |

Month 43 assumes unchanged growth and pricing beyond the original 36 months. It is excluded from the financial totals below.

### Month 36 costs

| Scenario | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $43.29 | $40.31 |
| Moderate Access | $43.29 | $46.10 |
| High Access | $43.29 | $60.58 |

### Cumulative costs, months 1–36

| Scenario | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $749.31 | $884.70 |
| Moderate Access | $749.31 | $985.33 |
| High Access | $749.31 | $1,236.90 |

**Standard is the least expensive fixed storage alternative in all three scenarios.** In Low Access, IA costs $2.98 less in month 36. Its six lower bills from months 31 through 36 do not recover the premium paid in the first 30 months. A decision based only on the final bill would select the more expensive three-year option.

## Testing and Technical Verification

The [40 automated tests](tests/) passed in three setups during Phase 4 verification. These were the development environment, a fresh virtual environment and a minimal copy of tracked source, tests and data. The offline suite covers numerical boundaries, invalid CSVs, financial regressions, projection consistency, mocked transactions and temporary figure rendering.

Separate temporary verification harnesses exercised the following checks. The live database tests ran on an isolated MySQL 8.0.44 instance and are outside the default test suite.

| Check | Verified result |
|---|---|
| Independent financial calculation | 222 records × 7 numerical fields = 1,554 exact Decimal comparisons, zero discrepancies at six places |
| Database integrity | 14 live probes passed, covering keys, relationships, constraints and numeric limits |
| Recovery | Three live rollback scenarios preserved prior pricing, scenarios and projections |
| Repeatability | Repeating both loads and projection generation reproduced identical table contents |
| Visualization | Six figures regenerated and 1,939 sampled curve values matched the reference |

The fresh installation used cached wheels for all 13 pinned dependencies. External package-index availability was not independently verified. These checks cover the tested workloads and failure cases.

## Repository Structure

| Path | Contents |
|---|---|
| [data/](data/) | Pricing snapshot and three hypothetical scenarios |
| [src/](src/) | Seven Python modules |
| [sql/](sql/) | Five setup scripts and two analytical scripts |
| [tests/](tests/) | Five test modules and shared input fixtures |
| [figures/](figures/) | Six analytical charts, workflow and ERD |
| [docs/](docs/) | Technical guides, editable diagrams and MySQL Workbench model |
| [requirements.txt](requirements.txt) | Pinned Python packages |

## Reproducibility

From the repository root in Windows PowerShell, create a Python 3.13 environment and run the offline tests. These steps require no database connection.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For a full run, follow the [execution runbook](docs/runbook.md) to initialize a dedicated MySQL database, configure local credentials, load both CSVs and generate projections. **Generation replaces existing projections in a transaction.** On an already populated database, check consistency first with the read-only command.

```powershell
.\.venv\Scripts\python.exe src/generate_projections.py --verify
```

Run the analytical SQL scripts in Workbench. To regenerate the six charts without opening windows, use the command below. It overwrites their PNG files in `figures/`.

```powershell
.\.venv\Scripts\python.exe src/visualize_models.py --no-show
```

## Limitations

- Prices, growth, retrieval fractions and monthly request counts stay constant. The model does not capture seasonal demand or pricing changes.
- Projected volume approximates average monthly usage. The model rounds operation blocks and stored financial values but omits provider-specific storage and retrieval billing-unit rounding.
- Objects are assumed to satisfy minimum storage duration, and bucket usage stays within the free allowance. Egress and minimum duration are stored as reference fields. The calculation excludes early deletion fees, taxes and other services.
- The model sums nominal monthly costs without discounting or migration. It compares fixed choices and cannot establish an optimal switching date. All results are estimates for hypothetical workloads.

## Supporting Documentation and Academic Context

- [Methodology](docs/methodology.md) covers general equations, variable definitions and six-decimal financial results.
- [Architecture](docs/architecture.md) describes the execution sequence, data dictionary and validation controls.
- [Runbook](docs/runbook.md) provides Windows setup, expected outputs and troubleshooting.
- [Workflow source](docs/project_workflow.mmd), [ERD source](docs/database_erd.mmd) and [MySQL Workbench model](docs/cloud_storage_model.mwb) support technical review.

**Cristhian Guido Lorentzen Burgos** developed the original study as a Fall 2026 **Honors Contract** for MAC 1105, College Algebra, at Santa Fe College. The repository extends the original algebraic analysis with repeatable ingestion, financial regression tests and live database verification.
