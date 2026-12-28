# Student academic stress | Phase 1 review

**Decision for review.** Keep the original undergraduate survey as the benchmark. Add the 300-row sleep survey for lifestyle questions, with a separate current-stress outcome. Treat the 3,000-row release as a priority source for engineering and workload descriptions, with a scoring hold. Promote EduMind's 847 undergraduates to the academic-item analysis. Defer the Iraq survey and exclude the Kaggle stress classes from the primary undergraduate dashboard.

The six primary files contain 6,150 records before filtering. This number measures input volume. There is no defensible combined stress rate or verified count of unique people across studies. The student’s CADT affiliation provides the project context. These files do not establish a CADT sample or a population estimate for Cambodia.

## Comparison of the six releases

Each row describes one principal response file. Reported sizes come from the release or supplied project. Observed sizes, categories and quality counts come from the downloaded files. See [inventory](inventory.csv) for authors, version dates, licenses, paths and primary release links, and [column profiles](columns.csv) for the original headings and ranges.

| Source | Reported / observed rows × fields | Recruitment and degree evidence | Stress measure in the file | Useful coverage and decision |
|---|---|---|---|---|
| A · Student Academic Stress, Kaggle v2, MIT | 140 / 140 × 9 | Voluntary Google Forms outreach through social media, student groups and direct contact. Explicit stage gives 100 undergraduate, 29 high school, 11 postgraduate. Geography unverified. | One self-rated academic stress index, observed 1–5. No validated clinical cutoff supplied. | **Anchor.** Peer and home pressure, competition, environment, coping and a combined habits question. Keep the full archive and use 100 for the undergraduate baseline. |
| B · University Student Stress, Mendeley v1, CC BY 4.0 | 3,000 / 3,000 × 18 | Bangladesh, public/private/national universities. Authors report 3,710 emailed Google Form invitations and 3,000 complete undergraduate responses. No per-row degree field. | Derived score −9 to 33, followed by Low, Medium or High. Generation example conflicts with the data. | **Include with restrictions.** Study hours, attendance, assignment load, exams, peer pressure, family support, screen time and sleep. Useful for validating imports and examining exposures. Resolve score provenance before substantive outcome comparisons. |
| C · Academic Stress, Sleep Quality and Lifestyle, Mendeley v1, CC BY 4.0 | 300 / 300 × 31 | Digital cross-sectional university survey. Publisher describes undergraduates, years 1–4. Daffodil International University affiliation in Bangladesh. Recruitment institutions and degree status per row need confirmation. | Current_stress_level, observed 1–5 ordinal. The field and dictionary say current stress. Academic context alone does not establish identical wording to A. | **Include separately.** Sleep duration and quality, workload, focus, financial stress, support, discipline, CGPA and missed classes. Label the cohort as publisher-reported. |
| D · EduMind, Mendeley v2, CC BY 4.0 | 1,000 / 1,000 × 95 | Supervised online cross-sectional survey in Bangladesh. 847 explicitly undergraduate and 153 postgraduate. | 18 five-category agreement items. Codebook marks AS_01–AS_05 for reversal. No released total among the 95 columns. | **Include undergraduate items.** Strong coverage of workload, parental expectations, competition, exams and procrastination. Defer scoring until instrument and coding review. |
| E · University of Anbar, Mendeley v2, CC BY 4.0 | 610 / 610 × 19 raw | Questionnaire at one Iraqi university. Stages 1–4 contain 603, plus six master's and one doctoral student. Sampling frame unclear. | 15 frequency items from Never to Always. Encoded 1–5. A separate cluster assignment comes from K-means. | **Reserve for a separate item study.** Confirm stage semantics before eligibility. Includes exam anxiety, study pressure, financial burden, isolation and sleep. |
| F · Student Stress Factors, Kaggle v1, Apache 2.0 | Approximately 1,100 / 1,100 × 21 | Dataset card describes student factors. Recruitment, degree stage, geography and measurement protocol cannot be established from this release. | Numeric classes 0, 1, 2. No verified classification rule, academic specificity or severity anchors. | **Exclude from the primary study.** Workload, peer pressure, bullying, sleep quality and psychological variables are interesting, but eligibility and outcome construction are unresolved. |

## Review of the earlier project

The two local ZIP copies had identical SHA-256 values. Each of the four extracted members matched the corresponding existing file byte for byte. A direct comparison against the Kaggle v2 CSV produced the same SHA-256. That release and the submitted CSV represent one survey. The Kaggle card describes eight fields while the delivered CSV includes nine with Timestamp. The original notebook, report and slides are private project materials. The CSV's MIT listing applies to the Kaggle release.

