# Reproducing the analysis on Windows

Use Windows PowerShell, Git and Python 3.13 with the Windows Python launcher. The offline suite needs only the Python dependencies. For the full pipeline, use MySQL Server with enforced CHECK constraints, MySQL Workbench and an administrator account for initial setup. Use a dedicated local instance for this exercise.

## 1. Prepare the repository

```powershell
git clone https://github.com/c-lorentzen/cloud-storage-cost-modeling.git
Set-Location cloud-storage-cost-modeling
```

If you already have a checkout, open PowerShell at its root. Run all remaining commands there. Create the virtual environment once.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Calling the interpreter directly avoids PowerShell activation-policy issues without changing Windows security settings. Expect `No broken requirements found.` and **40 tests** ending in `OK`. The tests use mock connections and temporary files. No database credentials are needed for this step.

## 2. Initialize MySQL

In Workbench, confirm the intended local server and run the following scripts in order as an administrator. The scripts use the fixed database name `cloud_storage_cost_db`. Existing tables are retained, so use a fresh instance if that name is already in use for other work.

| Script | Purpose |
|---|---|
| [01_create_database.sql](../sql/01_create_database.sql) | Create the project database |
| [02_create_user.sql](../sql/02_create_user.sql) | Create the local project account, grant SELECT, INSERT, UPDATE and DELETE, and display grants |
| [03_create_storage_pricing.sql](../sql/03_create_storage_pricing.sql) | Create the pricing table |
| [04_create_business_scenarios.sql](../sql/04_create_business_scenarios.sql) | Create the scenario table |
| [05_create_monthly_projections.sql](../sql/05_create_monthly_projections.sql) | Create the projection table and foreign keys |

For script 02, replace the password placeholder in an unsaved Workbench editor copy before executing it. Keep the tracked script unchanged. Creating an account with `IF NOT EXISTS` leaves an existing password unchanged.

## 3. Configure and verify the application connection

Create the local configuration only if it is missing.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

Edit the local file privately. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` to match the project account and schema. Keep the file out of Git. The connection helper gives local file settings precedence over existing environment variables.

```powershell
.\.venv\Scripts\python.exe src/database.py
```

Expect a successful connection message. Check the reported account and database locally before continuing. Use the dedicated account for subsequent Workbench queries.

## 4. Load the original inputs

```powershell
.\.venv\Scripts\python.exe src/load_pricing.py
.\.venv\Scripts\python.exe src/load_scenarios.py
```

Expect two pricing records and three scenarios processed. Each command inserts or updates matching rows in a separate transaction. It leaves unrelated rows in place. The generator expects exactly the original classes and scenario names.

## 5. Generate or verify projections

**For existing data, use read-only verification first.** It recalculates results from current MySQL inputs and compares every stored field by key. It does not reload CSV files or repair mismatches.

```powershell
.\.venv\Scripts\python.exe src/generate_projections.py --verify
```

**For initial generation or an intentional refresh**, confirm that existing projections may be replaced. The next command without a flag deletes all current projection rows and inserts the new batch within one transaction. It commits on success and requests rollback on failure. Run verification again afterward.

```powershell
.\.venv\Scripts\python.exe src/generate_projections.py
.\.venv\Scripts\python.exe src/generate_projections.py --verify
```

Expect `Monthly projections verified successfully.` and 222 records for two classes and three scenarios. Each series spans months 0–36. Six rows are baselines and 216 are billed observations.

## 6. Review the financial results

In Workbench, run [06_compare_storage_pricing.sql](../sql/06_compare_storage_pricing.sql) and [07_analyze_monthly_projections.sql](../sql/07_analyze_monthly_projections.sql) with the project connection. Review the tariff comparison, monthly charges, first cheaper IA months and cumulative totals.

Only Low Access returns a first cheaper month within the stored horizon (31). Moderate and High Access return NULL. The theoretical Moderate Access crossover at month 43 lies outside the stored series.

| Months 1–36 | Standard | Infrequent Access |
|---|---:|---:|
| Low Access | $749.31 | $884.70 |
| Moderate Access | $749.31 | $985.33 |
| High Access | $749.31 | $1,236.90 |

## 7. Generate figures

Choose one command. Both verify stored projections and write the six analytical PNGs to [figures/](../figures/), replacing existing versions. The workflow and ERD are maintained separately.

```powershell
# Interactive mode. Close each window to continue.
.\.venv\Scripts\python.exe src/visualize_models.py

# Noninteractive mode. Save all six figures without opening windows.
.\.venv\Scripts\python.exe src/visualize_models.py --no-show
```

Expect six save messages for `standard_storage_cost.png`, `infrequent_access_cost.png`, `exponential_data_growth.png`, `composite_monthly_costs.png`, `break_even_points.png` and `break_even_times.png`.

## Troubleshooting

| Symptom | Check |
|---|---|
| Missing interpreter or import | Check the repository root and Python 3.13 installation. Repeat the dependency commands using the virtual environment executable. |
| Connection or permission error | Confirm the server is running, the local configuration matches the project account, and script 02 granted access to the intended schema. |
| CSV validation error | Compare the named field, header order, row width and numeric precision with the [original inputs](../data/). |
| Missing or stale projections | Confirm the target database and inputs. Reload intended CSV changes, then use the deliberate refresh and verification procedure in step 5. |
| Shared curve validation fails | Compare growth, horizons and requests across scenarios and check that Standard retrieval is free. Review the [model assumptions](methodology.md) before regenerating. |
| Graph windows block execution | Use `--no-show` and verify that the figures directory is writable. |
