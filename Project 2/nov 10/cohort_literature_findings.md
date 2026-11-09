# Cohort / t_c literature findings (Nurshed's part)

Searched 2026-11-10 with web search only (no Scopus, IEEE Xplore, Google Scholar or Semantic Scholar access). Evidence level is marked per item: FULL = I saw substantial text of the paper itself; EXCERPT = search-result excerpts of the paper; PRESS = news or press release only. Nothing here replaces reading the papers. Send to Joyssree for novelty.md.

## A. Findings that change our design (read these first)

**A1. eICU has no reliable microbiology in the YAIB/ricu pipeline.** [EXCERPT, arXiv 2303.15354 (YAIB-related appendix, C.3); ricu `susp_inf` docs; Moor et al. arXiv 2107.05230]
- Both YAIB-family sources say eICU microbiology is unreliable or has few body-fluid samples, so it was omitted. Suspicion of infection in eICU is defined from antibiotics alone.
- Consequences for us:
  - On eICU, "culture or antibiotic" t_c collapses to antibiotic-only. The **culture-only sensitivity analysis cannot be run on eICU through the standard pipeline.**
  - Label circularity (idea.md risk 4) is stronger on eICU: both the onset label and t_c are built from antibiotic timing there.
  - The external-test claim should be worded as "antibiotic-anchored suspicion on eICU".
- Moor et al. removed eICU hospitals with Sepsis-3 prevalence below 15% as likely mislabelled controls. Our team needs a rule for eICU hospitals, decided before looking at results.

**A2. YAIB's suspicion-of-infection time is already close to our t_c.** [EXCERPT, arXiv 2303.15354]
- SI time = the earlier of antibiotic initiation or culture request. Antibiotic and culture count together if the culture is within 24 h after antibiotics or antibiotics within 72 h after the culture.
- Prophylaxis is excluded by requiring antibiotics continuously for at least 3 days.
- Onset = first organ dysfunction within 48 h before and 24 h after SI time.
- Consequences:
  - Our t_c should reuse the pipeline's antibiotic and culture event extraction, so there is one definition of "antibiotic start" in the project.
  - The 3-day rule uses future data. That is acceptable for a retrospective anchor, but **team decision needed:** does t_c count any first antibiotic (including one-off prophylaxis), or only the start of a course meeting the 3-day rule? My recommendation: the second, for consistency with the label. Report how many stays differ.
  - Onset can precede SI time by up to 48 h, so onset before t_c does occur by construction. Check this before writing the 4 h exclusion text.
- Exact windows in Methods must come from reading the ricu/YAIB code, not from these excerpts.

**A3. A commercial "pre-suspicion" system now exists.** [PRESS only: Johns Hopkins release 12 May 2026 via AAU, HealthDay, HospiMedica, epocrates, CIDRAP-via-HPN]
- Bayesian Health's TREWS (Saria lab) received FDA 510(k) clearance in May 2026, described as the first cleared AI tool for "pre-suspicion" sepsis screening, flagging up to 48 h before clinical suspicion, with an 18% mortality reduction reported from a 2022 study (per press).
- Why it matters: the "alert before the clinician suspects" goal is not new. Our novelty must rest on the open, training-time method (censoring at t_c, suspicion head, burden-matched endpoint), not on the goal.
- Not yet known: how TREWS defines suspicion time, whether it trains for the pre-suspicion target, and what peer-reviewed papers describe it. **Joyssree needs to find these papers** (Saria lab; the 2022 study) before the novelty conclusion is written. I did not verify any of this beyond press.

## B. Papers on defining t_c / anchoring on the first action

| Paper | What it does | Evidence | Relevance |
|---|---|---|---|
| Kamran et al., NEJM AI 2024 (DOI 10.1056/AIoa2300032) | Treatment-plan indicators as proxy for clinical recognition: IV fluids, antibiotics, lactate, blood culture (from order sets and individual orders). AUROC 0.62 overall pre-onset vs 0.47 before first treatment indicator (Epic Sepsis Model, one hospital) | Open copy exists at par.nsf.gov (PAR ID 10522981). I saw excerpts only, not the whole paper | Closest prior work for t_c. Our t_c omits fluids and lactate. Justify why (fluids and lactate orders are common for non-suspected patients; lactate variant already cut). Please read the full open copy |
| Same paper, secondary reports | 84.8% of sepsis cases had a treatment indicator before sepsis criteria were met; a University of Michigan release says the model scored higher for 53% of septic patients when restricted to before a blood-culture order | PRESS (2minutemedicine, UMich). Verify against the paper before quoting | Shows culture-order timing is itself informative |
| Schertz et al., JAMA Netw Open 2023 (PMC10457723) | Epic Sepsis Prediction Model vs SIRS/qSOFA/SOFA; "time zero" = 15 min before the qualifying antimicrobial or blood-culture order | EXCERPT | Precedent for anchoring on first antimicrobial or culture order |
| UPMC SEP-1 study (PMC8844885) | "Time zero" = time the body-fluid culture was ordered; antibiotics left out of the definition because they were part of the outcome bundle | EXCERPT | Precedent for culture-only anchoring (our culture-only sensitivity analysis) |
| Seymour et al., JAMA 2016 (Sepsis-3 derivation, PMC5433435) | Culture and antibiotic close in time (culture within 24 h after antibiotic, or antibiotic within 72 h after culture); onset of infection = the first of the two | EXCERPT | Original source of the pairing windows |
| Sci Rep 2024 (DOI 10.1038/s41598-024-51989-6) | MIMIC-III; three interpretations of sepsis onset (organ dysfunction time, suspicion time, earlier of the two); requires at least two antibiotic doses within 96 h to exclude one-off prophylaxis; model performance more sensitive to the onset definition than to the model | EXCERPT | Supports a pre-registered, single t_c definition. Supports the prophylaxis decision in A2 |
| Chafranska et al., Dan Med J 2025 (A03250219) | Among 2,055 ED patients on antibiotics, 70.1% had a culture. Culture-based infection definitions can exclude real sepsis | EXCERPT | Caveat for culture-only t_c: cultures are not obtained for everyone treated |
| Moor et al., Front Med 2021 (DOI 10.3389/fmed.2021.607952), systematic review | Reports heterogeneity in sepsis definitions and windows; mentions one earlier study that predicted sepsis 17 h before first antibiotic administration (citation not identified) | EXCERPT | Check who that earlier study is. It may be prior work on anchoring at the first antibiotic |

## C. Not found in this search
- A paper that trains an ICU sepsis model with a censored, clinician-action-aware target and an alert score that penalises predicted clinician suspicion, evaluated at matched alert burden on MIMIC-IV and eICU. Absence in a web-only search is not proof.
- eICU-specific evidence on per-hospital culture and antibiotic recording quality (microLab and medication tables). We will have to measure this ourselves, with counts only.

## D. Decisions for the team (with dates once agreed)
1. eICU t_c is antibiotic-based. State this in the protocol and in the abstract-level wording of the external claim.
2. Culture-only sensitivity analysis: MIMIC-IV only, unless a per-hospital microLab coverage count shows enough eICU data. Counting is allowed before registration. Rownak and Tamima need to know before the statistics plan is frozen.
3. Antibiotic event: any first antibiotic vs start of a course meeting the 3-day rule (my recommendation: course start, same as the label).
4. eICU hospital rule (for example a minimum culture or antibiotic recording rate, or Moor's 15% prevalence rule): choose it from counts of data availability, not from any model result.
5. Whether to keep the sentence "Not found" claims in novelty.md given A3.