I inspected 40 notebook cells and the text of the six-page report and 15-slide presentation. The notebook uses Pandas, NumPy, Matplotlib and Seaborn. It checks types, missingness, duplicates and categories, filters the exact undergraduate label, drops the timestamp, renames fields and fills blanks with column modes. Its charts and group means compare stress across pressure ratings. I independently reproduced the following results from the CSV without running the notebook or changing any responses.

| Undergraduate baseline | Result |
|---|---|
| Stage restriction | 100/140, or 71.4%. One missing study-environment response falls in this group. |
| Stress ratings from 1 through 5 | 4, 8, 26, 39 and 23 responses. Median 4, mean 3.69. Ratings 4–5 account for 62/100. |
| Coping choices | 65 chose analysis, 20 emotional breakdown and 15 social support. These are reported choices, with no effectiveness measure. |
| Competition ratings 1 → 5 | Mean stress 1.00 → 4.33, based on 4 and 15 responses at those endpoints. |
| Peer pressure ratings 1 → 5 | Mean stress 2.57 → 4.50, based on 7 and 12 responses. |
| Home pressure ratings 1 → 5 | Mean stress 3.14 → 4.42, based on 14 and 19 responses. Rating 2 has mean 3.05, below rating 1. |

The slides summarize the stage counts correctly. The original mode fill assigns Peaceful to the missing answer. Retain the blank and use 99 valid environment answers in the undergraduate analysis. The stress denominator remains 100. Seven excess answer patterns recur after removing timestamps. All 140 timestamps differ. Identical choices can come from different people.

The report's largest endpoint difference is reproducible. Its lowest competition group has only four respondents. Present counts with distributions and describe associations. Keep the 1–5 response ordinal, treat the means as a historical comparison, and avoid claiming that competition caused stress or had the strongest independent effect. Timestamps cover July–August 2025 and identify submission time. They cannot establish a longitudinal trend.

## Measurement and data-quality findings

**B · Score provenance.** The raw export has 3,000 rows and 19 columns. After excluding the timestamp, all 54,000 values match the released table in order after trimming. This is a comparison of two representations of the same survey. The raw header contains damaged characters and already contains the score and class. The supplied cleaning script expects simplified names absent from the raw header. The file named as a scoring notebook contains a Word document internally. Its example uses exam frequency, assignment load, anxiety, peer pressure, screen time, sleep and family support. Recalculating the expression matched 7/3,000 scores within 0.000001. The example bins also omit the 137 scores at or below zero. Observed labels agree exactly with ≤10 Low (1,243), 11–20 Medium (1,431) and ≥21 High (326). These are observed boundaries. Request the definitive formula, rounding, questionnaire and label rules. Never present association with possible inputs as independent evidence for this outcome.

**C · Interpretation.** The file has 300 unique Q numbers and 300 distinct profiles after omitting the number. Years 1–4 have 20, 85, 104 and 91 rows. Ratings 1–5 have counts 105, 46, 70, 38 and 41. The reported 26.33% reproduces as 79/300 for ratings 4–5. Avoid clinical wording until anchors are available. Sleep quality has 159 Good, 115 Average and 26 Poor. The bundled summary refers to an earlier workbook name. The dictionary mentions an uppercase NO variant, while the released awareness field contains Yes and No only. The skipped-class item combines poor sleep and stress in its wording. It cannot isolate the role of either factor.

**D · Instrument controls.** The v2 archive labels its internal folder v1.0. Preserve both labels. The CSV and workbook agree cell by cell after string conversion and all 18 academic headers match the codebook. The release also includes a JSON representation. The academic responses use strongly disagree through strongly agree. The procrastination instrument has different anchors. Twenty excess academic response patterns occur in 1,000 rows, alongside zero repeated complete rows. Program labels contain whitespace variants. After trimming for inspection, 730 of 847 undergraduates fall in Computer Science & IT. Report that concentration when discussing generalizability. The questionnaire directly asks about pressure from parents and competition for grades. Both would be components of an 18-item score.

**E · Multiple representations.** The raw workbook includes four demographic fields. The 15 items reproduce the entire encoded workbook under Never=1 through Always=5. The clustering workbook contains the same matrix plus a derived class. Count this survey once. Two excess item profiles repeat. All 610 full raw rows are distinct. Stage numbers alone need confirmation before assigning undergraduate status.

