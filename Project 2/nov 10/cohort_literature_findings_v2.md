# Cohort / t_c literature findings, version 2 (supersedes cohort_literature_findings.md)

Updated 2026-11-10 after reading Kamran et al. in full and the Rockenschaub et al. appendix and ricu `susp_inf` documentation in full. Web tools only. Evidence levels: FULL = whole paper text read; EXCERPT = search-result snippets only; PRESS = news or press release only.

## 0. Corrections to version 1
- arXiv 2303.15354 is **Rockenschaub et al.** (Charité, ricu-based, "From Single-Hospital to Multi-Centre Applications..."), **not** the YAIB paper. Version 1 wrongly called it "YAIB-related". YAIB itself (van de Water et al., arXiv 2306.05109) has not been read yet.
- The 3-day continuous-antibiotic rule is **Rockenschaub's own choice**. The ricu default for eICU uses a minimum antibiotic count, not a 3-day rule. P1 in papers.md reports a 3-day rule for its YAIB-harmonised data, so YAIB may also apply it, but this must be checked in the YAIB code.
- "Kamran et al. read at abstract level only" is now out of date: FULL text read (open copy at par.nsf.gov, PAR ID 10522981).

## 1. Kamran et al., NEJM AI 2024 (FULL), what it means for us
- Single hospital (Michigan), 77,582 adult hospitalizations, sepsis 3,766 (4.9%). Sepsis = composite of CDC adult sepsis event and CMS SEP-1 (not Sepsis-3).
- Treatment indicators from **orders and administrations**: IV fluids, antibiotics, lactate, blood culture. Lactate was the first indicator in 47.1% of septic stays, antibiotics 23.7%, blood cultures 20.0%. An indicator preceded sepsis criteria in 84.8%.
- Evaluation: stay-level maximum score over predictions before the earlier of sepsis criteria, first indicator, or discharge/death. AUROC 0.87 (all predictions), 0.62 (before criteria), 0.47 (before first indicator). At the hospital's alert threshold: sensitivity 38% vs 20%, PPV 8% vs 5%. Dropping the most when restricted to before blood-culture orders (AUROC 0.53).
- **A physiology-only Baseline Model** (vitals, nursing scores, demographics, no orders) fell from 0.60 to 0.51 on the same restriction.
- Discussion advice: model developers should consider the inputs and observation period used in training, since data after treatment onset may encourage models to rely on features that leak clinical suspicion.
- Explicit invitation: other researchers should apply this evaluation to multiple models and institutions.

**Consequences for novelty (tell Joyssree):**
1. **B4 (physiology-only) is already in Kamran** as a baseline. Not new.
2. **Censoring training at the first treatment indicator (our B5) is essentially what Kamran recommends.** The new part has to be the suspicion head, the alert score u_λ, and the burden-matched endpoint, not censoring.
3. **H1 (open-model replication on MIMIC-IV and eICU) answers their call.** Good for fit, but it is replication, as idea.md already says.
4. Their t_c includes lactate and fluids, ours does not (lactate variant cut). Our "pre-suspicion" window will therefore include time after lactate orders. State this as a limitation. Also, standard MIMIC-IV/eICU tables likely give lab collection or result times, not order times, so their lactate indicator may not be reproducible. Check in the data.

## 2. Definitions from Rockenschaub et al. appendix (FULL) and ricu docs (FULL)
**Rockenschaub (MIMIC-IV v2.0, eICU v2.0, HiRID, AUMCdb; ricu 0.5.3):**
- Organ dysfunction: SOFA increase ≥ 2 compared with the lowest value over the previous 24 h.
- Suspicion time = earlier of antibiotic start or culture request. Antibiotic and culture count together if the culture is ≤ 24 h after antibiotic start, or antibiotics start ≤ 72 h after the culture.
- Onset = first organ dysfunction within 48 h before and 24 h after the suspicion time.
- Prophylaxis excluded by requiring antibiotics continuously for ≥ 3 days (their rule; they note Moor et al. did not require it and got much higher prevalence, up to 37% in HiRID).
- Antibiotics from administration records where available, otherwise prescriptions. MIMIC-IV: from inputevents only.
- eICU: microbiology "not reliable" and omitted. Suspicion from antibiotics alone.
- Cohort: adults; exclude stays with invalid times, < 6 h in ICU, measurements in < 4 hourly bins, or > 12 consecutive hours without a measurement. **All stays were kept, so patients could contribute more than one stay.** For sepsis, exclude stays with onset outside the ICU or within the first 6 h.
- **eICU hospital rule: hospitals with no sepsis cases were excluded: 80 of 208 (38.5%).** Our external test set is therefore much smaller than "208 hospitals".
- Hourly grid; stays followed up to 7 days; 52 features (4 static, 48 dynamic: vitals, labs, FiO2, urine); **no medication or procedure features**; missingness indicators added.
- Ballpark counts (their cohort, not ours): sepsis-eligible stays and Sepsis-3 cases: MIMIC-IV 67,056 / 3,730 (5.6%); eICU 123,864 / 5,835 (4.7%). Our own counts must come from our extraction.

