# Phase 7 · Student academic stress analysis

[All 13 tests](results/associations.csv) · [Counts behind the displays](results/groups.csv) · [ClickHouse SQL](analysis.sql)

## Which findings are ready to present?

**Start with competition in the original undergraduate survey.** Among those who rated competition 4–5, 44 of 58 (75.9%) chose academic stress 4 or 5. Among those who rated competition 1–2, 5 of 17 (29.4%) did so. This 46.5 percentage point gap describes the observed groups. The rank correlation uses the original five competition ratings and five stress ratings. Its estimate was 0.426, with a 95% bootstrap interval from 0.242 to 0.593. The corresponding effects for academic pressure at home (0.440) and peer pressure (0.409) were similar. The review did not test whether one correlation exceeded another.

Of the 100 undergraduates, 62 rated academic stress 4–5. The median was 4. The three coping groups had similar 4–5 shares of 40/65, 13/20 and 9/15. These describe a reported choice, with no evidence that one strategy worked better. Study setting had 99 complete pairs. The 4–5 shares differed descriptively, from 25/49 for a peaceful environment to 24/32 for a disrupted environment. The overall comparison had a Holm-adjusted p of 0.811. Keep the uncertainty visible. [A group counts](results/groups.csv)

**Sleep quality and sleep duration answered different questions.** Survey C's current stress rating was 4 or 5 for 79/300 students. The shares were 8/26 for poor sleep, 38/115 for average sleep and 33/159 for good sleep. On the complete scale, moving from poor toward good sleep quality was weakly associated with lower current stress rankings (rho −0.162, individual 95% interval −0.273 to −0.047, adjusted p 0.044). The poor and average groups show why a perfectly steady pattern would overstate the finding. Hours of sleep had a much smaller rank correlation (−0.042). The duration result does not establish an absence of any relationship, especially for a curved pattern.

**Workload depends on how it is asked.** In EduMind, 454/847 agreed that the curriculum was excessive and 378/847 agreed that assignments were excessive. In C, feeling overwhelmed by workload showed little evidence of a consistent ordered relationship with current stress (rho 0.090, adjusted p 0.843). The daily academic activity bands also showed little ordered association (rho 0.050). B's native assignment load, hours of study, sleep duration, family support and peer pressure remain available in the CSV results as descriptive distributions. [Item-level agreement](results/edumind_items.csv) · [41 question distributions](results/distributions.csv)

**Academic program and academic year have different interpretations.** C's seven program groups differed in current stress ranks (Kruskal–Wallis H = 37.378, six degrees of freedom, rank effect H / 299 = 0.125, adjusted p < 0.001). This omnibus test cannot identify a particular program. The year-of-study associations were close to zero for C's current stress and D's exam-stress agreement. A rank trend can miss a nonmonotonic pattern. In D, agreement ranged from 52.0% in year 4 to 63.3% in year 2. The department mix is highly concentrated, with 730/847 in Computer Science & IT.

## Survey boundaries

| Panel | Evidence and valid questions | Limits |
|---|---|---|
| A · Original | 100 explicitly undergraduate submissions. A09 is the native 1–5 academic stress index. | One A05 blank. Counts keep reported refusals separate. The endpoint descriptions are incomplete. |
| B · University stress | 3,000 author-described undergraduates. Context distributions only. | B17 and B18 are held. The example formula reproduces 7/3,000 scores. Testing workload, anxiety or support against that score risks a mathematical dependency. |
| C · Current stress | 300 author-described undergraduates. C09 is current stress on a recorded 1–5 scale. | Current and academic stress use different wording. The recall period and precise anchors are unverified. |
| D · EduMind | 847 explicit undergraduates. D62–D79 are distinct agreement items. D78 concerns exam stress. | Keep agreement in the original direction. D62–D66 have a reversal flag for future scoring. No total, clinical cutoff or item-versus-total test is used. |
| E and F | No eligible analytical answers. | E contributes only seven explicit graduate exclusions in the ledger. F lacks undergraduate evidence. |

The four samples describe 4,247 eligible survey submissions. They do not identify a common population or a unique set of students across studies. No cross-survey person linkage or common stress scale is assumed. The percentages picking 4–5 are display conventions. They cannot be interpreted as clinical prevalence or as a CADT estimate. See the [source attribution and release URLs](../profiling/inventory.csv), [mapping decisions](../harmonization/compatibility.csv) and [field wording](../harmonization/dictionary.csv).