**F · Label uncertainty.** Class counts are 373, 358 and 369 for codes 0, 1 and 2. All 1,100 predictor profiles are distinct. The file lacks degree, age and a questionnaire key. The card's broad description cannot establish an undergraduate cohort or whether the label was calculated from its features. Retain the release for provenance only.

**Checks across sources.** All primary files have zero repeated complete rows. Only A has a blank cell. These tests count exact rows and empty/whitespace fields. A category such as “prefer not to say” is an explicit answer. No reliable shared participant key exists. B, C and D may have overlapping recruitment networks, with no way to establish distinct individuals from these releases. The six primary files have distinct SHA-256 values. Avoid deduplicating by demographics, identical short answer vectors or row position.

## What can be compared

| Research question | Coverage | Boundary for Phase 2 |
|---|---|---|
| How do students rate stress? | A academic rating, C current rating, D agreement items, E symptom frequencies, B derived classes, F undocumented classes | Show distributions with source, wording, anchors and denominator. A rating of 4, an agreement code of 4 and a frequency of 4 answer different questions. |
| Workload and competition | A perceived competition, D competition and workload items, B assignment and exam measures, C frequency of overload, F study load | Compare themes and source-specific patterns. Hours, frequencies and agreement have different units. Guard against shared score components in B and D. |
| Peer and family context | A peer pressure and pressure at home, B peer pressure and family support, D parental expectations and competition, C general support and financial strain | Family support differs from pressure at home. Keep constructs and directions separate. |
| Environment, coping and sleep | A study setting and coping, B sleep hours, C sleep quality and duration bands, D sleep duration and procrastination, E study-related insomnia, F sleep quality | C supports the clearest sleep analysis. A supplies the direct coping question. Preserve duration bands, sleep quality and insomnia as different measures. |
| Academic groups | A stage, B university type, C discipline/year, D degree/department/year, E stage | Compare groups within their own survey. A postgraduate label, a year of study and an institution type have different meanings. |

## Lecturer's lab and implications for a 16 GB laptop