**ricu `susp_inf` (docs, built 2025-09):**
- Arguments: `abx_count_win` (24 h), `abx_min_count` (1), `positive_cultures` (FALSE), `si_mode` ("and", "or", "abx", "samp"), `abx_win` (24 h), `samp_win` (72 h).
- The docs' "Details" sentence swaps the names of the two windows, but the argument table and usage agree with the 24 h / 72 h pairing above. **Read the code, not the docs, before writing windows into Methods.**
- SI window = 48 h before to 24 h after the SI time (Seymour et al. defaults).
- **ricu already has `si_mode = "abx"` and `"samp"`.** This gives antibiotic-only and culture-only variants directly, which fits our two sensitivity analyses. For the eICU alternative the docs say multiple antibiotic administrations within `abx_count_win` are required, and the first antibiotic time is the SI time. **`abx_min_count` is therefore a parameter we must fix and report** (it decides whether a single antibiotic dose counts).

## 3. Implications for our cohort and t_c (summary)
1. eICU t_c is antibiotic-based. The culture-only sensitivity analysis can only be run on MIMIC-IV unless a per-hospital count shows usable eICU culture data. State "antibiotic-anchored suspicion" for the external test.
2. Label circularity is stronger on eICU: onset and t_c both rest on antibiotic timing.
3. One stay per patient is not what the ricu-based work does. Our proposal (first ICU stay per patient, split by patient) is a deliberate change and should be stated as such. It lowers counts a little, but avoids correlated stays. Cluster the bootstrap by patient where patient IDs exist.
4. eICU hospital exclusion rule must be fixed from data-availability counts, as Rockenschaub did (no sepsis case) or a stricter rule. Do this before any model result is seen. Report how many hospitals remain.
5. Exclusion text: onset or t_c in the first 4 h (ours) vs onset in the first 6 h (Rockenschaub). Our 4 h rule comes from idea.md. Confirm it is intended.

## 4. New papers found (add to novelty.md; Joyssree decides)
| Paper | Evidence | Why it matters |
|---|---|---|
| Adams et al., Nat Med 2022 (TREWS prospective study, DOI 10.1038/s41591-022-01894-0) | EXCERPT (open PDF) | Primary analysis cohort = septic patients whose alert came before the first antibiotic order, with separate cohorts for antibiotics before alert. Prior art for an "alert before first antibiotic" endpoint. The paper itself notes that clinical suspicion often precedes alerts in earlier studies |
| TREWS FDA clearance, May 2026 | PRESS | Commercial "pre-suspicion" claim, up to 48 h before suspicion. Method not found |
| Prasad et al., PLOS Digit Health 2023 (DOI 10.1371/journal.pdig.0000365), "Diagnostic suspicion bias and machine learning: breaking the awareness deadlock for sepsis detection" | EXCERPT | Directly about early warning models downstream of diagnostic testing. Compares algorithms that do or do not need clinician input. Must be read in full |
| Shashikumar et al., npj Digit Med 2021 (DOI 10.1038/s41746-021-00504-6) | EXCERPT | Reports time from model prediction to clinical suspicion (lactate, antibiotic, culture times) in its Table 1. Also cited by Kamran |
| Futoma et al., Crit Care Explor 2021 (DOI 10.1097/CCE.0000000000000453), "Blessing and curse of measurement indicator variables" | Not read; cited by Rockenschaub | Directly relevant to our missingness-mask inputs and B4 |
| Neonatal ICU model study, PMC6386402 | EXCERPT | Predicts sepsis ≥ 4 h before clinical suspicion, with culture draw as the suspicion time; also cites adult InSight work predicting 4 h before suspicion. Older precedent for "before suspicion" targets and for culture-draw anchoring |
| Sepsis ImmunoScore, NEJM AI (FDA de novo April 2024) | EXCERPT | Enrolls patients "suspected of infection" by a blood-culture order. Another culture-order precedent |
| Weissman et al., AMIA 2024 (PMC12099352) | EXCERPT | Survey: clinicians would start antibiotics a mean 7.0 h before Sepsis-3 onset |
| Sci Rep 2024 (DOI 10.1038/s41598-024-51989-6) | EXCERPT | Onset definitions change results more than models do |

**Revised novelty position (for Joyssree to confirm):** the evaluation idea (Kamran), physiology-only baseline (Kamran), censored training (Kamran's advice), alert-before-first-antibiotic cohorts (Adams) and pre-suspicion detection claims (TREWS, Prasad, neonatal and InSight work) all exist. What still looks open: a **jointly trained suspicion head with an unrecognised-risk alert score, evaluated by burden-matched pre-suspicion sensitivity, with open-data external validation**. This is still a web-only search; the claim must be softened accordingly.

## 5. Not reachable from here
- Scopus, IEEE Xplore, Google Scholar, Semantic Scholar: domain-restricted searches returned nothing from those sites, and they sit behind logins or paywalls.
- medRxiv: a restricted search returned no medRxiv results. Only the one preprint already known (Moor review) appeared.
- YAIB paper and the ricu/YAIB source code (GitHub): not read.
- Dickens (2026) results tables and Beaulieu-Jones et al. (2021) full text: not read (Rownak's and Joyssree's tasks).
- Your MIMIC-IV and eICU files: I cannot reach them, so no counts have been produced.
- The ethics committee: only you can contact it and receive the letter.
