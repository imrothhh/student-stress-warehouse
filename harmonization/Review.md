# Student academic stress · Phase 2
## Which surveys can answer the same question?

**Use four separate survey panels.** A and D provide direct degree evidence for 947 undergraduate responses. B and C contribute 3,300 records whose undergraduate status rests on their authors' descriptions. Keep the evidence label visible whenever a result is shown. The 4,247 eligible records describe the scope of the proposed import. They cannot supply a single prevalence estimate.

For the presentation, start with one question from the original analysis. **How does reported competition relate to the academic stress rating?** A contains both a competition rating and a separately asked outcome. D asks whether grade competition is intense as one of its academic stress items. In D, show the distribution of that item. Calculating a total that contains the same item and then testing that item against the total would build part of the association into the calculation.

· [Field dictionary and proposed targets](dictionary.csv) · [28 comparison decisions](compatibility.csv) · [Cohort audit](cohorts.csv) · [Validation code](review.py)

## 1. Eligibility and denominator rules

A response enters a panel only under the source-specific rule below. All raw submissions remain available for provenance. Version and publisher links come from the [Phase 1 inventory](../profiling/inventory.csv). Field references use the source letter and a one-based column number. The field dictionary pins each reference to an exact header and release.

| Release | Primary rows | Included | Pending | Excluded | Evidence and decision |
|---|---:|---:|---:|---:|---|
| A · Original academic stress v2 | 140 | 100 | 0 | 40 | A02 explicitly says undergraduate. Exclude 29 high-school and 11 postgraduate responses. |
| B · University stress v1 | 3,000 | 3,000 | 0 | 0 | Authors describe a wholly undergraduate survey. Keep evidence at release level. Restrict the derived outcome. |
| C · Sleep and lifestyle v1 | 300 | 300 | 0 | 0 | Publisher describes undergraduate respondents. Years 1 through 4 support the description but cannot confirm degree by themselves. |
| D · EduMind v2 | 1,000 | 847 | 0 | 153 | D03 explicitly says Undergraduate. Exclude 153 postgraduate rows. |
| E · Anbar v2 | 610 | 0 | 603 | 7 | E04 explicitly identifies six master's and one doctoral response. Hold stages 1–4 until their degree status is confirmed. |
| F · Stress factors v1 | 1,100 | 0 | 0 | 1,100 | No degree indicator or sufficiently documented undergraduate sampling frame. |
| **Reconciliation** | **6,150** | **4,247** | **603** | **1,300** | Counts refer to response records. |

Use a strict view with separate A and D results and a broader view that adds separate B and C results. An author-reported cohort receives a release-level eligibility flag. Its respondents retain unknown individual degree status. Unknown labels in a future release go to review. Never infer degree from age, year, program, stress or location. These sources cannot support a claim about the prevalence of stress among CADT students.

**Denominator example.** Among 100 eligible A records, the academic stress question has 100 valid ratings, including 62 ratings of 4 or 5. The study environment question has 99 valid responses and one blank. The daily habits question has 94 substantive answers and six explicit refusals. The latter six count when reporting response status. In a habits-by-stress table use the 94 valid pairs. Every statistic must display the count actually used.

## 2. Source-to-target proposal

The [field register](dictionary.csv) contains 193 rows. Each identifies one position in one release, its verbatim heading, meaning, native response domain, unit or instrument, proposed target, treatment and quality counts. Positions disambiguate this snapshot. Verify headings and file hashes before accepting a future snapshot. Reordered or edited questions require review.

| Logical destination | Fields | Proposed use |
|---|---:|---|
| Answer | 81 | Keep each source question distinct, including each of D's 18 academic items. Responses retain their native labels or numbers. |
| Eligibility | 3 | Preserve A02, D03 and E04 with the evidence decision. |
| Provenance | 2 | Restrict A01 and C01 to submission tracing. Neither establishes identity across files. |
| Supplied metric | 2 | Keep B17 and B18 as publisher-generated outputs with disputed derivation. |
| Pending | 18 | Retain E demographics and item responses under review, alongside the separate stage decision. |
| Archive | 87 | D's 50 personality questions and 16 procrastination questions plus F's 21 columns stay outside the approved analytical scope. |
| **Total** | **193** | Every source column has exactly one proposed destination. |

For example, A09 maps to **answer.a_v2.academic_stress** and C09 to **answer.c_v1.current_stress**. They both accept the observed integers 1–5. Their prompts define different outcomes. A shared code cannot establish measurement equivalence. The target names describe how to distinguish fields in a later design. No combined survey table has been built.

Use the release ID, file fingerprint, source record position and source question as the lineage reference for an answer. Source record position distinguishes repeated submissions within an immutable file. Never match respondents across releases using row number, submission time, degree, age, program or matching choices. A new release requires an explicit supersession decision before counting it alongside an older one.