Reviewed the [reference repository](https://github.com/ChanthanDINA/loan-data-warehouse-cdc-hybrid/tree/8167c9cc9d58424d90619ed02bc40dce1d711cc9) at commit 8167c9cc9d58424d90619ed02bc40dce1d711cc9. The local clone is in reference/lab. This review covered source code and configuration. No lab services were launched.

| Evidence in the lab | How it works and what to carry forward |
|---|---|
| README, database/oltp_schema.sql and database/cluster | PostgreSQL separates customers, products, applications and status history. The cluster provides a primary with two standbys. Keep relational integrity and change history. One PostgreSQL instance is sufficient for small historical surveys. |
| docker-compose.yml and cluster Compose files | The application stack includes ClickHouse and initialization, a portal, Kafka, Connect, Kafka UI, a consumer and mail testing. PostgreSQL has separate cluster configuration. Start with batch services on the laptop, limit parallel processing and defer the streaming stack. |
| etl/run_etl.py | The job compares dimension state, resolves historical keys, uses source cutoffs and overlapping watermarks, reconciles deleted applications, records audits and commits PostgreSQL watermarks. A PostgreSQL rollback cannot undo ClickHouse inserts. A repeatable file fingerprint and measured rerun counts matter more than a timestamp for static releases. |
| warehouse/dw_schema.sql and analytical queries | Versioned dimensions and application state use ReplacingMergeTree. Creation and status events have distinct grains. A materialized view feeds monthly summaries and an audit table records execution. Establish response versus item counts before aggregation. Replayed inserts can inflate additive summaries before replacement. |
| cdc/connect, cdc/consumer/consumer.py and warehouse/cdc | Debezium reads PostgreSQL changes via pgoutput and sends selected tables to Kafka. The consumer inserts raw events, then commits offsets. A replay can repeat an event. Preserve a single writer for curated tables and distinguish replay from genuine submissions. Avoid sending personal survey details into a demonstration stream. |

For a lecturer demonstration, the most useful example is the Anbar release. Three workbooks describe the same 610 responses. Counting files as independent cohorts would yield 1,830 rows. A source manifest, a documented file role and a reconciliation check prevent that error. Banking workflows, replicated database administration and customer identity management add little to this question.

## Acquisition and reproducibility

All five requested releases were retrieved directly without authentication. Each source folder contains metadata and original downloads. The original ZIP and its four extracted files are private. The source check is recorded in reference/origin-check/metadata.json. The matching CSV SHA-256 is 9b50cb4d809c50b9434f16d893842ecbe80845e46fcc01226419d1f756b8ed04. All archives were checked against their extracted members, and publisher SHA-256 values were checked where present in file listings. The workbook contains aggregate counts and column profiles. Keep raw files, notebook outputs and PDFs out of public distribution. Credit each contributor in the inventory and retain the [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/) for Mendeley releases. Verify any additional consent or institutional requirements before redistribution.

To repeat a download manually, open its linked release below. On Mendeley select **Download All** for the stated version, or use the individual files in **Files**. On Kaggle choose the specified entry in **Versions**, sign in if prompted, and click **Download**. Keep each archive in its own source folder. Compare updated files with [the SHA-256 manifest](manifest.csv) before replacing a release. The original Kaggle source is a provenance check only.

- A ? [Student Academic Stress Real World Dataset, v2](https://www.kaggle.com/datasets/poushal02/student-academic-stress-real-world-dataset) ? Poushali Bhattacharyya ? MIT
- B ? [University Student Stress Dataset, v1](https://data.mendeley.com/datasets/rc5htd5dfr/1) ? Subrata Kumer Paul, Rakhi Rani Paul, Abu Saleh Musa Miah, Md. Ekramul  Hamid, Mirza A.F.M.  Rashidul Hasan ? CC BY 4.0
- C ? [Academic Stress, Sleep Quality, and Lifestyle Factors Among University Students: A Cross-Sectional Dataset, v1](https://data.mendeley.com/datasets/srd3wmjd4r/1) ? Shah Nawaz ? CC BY 4.0
- D ? [EduMind: An Open Survey Dataset on Big Five Personality Traits, Academic Stress, Academic Procrastination, and Academic Experiences among University Students in Bangladesh, v2](https://data.mendeley.com/datasets/738wrnc7j7/2) ? Md Masudul Islam, Mirza Niaz Morshed ? CC BY 4.0
- E ? [Student Psychological Stress Survey Dataset (University of Anbar, Iraq), v2](https://data.mendeley.com/datasets/428whwsk6c/2) ? Fatima Mukhtar  Hussen , Huda Muhannad  Ibrahim , Ahmed Adil Nafea ? CC BY 4.0
- F ? [Student Stress Factors: A Comprehensive Analysis, v1](https://www.kaggle.com/datasets/rxnach/student-stress-factors-a-comprehensive-analysis) ? Chhabii ? Apache 2.0

To reproduce profiling, open PowerShell in the project root and run `py profiling/profile.py` with pandas and openpyxl installed. The script reads local files and checks ZIP members and available publisher hashes. It regenerates [file inventory](inventory.csv), [field statistics](columns.csv), [low-cardinality counts](distributions.csv), [checks](checks.csv) and [manifest](manifest.csv). Duplicate counts represent occurrences beyond the first. Distinct trimmed counts are diagnostic. The raw files were kept intact. Profiles contain no row-level respondent exports. Avoid publishing rare demographic combinations from future analyses.

## Proposed Phase 2 for approval

1. **Set the cohort policy.** Use A's 100 and D's 847 explicit undergraduates. Flag B and C as publisher-described undergraduates. Confirm whether they may join the primary study as separate panels. Hold E's 603 numbered stages for verification and exclude its seven graduate responses. Keep F outside the undergraduate study.
2. **Build a source dictionary.** Record the precise item, version, language where known, recall period, units, level of measurement, anchors, direction, missing codes and derivation. Read D's codebook against its questionnaire before approving any scoring rule. Request clarification of B and C.
3. **Review compatibility question by question.** Identify direct, partial and incompatible matches. Record the raw value, proposed display label, evidence and any information lost. Start with study year, academic competition, home expectations and sleep. Require aligned wording and populations for numerical comparisons.
4. **Agree on quality and privacy rules.** Preserve missing responses, separate refusal from blank, flag candidate repeats and keep lineage within each release. Review small-cell suppression, timestamp exclusion and restricted access to health variables. Never link people by survey position.
5. **Return for sign-off.** Present the dictionary, mapping proposal, eligibility counts, scoring dependencies, decisions on repeated profiles and a list of permissible comparisons. Defer transformations, ingestion and platform development until approval.

The decision requested now is whether the primary presentation may include author-described undergraduate cohorts alongside explicitly verified cohorts in separately labelled panels. Under the stricter alternative, only A and D qualify immediately.


The CSV inventory, profiles, counts and manifest are the review artifacts. An explicitly rerun profiling workbook is kept under .runtime/exports/phase1, outside the submission.
