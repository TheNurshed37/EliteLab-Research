# Cohort / t_c literature findings, version 2 (Nurshed's part)

Searched and read 2026-11-10 with web search and page fetch. Replaces version 1. Evidence level per item: FULL = I read the paper's own text; DOCS = package documentation; EXCERPT = search excerpts only; PRESS = news or press release only.

## 0. Corrections to version 1
- The "53% of septic patients" figure came from a news story and is wrong as stated. Kamran et al. report an **AUROC of 0.53 before blood-culture orders** (FULL). Do not quote the 53% version anywhere, and fix novelty.md if it was copied there.
- Do et al. (cited in novelty.md as a 2025 medRxiv preprint) now appears as a journal paper: J Med Internet Res 2026;28:e72083 (EXCERPT). Cite the published version.

## 1. Findings that change the design

**1.1 eICU culture data: sparse, not absent.** [DOCS, EXCERPT, FULL]
- The ricu documentation says body-fluid sampling is missing for the majority of eICU patients. YAIB-family sources omit eICU microbiology as unreliable and define suspicion from antibiotics alone.
- Dickens (FULL) did use eICU blood cultures (microbiology events with specimen type BLOOD), matched together with antibiotics at the hospital-stay level (patienthealthsystemstayid), and flagged misclassification risk across multi-unit transfers.
- Consequence for us: through the standard pipeline, t_c on eICU is antibiotic-based, and a culture-only analysis is only possible if we build it ourselves from eICU's microbiology table. **Team decision (see section 6).** Counting per-hospital culture coverage is allowed before registration.
- The label circularity risk (idea.md risk 4) is highest on eICU, where both label and t_c rest on antibiotic timing.