## How the calculations work

1. **Read a consistent version.** [extract.py](extract.py) checks the Phase 5 pointer, runs the 27 Phase 4 comparisons and queries that same ClickHouse Local directory. [analysis.sql](analysis.sql) reads native counts, question metadata, denominators and within-release response frequencies. It joins on release and submission together. Only aggregate count tables cross the WSL process boundary. Small interior cells exist briefly in memory for the calculations.
2. **Check denominators.** For every exposure, compare its cross-tab margins with the native distributions, then compare its pair count with the valid count. Pairwise analysis preserves A05's 99 responses. Answers that match someone else's remain separate. Each selected response uses the valid denominator for that item and panel. [13 pair checks](results/pair_checks.csv)
3. **Keep the scale.** A03, A04, A08 and the 1–5 outcomes increase in numeric code order. C12 runs Never through Always. C15 runs Low to High. C17 and C24 follow the hours bands as recorded, with no midpoints. C19 runs Poor, Average, Good. Study year runs from 1 to 4. D78 runs Strongly disagree through Strongly agree. Item ranks retain ties.
4. **Estimate association.** Ten ordinal comparisons use Spearman rho with marginal midranks. Three unordered comparisons use tie-corrected Kruskal–Wallis H on outcome ranks. The nominal effect is H / (n − 1), the fraction of sample rank variation between groups. Do not compare its magnitude with signed rho. All tests use native responses before the display groupings.
5. **Quantify uncertainty.** Within each survey-specific table the program draws 199,999 random tables under independence at fixed margins. It counts two-sided absolute correlations or upper-tail H values at least as extreme as observed. Each Monte Carlo p is (extreme + 1) / 200,000. Holm adjustment spans all 13 exploratory comparisons, including the original project's factors. The study was exploratory. These tests were not preregistered.
6. **Check interval estimates.** Each correlation has a pointwise percentile interval from 9,999 resamples of paired responses using their joint frequencies. The program rebuilds tied ranks for every draw. The random seed is 230701 plus 100 times the ASCII code of the release letter plus the column number. The random tables are intermediate calculations and never enter the response ledger. [Run parameters and data hashes](results/run.json)
7. **Limit disclosure.** The displayed count and its complement must each reach five in every released split. Combine adjacent low ratings of 1 and 2 in A08 and A09. Show A03, A04 and A08 in three bands for comparison. Withhold the C07 split and both C17 outer-band outcome shares so a small value cannot be recovered by subtraction. The tests still use all valid pairs. Keep future private exports restricted because small aggregate categories can remain sensitive.

These unadjusted associations assume independent submissions and exchangeability for the permutation tests. Multiple testing correction addresses the number of tests. It does not address overlapping recruitment networks, program mix, prior exploration of the original sample, unmeasured confounding or selection into a voluntary survey. The sources are cross-sectional. No causal inference, diagnostic assessment, regression prediction or machine learning was performed.

## Reproduce on the installed laptop

Open the project root on D in PowerShell. Close other ClickHouse Local sessions that hold the active path. Confirm PostgreSQL is available before refreshing the results. Run [run.cmd](run.cmd) or use the commands below in order.

~~~powershell
py -B analytics/analysis.py
py -B analytics/verify.py
~~~

The analytical controller uses the local Windows Python environment, the packages in [requirements.txt](requirements.txt) for data and statistical analysis. The WSL subprocess uses the project environment already installed on D. The standalone SQL is intended for the approved warehouse. Run through the controller to keep intermediate response tables private. [Verification](verify.py) independently reads the original pinned files, reproduces the 13 statistics using SciPy on the approved panels, checks the 41 display splits and 41 item profiles and checks analytical CSV schemas. The default workflow has 19 data/statistical checks. [Independent audit](results/independent_checks.csv) · [Warehouse audit](results/warehouse_checks.csv)

**Phase boundary.** The output is an executed, reviewed analysis for the current warehouse version. Airflow scheduling and data loading continue under the existing Phase 6 DAG. These analysis files refresh when the commands above run. Phase 8 can use the released aggregate tables after verifying the snapshot ID and the count rules.


## Presentation outputs

Use the notebook, analytical CSVs and Streamlit dashboard. The default launcher and Airflow refresh run analysis and independent validation, without creating PDF/XLSX reports. Legacy export helpers run only when explicitly invoked and write under .runtime/exports/phase7; optional document verification uses the --documents flag.
