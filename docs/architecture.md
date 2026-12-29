# System architecture

Python scripts load validated CSV inputs into MySQL, calculate monthly projections and render figures. SQL queries compare the persisted results. The [runbook](runbook.md) gives the commands and the [methodology](methodology.md) defines the calculations.

![CSV ingestion, Python projections, MySQL verification and analytical outputs](../figures/project_workflow.png)

[Editable Mermaid workflow](project_workflow.mmd)

## Execution sequence

1. **Initialize MySQL.** [Scripts 01–05](../sql/) create the database, local account, grants and three tables.
2. **Load prices.** [load_pricing.py](../src/load_pricing.py) checks the two expected classes and supported allowances, then inserts or updates pricing by class.
3. **Load scenarios.** [load_scenarios.py](../src/load_scenarios.py) checks three named scenarios and retrieval fractions, then inserts or updates by unique name. MySQL assigns scenario IDs.
4. **Calculate projections.** [generate_projections.py](../src/generate_projections.py) reads both input tables and calls [models.py](../src/models.py) for each scenario, class and month from zero through the scenario horizon. The model module also solves break-even volumes and times.
5. **Replace results.** The generator prepares the batch before deleting prior projections. With autocommit disabled it deletes existing rows, inserts the batch with bound parameters and checks the inserted count. A successful refresh commits. An exception triggers rollback.
6. **Verify.** The independent `--verify` mode reads the current MySQL inputs and stored projections. It recomputes expected records, compares composite keys and exact field values, and reports missing, unexpected, duplicate or stale rows. It performs no writes. It cannot detect edits to CSVs that have yet to be loaded.
7. **Analyze.** [Query 06](../sql/06_compare_storage_pricing.sql) compares tariffs. [Query 07](../sql/07_analyze_monthly_projections.sql) pairs classes by scenario and month, reports Standard minus IA, finds the first strictly cheaper IA observation and excludes month zero from cumulative costs.
8. **Render.** [visualize_models.py](../src/visualize_models.py) checks shared growth, horizons and operations, verifies projections, and uses model functions and stored values to generate six PNGs. It requires free Standard retrieval for the shared curve. `--no-show` uses the Agg backend. Plotting is independent of running the SQL reports.

## Relational model

![Two parent tables each have a one-to-many relationship with monthly projections.](../figures/database_erd.png)

[Editable ERD](database_erd.mmd) · [Original MySQL Workbench model](cloud_storage_model.mwb)

Each projection references exactly one scenario and one price row. Each parent may have zero or many projections. The composite primary key `(scenario_id, storage_class, month_number)` prevents duplicate observations while allowing both classes and every month for the same scenario. With the original inputs each scenario has 74 observations and each class has 111.

### Data dictionary

All columns are required. The schema uses unsigned integers for counts and identifiers. Decimal precision and scale follow the SQL definitions.

| [storage_pricing](../sql/03_create_storage_pricing.sql) | MySQL type | Meaning |
|---|---|---|
| `storage_class` | VARCHAR(30) | Primary key |
| `storage_rate_per_gb_month` | DECIMAL(10,4) | USD per GB-month |
| `class_a_rate_per_million`, `class_b_rate_per_million` | DECIMAL(10,4) | USD per million requests |
| `retrieval_rate_per_gb`, `egress_rate_per_gb` | DECIMAL(10,4) | USD per GB |
| `free_storage_gb_month` | INT UNSIGNED | Monthly GB allowance |
| `free_class_a_requests`, `free_class_b_requests` | INT UNSIGNED | Monthly request allowances |
| `min_storage_days` | INT UNSIGNED | Minimum duration metadata |

| [business_scenarios](../sql/04_create_business_scenarios.sql) | MySQL type | Meaning |
|---|---|---|
| `scenario_id` | INT UNSIGNED | Auto-increment primary key |
| `scenario_name` | VARCHAR(50) | Unique label |
| `initial_storage_gb` | DECIMAL(12,4) | Starting GB |
| `monthly_growth_rate`, `retrieval_rate` | DECIMAL(8,6) | Monthly fractions |
| `projection_months` | INT UNSIGNED | Final month |
| `class_a_requests`, `class_b_requests` | INT UNSIGNED | Monthly request counts |

| [monthly_projections](../sql/05_create_monthly_projections.sql) | MySQL type | Meaning |
|---|---|---|
| `scenario_id` | INT UNSIGNED | Key part 1, foreign key to business_scenarios.scenario_id |
| `storage_class` | VARCHAR(30) | Key part 2, foreign key to storage_pricing.storage_class |
| `month_number` | INT UNSIGNED | Key part 3, zero denotes baseline |
| `storage_volume_gb`, `retrieval_volume_gb` | DECIMAL(18,6) | Monthly GB |
| `storage_cost`, `retrieval_cost`, `class_a_cost`, `class_b_cost` | DECIMAL(18,6) | Individual USD charges |
| `total_monthly_cost` | DECIMAL(18,6) | Sum of four rounded charges |

## Quality controls and boundaries

- [csv_validation.py](../src/csv_validation.py) checks ordered headers, row widths, required names, duplicates, finite numbers, unsigned bounds and exact fit in input decimal columns. Each loader binds SQL parameters and commits or rolls back its own batch.
- Model functions enforce positive growth inputs, nonnegative prices and quantities, retrieval fractions in [0, 1] and valid projection months. The generator checks output precision before persistence. SQL checks enforce nonnegative rates, volumes and costs, positive growth parameters, bounded retrieval and exact cost reconciliation.
- [database.py](../src/database.py) loads the local configuration only when opening a connection. The two loaders, generator and plotter close connections after use. Keep credentials out of version control.
- The [40 offline tests](../tests/) include independent financial expectations, monthly coverage, malformed CSVs, stale results and temporary chart rendering. Mocked connector tests check calls and cleanup. Confirm actual grants, constraints and transaction behavior separately on an isolated MySQL instance.
