# Cost model and financial interpretation

The decision is whether to hold a growing workload in Standard or Infrequent Access (IA) for 36 months. The analysis asks when IA first has a lower monthly cost and which fixed choice minimizes total charges. All dollar amounts are USD.

## Inputs and units

The [scenario CSV](../data/business_scenarios.csv) fixes initial storage $D_0=500$ GB, monthly growth $g=0.05$ and horizon $H=36$ months. Monthly requests are $N_A=100{,}000$ and $N_B=1{,}000{,}000$. The fraction $q$ of stored data retrieved each month is 0.05, 0.25 or 0.75.

The [pricing snapshot](../data/r2_pricing.csv) supplies the following parameters for each class $c$.

| Parameter | Standard | IA |
|---|---:|---:|
| Storage $p_c$ (USD per GB-month) | 0.015 | 0.010 |
| Free storage $F_c$ (GB-month) | 10 | 0 |
| Retrieval $r_c$ (USD per GB) | 0 | 0.010 |
| Class A rate (USD per million) | 4.50 | 9.00 |
| Class B rate (USD per million) | 0.36 | 0.90 |
| Free Class A requests per month | 1,000,000 | 0 |
| Free Class B requests per month | 10,000,000 | 0 |
| Egress (USD per GB) | 0 | 0 |
| Minimum storage days | 0 | 30 |

Egress and minimum duration are stored as reference fields. The monthly functions do not compute egress or early deletion charges.

## From workload to monthly cost

At elapsed time $t$ in months, storage $x$ in GB and retrieved volume $V$ in GB are

$$
x=D(t)=D_0(1+g)^t=500(1.05)^t,\qquad V=qx.
$$

The [growth curve](../figures/exponential_data_growth.png) reaches 2,895.908068 GB at month 36. Monthly billing uses integer months. The continuous curve also supports fractional times for crossover analysis.

For operation type $k$ in A or B, let $f_{c,k}$ denote free requests and $a_{c,k}$ the rate per million. The monthly operation charge is

$$
O_c=\sum_{k\in\{A,B\}}a_{c,k}
\left\lceil\frac{\max(0,N_k-f_{c,k})}{1{,}000{,}000}\right\rceil.
$$

Each request type rounds up separately after its allowance. Standard covers both quantities. IA charges one block of each type, totaling $9.90.

[The Python models](../src/models.py) combine storage, retrieval and operation costs. With $S$ for Standard and $I$ for IA, the unrounded monthly functions are

$$
C_S(t,q)=p_S\max(0,D(t)-F_S)+r_S qD(t)+O_S
$$

$$
C_I(t,q)=p_I D(t)+r_I qD(t)+O_I.
$$

Standard storage is free through $F_S$ and linear in excess GB thereafter. IA requires zero free storage. Substituting only the original inputs gives these simpler functions of $x$.

$$
S(x)=0.015\max(0,x-10),\qquad I(x,q)=0.010(1+q)x+9.90.
$$

See the [Standard allowance](../figures/standard_storage_cost.png) and [IA cost slopes](../figures/infrequent_access_cost.png).

## Solving for the monthly crossover

Above the Standard allowance, the slopes are $m_c=p_c+qr_c$. The intercepts are $b_S=O_S-p_S F_S$ and $b_I=O_I$. Setting the two lines equal yields

$$
x^*=\frac{b_I-b_S}{m_S-m_I}
=\frac{9.90+0.15}{0.015-0.010(1+q)}
=\frac{10.05}{0.005-0.010q}.
$$

The solver requires $m_S>m_I$ and $x^*>F_S$. It searches only this segment for a threshold beyond which IA costs less. With the original prices, at 50% retrieval the lines are parallel and IA costs $10.05 more above 10 GB. At higher retrieval rates the gap grows. Below the allowance Standard costs zero. The 50% threshold depends on this pricing snapshot.

![Cost functions intersect at about 2,233 GB and 4,020 GB for Low and Moderate Access.](../figures/break_even_points.png)

For positive starting volume, growth and crossover volume, solve $D(t^*)=x^*$ using natural logarithms.

$$
t^*=\frac{\ln(x^*/D_0)}{\ln(1+g)}
$$

Equality is a tie. The model starts at the nonnegative floor of the continuous solution and advances until storage strictly exceeds the threshold. An exact tie at month 2 therefore makes month 3 the first cheaper month.

| Scenario | Break-even GB | Continuous time (months) | First cheaper IA month |
|---|---:|---:|---:|
| Low Access | 2,233.33 | 30.675085 | 31 |
| Moderate Access | 4,020.00 | 42.722322 | 43 |
| High Access | No positive crossover | None | None |

Month 43 is an extrapolation beyond the 36-month series. The [time plot](../figures/break_even_times.png) extends the growth curve to show it. The SQL monthly comparison can only find crossovers in stored months.

## Billing precision and results

[Projection generation](../src/generate_projections.py) uses Decimal arithmetic. It computes charges from unrounded volumes, then stores volumes and each of the four charges at six decimal places using `ROUND_HALF_UP`. The monthly total $M_c(t)$ sums the rounded storage, retrieval, Class A and Class B charges. The algebraic crossover uses unrounded functions.

The [SQL analysis](../sql/07_analyze_monthly_projections.sql) sums $T_c=\sum_{t=1}^{36}M_c(t)$ before rounding for display. Three scenarios × two classes × 37 observations yield 222 records. Six month-zero observations describe starting conditions, leaving 216 billed observations.

| Scenario | Standard month 36 | IA month 36 | Standard months 1–36 | IA months 1–36 |
|---|---:|---:|---:|---:|
| Low Access | $43.288621 | $40.307035 | $749.311040 | $884.697733 |
| Moderate Access | $43.288621 | $46.098851 | $749.311040 | $985.325868 |
| High Access | $43.288621 | $60.578392 | $749.311040 | $1,236.896220 |

Low Access IA costs $2.981586 less in month 36. Its lower charges in months 31–36 do not recover the earlier premium. Over the full horizon IA costs $135.386693 more for Low Access, $236.014828 more for Moderate Access and $487.585180 more for High Access.

**Standard is the least expensive fixed choice in all three scenarios.** This comparison assumes constant prices, growth, request counts and retrieval fractions. It sums nominal charges without discounting and excludes taxes, additional services, migration and provider-specific storage or retrieval billing-unit rounding. It does not establish when switching classes would pay off.
