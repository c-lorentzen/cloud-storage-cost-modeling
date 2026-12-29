# Cloud Storage Cost Modeling

**Engineering Economics & Quantitative Decision Support**

A Python and MySQL analytical system that models exponential data growth, evaluates alternative cloud storage costs, and identifies financial break-even thresholds under different business retrieval scenarios.

## Which storage class costs less over three years?

A hypothetical business stores 500 GB of data. Its storage needs grow 5% each month. If it chooses one Cloudflare R2 storage class for 36 months, does the lower storage rate of Infrequent Access (IA) offset its retrieval and request charges?

**Standard costs less over 36 months in all three scenarios.** At 5% retrieval, IA first beats Standard on the monthly bill in month 31. Choosing IA from the start still costs **$135.39 more** over three years.

| Monthly retrieval | First month IA costs less | Standard · 36 months | IA · 36 months |
|---|---:|---:|---:|
| Low Access · 5% | 31 | $749.31 | $884.70 |
| Moderate Access · 25% | 43 (extrapolated) | $749.31 | $985.33 |
| High Access · 75% | No crossover | $749.31 | $1,236.90 |

![Monthly costs over 36 months. Only Low Access IA falls below Standard, beginning in month 31.](figures/composite_monthly_costs.png)

By month 36, storage reaches **2,895.91 GB**. Standard costs **$43.29** that month, compared with **$40.31**, **$46.10** and **$60.58** for IA at 5%, 25% and 75% retrieval.

## Analytical approach and architecture

- **Model the workload.** Compound storage monthly while holding requests at 100,000 Class A and 1,000,000 Class B. Vary only the fraction of stored data retrieved.
- **Find the crossover.** Solve the cost equations above Standard’s free allowance, then use logarithms to find the first whole month with a strictly lower IA cost.
- **Compare fixed choices.** Python validates two CSVs and loads their records into MySQL. The model writes 222 projections in one transaction. SQL sums 216 billed observations across six series, excluding six month-zero baselines. Matplotlib renders six figures after checking stored results against fresh calculations.

### Technical reliability

Python 3.13 uses `Decimal` to round each charge to six places before summing. MySQL Connector/Python binds input values, and `python-dotenv` loads local connection settings. **40 offline tests using unittest** cover financial regressions, input validation, projection consistency, mocked transactions and figure generation. Live MySQL checks are separate.

## Quick start

From the repository root in Windows PowerShell, run the offline suite without configuring MySQL.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

To reproduce the database analysis and charts, follow the [execution runbook](docs/runbook.md).

## Explore the repository

| Path | Contents |
|---|---|
| [data/](data/) | Pricing snapshot and hypothetical business scenarios |
| [src/](src/) | CSV validation, loaders, models, projections and plotting |
| [sql/](sql/) | Five setup scripts and two analysis scripts |
| [tests/](tests/) | Five test modules and shared CSV fixtures |
| [figures/](figures/) | Six analytical figures, workflow and database diagram |
| [docs/](docs/) | [Methodology and detailed results](docs/methodology.md), [architecture and data dictionary](docs/architecture.md), runbook and diagram sources |

## Scope and origin

This case study holds pricing, growth and usage assumptions constant. It excludes migration, early deletion charges, taxes and additional services. The results are modeled costs for hypothetical workloads. They do not represent customer invoices or realized savings.

The [pricing CSV](data/r2_pricing.csv) is a modeled snapshot based on [Cloudflare R2 pricing documentation](https://developers.cloudflare.com/r2/pricing/). Rates may have changed.

**Cristhian Guido Lorentzen Burgos** developed the original case study as a Fall 2026 Honors Contract for MAC 1105, College Algebra, at Santa Fe College.