## 3. Measurement decisions

| Outcome | Evidence | Phase 2 decision |
|---|---|---|
| A09 academic stress | One self-rating, 1–5. Full endpoint labels unavailable. | Report all five categories with counts. Describe 4–5 as selected ratings. Preserve the original mean only for comparison with the earlier project. |
| B17 and B18 stress score and class | Supplied score spans −9 to 33. Categories follow the observed cutoffs at 10 and 20. | Keep both supplied fields with a derivation warning. No new labels or clinical interpretation. Hold score-based inference. |
| C09 current stress | Field dictionary specifies a current rating of 1–5. The question's exact recall period and endpoint descriptions remain uncertain. | Display a separate distribution. In this survey 79/300 chose 4 or 5. A percentage-point comparison against A would assume unverified equivalence. |
| D62–D79 academic items | Strongly disagree through Strongly agree. All 18 CSV headers match the codebook. | Preserve agreement labels and key direction. Use question-level distributions. Any composite needs a documented scoring protocol. |
| E05–E19 psychological symptoms | The instrument says “agreement” in its instruction, then gives frequency anchors. All 9,150 item values reproduce the encoded workbook using Never=1 through Always=5. | Retain frequencies and questionnaire wording. The clustering output is derived. Its 610 rows provide no additional survey responses. |
| F21 stress class | Codes 0, 1, 2 and unknown construction. | Retain raw codes in the archive. Do not assign severity labels. |

**EduMind coding review.** Codebook variable AS_01 is D62 and AS_18 is D79. The direction flag is Yes for AS_01 through AS_05. On the native agreement ranking, Strongly disagree=1, Disagree=2, Neutral=3, Agree=4 and Strongly agree=5. If an approved scoring protocol requires reversal, the five flagged items would use 6 minus rank. All released responses remain in their original direction. No total, clinical band or pooled index was calculated. Confirm the published instrument version, permitted aggregation and missing-item policy first.

The CSV and codebook for AS_09 (D70) end the teacher-expectations item with “of me.” The survey document omits those words. The other 17 statements match after whitespace handling. Record this difference in the instrument version notes. In D, questions about parental pressure, competition, workload and exam stress are potential score components. Keep their distributions separate from any future total-based association.

**University score review.** The Phase 1 example reproduced seven of 3,000 supplied scores and its bins omit 137 nonpositive scores. Treat the formula as illustrative. The inputs named there are B06, B07, B08, B11, B13, B14 and B15. Block ordinary stress-association claims for those inputs versus B17 or B18. The class is a categorization of the score, so their agreement is a data-quality check. Request the actual algorithm, rounding, component list and bin boundaries before releasing outcome comparisons. [Phase 1 checks](../profiling/checks.csv)

## 4. What the dashboard could compare later

| Question | Suitable evidence | Limits |
|---|---|---|
| Which groups reported more competition? | A08 by the native A09 rating. D75 by department or year. | Keep intensity and agreement separate. The lowest A competition category contains four undergraduates. |
| How often do students report excessive work? | C12 workload frequency, D71–D73 agreement, B07 assignment rating. | Assignment intensity and feeling overwhelmed answer different questions. Display native options by survey. |
| How do home and peer pressures relate to stress? | A03 and A04 against A09. D74 and D75 as item distributions. | Family support B14 measures support. Reversing that rating would not measure home pressure. |
| How do students cope and where do they study? | A06 coping choice and A05 study environment. | Keep each option intact. C13 counseling and C04 residence cannot substitute for these responses. |
| How do sleep and current stress vary together? | C17 and C19 alongside C09. B08 and D10 give separate duration descriptions. | Retain each duration band. D's 5–6 and 6–7 share a boundary. Skipping class for sleep or stress C30 cannot isolate one cause. |
| Can we compare academic groups? | C08 and D05 share years 1–4. C07 and D04 supply different program classifications. | Use common year labels with separate denominators. Keep programs local until a reviewed crosswalk exists. |

Equivalent labels permit like-for-like category displays where units and wording align. Partial matches permit thematic discussion with separate questions and native response options. Incompatible measures stay separate. [The comparison matrix](compatibility.csv) records allowed uses and reasons for each decision.

## 5. Harmonization register