**1.2 ricu's suspicion-of-infection logic, confirmed from the package documentation (DOCS).**
- Parameters: `si_mode` = "and", "or", "abx", "samp"; `abx_win` 24 h; `samp_win` 72 h; `abx_min_count` 1; `abx_count_win` 24 h; `positive_cultures` FALSE.
- Logic: antibiotic followed by culture sampling within 24 h, or culture followed by antibiotic within 72 h. SI time is the earlier of the two events. SI window is 48 h before to 24 h after SI time. (The page's text is ambiguous about which of the two windows is which; confirm in the source code.)
- The "abx" and "samp" modes are exactly our antibiotic-only and culture-only variants, so the two sensitivity analyses need no new extraction logic.
- eICU fallback: multiple antibiotic administrations within `abx_count_win`, first antibiotic time = SI time.
- YAIB's own appendix (EXCERPT) adds: antibiotics must continue for at least 3 days to exclude prophylaxis; onset = first organ dysfunction within 48 h before and 24 h after SI time. YAIB's parameters may differ from ricu defaults, so read the YAIB config, not only the ricu docs.
- ricu uses **sampling** times for cultures. Kamran et al. used **orders**. State this difference in Methods.

**1.3 A commercial "pre-suspicion" product exists.** [PRESS for the product; EXCERPT for Adams 2022]
- Bayesian Health's TREWS (Johns Hopkins, Saria lab) was FDA-cleared in May 2026 and is marketed as flagging sepsis up to 48 h before clinical suspicion.
- Adams et al., Nat Med 2022;28:1455 (DOI 10.1038/s41591-022-01894-0): 590,736 patients monitored across five hospitals; analysis of 6,877 sepsis patients identified by the alert before antibiotics; provider confirmation within 3 h was associated with better outcomes (observational).
- Not found: how TREWS was trained, or any paper describing a training objective censored at the first clinician action. Our novelty has to rest on the open, training-time method and the burden-matched endpoint, not on the goal. Joyssree must check the Saria-lab papers (including Henry et al., Sci Transl Med 2015, TREWScore for septic shock) before writing the novelty conclusion.

**1.4 Kamran et al. already suggests our B5.** [FULL]
- The Discussion says that training with data from windows after treatment onset may encourage models to use features that leak clinical suspicion, and that developers should consider inputs and observation period carefully. It does not test this.
- Consequence: censored training (B5) is a suggestion in that paper, not our invention. What is ours: the suspicion head, the alert score u_lambda, and burden-matched pre-suspicion sensitivity as the primary endpoint. Word the novelty claims accordingly.

**1.5 Beaulieu-Jones et al. already frames a "divergence" use.** [FULL]
- The Discussion proposes comparing a model trained on clinician-initiated data with a model trained on physiology, and treating their divergence as a signal that the clinician may have missed something. URA's score (sepsis risk minus predicted clinician suspicion) is a concrete instance of that idea for ICU sepsis. Cite it as the conceptual precedent.
- The paper itself is not about sepsis: 42.9 million admissions from 973 hospitals, charge data only, GRU models, AUC 0.89 / 0.71 / 0.82 for mortality / 30-day readmission / long stay versus 0.95 / 0.77 / 0.86 for the EHR benchmark. It defines clinician-initiated versus non-clinician-initiated data and states that models should show they are not "looking over a clinician's shoulder".

**1.6 Kamran's own physiology-only baseline had almost no pre-treatment signal.** [FULL]
- Penalised logistic regression on vitals, nursing scores, demographics and past visits: AUROC 0.60 before sepsis criteria, 0.51 before treatment indicators (Epic model 0.62 and 0.47). Hospital-wide inpatients, not ICU.
- Consequence: B4 (physiology-only) has a precedent, and weak pre-suspicion signal is plausible in ICU data too. This supports the null-result plan (outcome b in idea.md).

## 2. How Kamran et al. defined recognition time (FULL, NEJM AI 2024; open copy at par.nsf.gov, PAR ID 10522981)
- Cohort: adult inpatients, Michigan Medicine, Oct 2018 to Dec 2020, 77,582 hospitalizations, 3,766 with sepsis (4.9%). Psychiatric and rehabilitation units excluded. Excluded: sepsis at admission, or criteria met or treatment received before the first vital-sign measurement. Patients with indeterminable onset time removed.
- Sepsis: composite of CDC Adult Sepsis Event and CMS SEP-1.
- Recognition indicators: antibiotics, IV fluids, lactate (order sets and individual orders), blood culture. Time = first order or administration of any. Each indicator also tested alone.
- Indicators of treatment preceded sepsis criteria in 84.8% of septic hospitalizations. First indicator: lactate 47.1%, antibiotics 23.7%, blood culture 20.0%. Median order times before criteria: antibiotics 55 min, blood culture 46 min, lactate 43 min.
- Hospitalization-level AUROC (max score before the cutoff): 0.87 all predictions, 0.62 before criteria, 0.47 before any indicator. Before blood culture 0.53; before fluids 0.61; before diagnostic orders 0.49; before treatment orders 0.55. PPV 5%, sensitivity 20% before indicators at alert threshold 6. 1000 bootstrap resamples.
- Consequence for t_c: our t_c omits lactate and fluids (the lactate variant was cut). Lactate was the first indicator in almost half their cases, so our t_c will be later than theirs and our pre-suspicion window longer. Comparisons with their numbers must say so. Counting how often a first lactate precedes t_c in our data is descriptive and does not add an analysis arm.

## 3. Dickens (2026), cohort construction and limits (FULL; medRxiv DOI 10.64898/2026.03.17.26348414)
- Cohort rules, applied to all databases: adult, first ICU stay per patient, ICU stay of at least 4 h, at least one vital sign and one lab. Precedent for our first-stay and 4 h rules.
- MIMIC-IV v3.1: 94,458 stays, minus 714 (stay under 4 h), 28,489 (repeat stays) and 14 (missing timestamps) = 65,241. eICU: 136,864 stays from 208 hospitals. Sepsis-3 prevalence 31.8% in MIMIC-IV.
- Infection proxy: antibiotic and blood culture within windows (culture then antibiotic within 72 h, or antibiotic then culture within 24 h); antibiotics by keyword match on 43 drug names; blood cultures from specimens containing BLOOD.
- Results: MIMIC-IV AUC drop 0.003 when care-intensity features were removed; eICU 0.076 (full 0.812 vs biology-only 0.736). Care-only AUROC 0.660 (logistic regression) and 0.729 (XGBoost) in MIMIC-IV.
- Limits relevant to us: single author, industry affiliation with patent applications declared; features are stay-level aggregates including post-onset data; SOFA computed by hand as a per-stay maximum with no baseline; eICU analyses exploratory. The author's own website lists other "in review" claims that I could not verify. Do not cite those.
- Our cohort should state why it differs: hourly time-resolved features, pipeline-derived Sepsis-3, and an anchor at the first clinician action.

## 4. Other papers on defining the anchor
| Paper | Anchor or definition | Evidence |
|---|---|---|
| Schertz et al., JAMA Netw Open 2023 (PMC10457723) | Time zero = 15 min before the qualifying antimicrobial or blood-culture order | EXCERPT |
| UPMC SEP-1 study (PMC8844885) | Time zero = culture order; antibiotics excluded because they were part of the bundle outcome | EXCERPT |
| Seymour et al., JAMA 2016 (PMC5433435) | Culture and antibiotic pairing windows; infection onset = first of the two | EXCERPT |
| Sci Rep 2024 (DOI 10.1038/s41598-024-51989-6) | Three onset interpretations; at least 2 antibiotic doses within 96 h; performance more sensitive to the definition than to the model | EXCERPT |
| Chafranska et al., Dan Med J 2025 | 70.1% of ED patients on antibiotics had a culture; culture-based definitions can miss real sepsis | EXCERPT |
| Moor et al., Front Med 2021 (review) and arXiv 2107.05230 | Heterogeneous definitions; eICU hospitals with Sepsis-3 prevalence under 15% removed as likely mislabelled; a cited study predicted sepsis 17 h before first antibiotics (citation not identified) | EXCERPT |
| Do et al., JMIR 2026;28:e72083 | Evaluation strategy effects, MIMIC-IV model on BerlinICU | EXCERPT |

## 5. Not found
- Any peer-reviewed paper that trains an ICU sepsis model with a censored target and a suspicion head and scores alerts by risk the clinician has not acted on, evaluated at matched alert burden on MIMIC-IV and eICU. This is a web-only search, so absence is not proof.
- Per-hospital culture and antibiotic recording quality for eICU. We have to count it ourselves.

## 6. Decisions for the team (record date when agreed)
1. **eICU t_c is antibiotic-based** in the main analysis. Say so in the protocol and in the external-test claim.
2. **Culture-only variant on eICU:** either (a) MIMIC-IV only, or (b) also on eICU, built from eICU's microbiology table, restricted to hospitals with enough culture records by a rule fixed from counts before registration. I recommend (a) unless the counts are good.
3. **Antibiotic event definition:** any first antibiotic, or start of a course meeting YAIB's 3-day rule. I recommend the course start, to match the label. Report how many stays differ.
4. **eICU hospital rule:** minimum culture or antibiotic recording rate, or Moor et al.'s 15% Sepsis-3 prevalence rule. Fix it from data-availability counts, never from model results.
5. **Cohort rules:** first ICU stay per patient, adult, 4 h exclusion (Dickens precedent). Split by patient.
6. **Novelty wording** (for Joyssree): do not claim the goal of pre-suspicion alerting, the evaluation before recognition, censored training in itself, or the divergence idea. Claim the suspicion-head method, the alert score, and the burden-matched endpoint, and only after the TREWS papers are checked.
7. **Kamran comparison:** state that our t_c excludes lactate and fluids and uses sampling times for cultures.

## 7. What I could not reach
- Scopus, IEEE Xplore, Google Scholar, Semantic Scholar (login or no tool). Web search surfaced some of the same papers but is not a systematic search; Joyssree's coordinated search still has to cover them.
- The ricu and YAIB source code on GitHub (not reachable from this session), so exact windows and the 3-day rule implementation need your own check against the code.
- PhysioNet data and any counts from it (no credentials in this session, no network from the shell). Flow numbers and eICU culture coverage must come from you.
- TREWS technical papers and anything behind paywalls.
- Ethics committee, written confirmation, OSF registration and HANDOFF.md edits.