| Rule | Proposed handling | Evidence and audit result |
|---|---|---|
| H01 · File choice | Pin the six primary files. Retain alternate representations as evidence. Verify hashes, column order, shape and headings before interpreting values. | All 48 raw files passed the Phase 1 manifest check. One survey per release. |
| H02 · Cohorts | Apply the source-specific rules in section 1. Keep eligibility evidence distinct from individual responses. | Counts reconcile for all six releases. The 603 pending rows have zero analytical eligibility. |
| H03 · Whitespace | Retain original labels and headings. Trim only surrounding whitespace for comparison. Keep internal spaces, case and punctuation unless a source rule explicitly permits a change. | D04 has 10 raw program spellings and six trimmed labels. Whitespace affects 41 of 1,000 responses and 33 of 847 undergraduates. |
| H04 · Blank and refusal | Flag blank cells as missing. Record explicit refusal separately. Keep valid No, Never, None and zero choices. No automatic mode replacement, imputation or listwise removal. | A05 has one blank. A07 has seven refusals in the release, six in the undergraduate panel. |
| H05 · Numeric validation | Retain the source token. Check numeric parsing against the documented unit and ordinal domain. Keep unrecognized values for review. Record the reason before excluding a value from a calculation. | Source ranges in the dictionary describe observed data. B17 includes legitimate released negative values. No automatic clipping. |
| H06 · EduMind matching | Use the codebook's exact column-name field to find the variable. Compare labels against each instrument's own choices. Keep the key direction as metadata. | D04 department and D05 year are reversed in codebook order. Matching by header resolves both. All 84 instrument columns passed vocabulary checks. |
| H07 · Questionnaire versions | Retain release, instrument section, original wording and ordinal key together. Keep observed categories distinct from valid options in an instrument. | EduMind repository v2 contains a folder marked v1.0. D70 has a wording change. The Anbar questionnaire anchors agree with the encoded file. |
| H08 · Conflicting units | Hold ambiguous unit conversions. Keep the published value and attach a review reason. | B06 is described as a rating and as exams per semester. B09 stores Yes/No, while the dictionary gives days/week and the raw header gives hours/week. |
| H09 · Duration and categories | Keep interval labels including open ends. No estimated hours or fictitious precision. Keep C18's ambiguous midnight label verbatim. | C uses nightly sleep bands, B records hours, and D uses overlapping daily bins. D08 covers out-of-class study only. |
| H10 · Derived measures | Retain the supplied score separately from its class, record derivation status and flag known or possible inputs. No new composite or normalization. | B17/B18 are held, D items remain individual and E clusters and F classes stay outside the eligible analysis. |
| H11 · Repeats | Compare exact rows and selected answer patterns separately. Retain similar answers unless independent evidence identifies an actual repeat. | Zero repeated full rows. See the profile counts below. |
| H12 · Privacy | Retain timestamp and local number for restricted lineage. Exclude row-level responses and combinations that identify small groups from public reporting. | Internal aggregates only. Recommend a minimum of five responses per displayed cell plus complementary suppression to protect figures recoverable by subtraction. Confirm this policy with the lecturer. |

The validation script evaluates these rules in memory against pinned releases. It writes dictionaries and aggregate checks. It does not change the sources or produce a combined respondent file.

### Why matching patterns stay in the survey

| Comparison | Extra matching patterns across release | Extra patterns in eligible or pending subset |
|---|---:|---:|
| A after timestamp removal | 8 | 7 of 100 eligible |
| D using the 18 academic stress responses | 20 | 18 of 847 eligible |
| E using the 15 psychological stress responses | 2 | 2 of 603 pending |

These counts measure responses beyond the first occurrence of a pattern. Two people can select the same options. The source timestamp in A and the local number in C are unique within their respective files. A repeated import of the same immutable file would be a pipeline replay. It needs a file-level check and careful lineage, whereas repeated choices need a survey-specific review. [Repeat audit](repeats.csv)

## 6. Reproduction and approval

Run **py harmonization/review.py** from the project root with the Phase 1 inputs present and pandas and openpyxl available. The script checks hashes before profiling. A changed release should receive a new review. The workbook includes the cohort audit, comparison matrix, dictionary, repeated profiles, selected response counts and source links. Counts cover fields with up to 12 valid options and use native values for display. These files contain small categories and belong in the academic review workspace.

The local evidence includes the original CSV and Kaggle metadata, B's variable table and raw export, C's data dictionary, D's release CSV, questionnaire and codebook, E's questionnaire and paired workbooks, and F's release card. [Release inventory and licenses](../profiling/inventory.csv) · [Pinned inputs](../profiling/manifest.csv)

**Decision for Phase 3.** Approve the four separate panels, individual EduMind stress items and the hold on the 3,000-row stress score. The next deliverables would be the PostgreSQL relationship diagram, normalized schema, constraints and historical import plan. Approval of those designs precedes any changes to a running database.


The submission uses the CSV dictionary, cohorts and compatibility tables. An explicitly generated workbook is kept under .runtime/exports/phase2 and is not required by the pipeline or dashboard.
