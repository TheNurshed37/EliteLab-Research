# Nurshed: cohort, t_c and ethics drafts

Status: DRAFT for team approval. Items marked [DECISION] are proposals, not agreed. Items marked [FILL] need your real details. Do not record anything in HANDOFF.md until the team agrees.

---

## 1. Ethics email to the institutional ethics committee

Subject: Request for written confirmation that a secondary analysis of public de-identified data needs no further ethics approval

Dear [Chair / Secretary name],

I am writing on behalf of our research team ([FILL: department, supervisor name]) to ask for written confirmation that the study below needs no further ethics approval, or for an exemption reference.

Study: development and external validation of ICU sepsis early-warning models (working title: "Steering intensive care sepsis alerts toward patients clinicians have not yet suspected").

Data: secondary analysis of two existing, de-identified databases, MIMIC-IV v3.1 (Beth Israel Deaconess Medical Center) and eICU-CRD v2.0 (multi-centre, US). Both are distributed by PhysioNet under a Credentialed Health Data License. Team members who handle the data hold individual PhysioNet credentials, completed CITI "Data or Specimens Only Research" training and signed the data use agreements [FILL: confirm each member].

The study collects no new data, involves no contact with patients or human participants, and will not attempt re-identification or data linkage. No patient-level data will be shared outside the credentialed team. Only code and cohort definitions will be released.

The target journal (npj Digital Medicine) requires a statement of the ethical approval or exemption covering any work with human data. We therefore ask for:
1. a written statement that no further approval is required, or an exemption decision, and
2. a reference number and date, if one is issued.

I can send the study protocol summary or credentials on request. Thank you for your time.

Sincerely,
[FILL: name, role, institution, contact]

### Ethics section template (finalize only with the committee's actual wording)
"This study is a secondary analysis of de-identified data from MIMIC-IV v3.1 and eICU-CRD v2.0, accessed through PhysioNet under credentialed access and data use agreements. The source databases were released under the approvals of their originating institutions with waiver of individual consent. [FILL: name of our committee] confirmed on [FILL: date] (reference [FILL]) that [FILL: exact outcome, e.g. no further approval was required / the study was exempt]."

---

## 2. First suspicion action t_c: specification

Definition (main): for each ICU stay, t_c = the earliest of
- the first body-fluid culture order, and
- the first systemic antibiotic (start of the first administration or order) during the ICU stay.

Sensitivity analyses (the only two kept): culture-only t_c, and antibiotic-only t_c. Lactate-order variant is cut. UPDATE 2026-11-10: on eICU the standard YAIB/ricu pipeline has no usable culture data, so t_c there is antibiotic-based and culture-only is MIMIC-IV only unless the team decides otherwise (see cohort_literature_findings.md, sections 1.1 and 6). ricu supports both variants natively (si_mode "samp" and "abx").

Rules:
- Time grid: hourly, hour 0 = ICU admission, first 7 days.
- Stays with t_c or Sepsis-3 onset in the first 4 h are excluded.
- Stays with no suspicion action: t_c = infinity (never censored). They remain in the data for the suspicion head and as non-septic controls.
- Septic stay: Sepsis-3 onset per the open YAIB/ricu definition. Use the pipeline's implementation unchanged. Before freezing, read its code and write the exact time windows into Methods.
- Outcome window for the primary endpoint: [onset - 48 h, min(t_c, onset)).

### Open points to settle [DECISION], with my suggested default
| Point | Suggested default | Why |
|---|---|---|
| One stay or all stays per patient | First ICU stay per patient | Avoids repeated-patient correlation. Splits are done by patient. |
| Antibiotic routes counted | Systemic (IV, oral, IM). Exclude topical, ophthalmic, otic, and prophylaxis-only items if identifiable | Matches "systemic antibiotic" wording. Check YAIB's drug list. |
| Culture types counted | Body-fluid cultures as in the YAIB/ricu definition. Exclude surveillance screens (e.g. MRSA nares) if identifiable | Reduces non-suspicion cultures. |
| Pre-ICU antibiotics or cultures | Primary: in-ICU events only, as in idea.md. Report how many stays have a documented suspicion action in the 24 h before ICU admission | Those stays are effectively t_c ~ 0 and mostly drop out by the 4 h rule. Team should confirm. |
| Sepsis before ICU admission | Exclude (as P1 did) | Cannot be predicted from ICU data. |
| eICU hospitals without culture or antibiotic data | List them, run the analysis with and without them | Recording varies by hospital (idea.md risk 1). |
| Timestamp differences between databases | MIMIC has order and administration times. eICU has offsets in minutes and different tables. Document which table gives each event | t_c must mean the same thing in both. |

---

## 3. Cohort Methods text (draft)

**Data sources.** We used MIMIC-IV v3.1 for development and internal testing and eICU-CRD v2.0 for external testing, harmonised with the open YAIB/ricu pipeline. Both were accessed under PhysioNet credentialed access.

**Cohort.** We included adult ICU stays on an hourly grid over the first 7 days. [DECISION: first stay per patient.] We excluded stays with sepsis before ICU admission, and stays in which Sepsis-3 onset or the first suspicion action occurred within the first 4 h. [FILL: add stays excluded for missing data once counted.]

**Sepsis-3 onset.** Onset followed the YAIB/ricu definition: suspected infection (systemic antibiotic with a body-fluid culture within the standard time windows [FILL: exact windows from the code]) together with an increase in SOFA score of at least 2.

**First suspicion action.** t_c was the earliest first body-fluid culture order or first systemic antibiotic during the ICU stay. Two sensitivity analyses used culture only and antibiotic only.

**Splits.** MIMIC-IV was split by patient into training, validation and internal test sets [FILL: ratios agreed with Tamima]. eICU was used only as the external test set.

**Data quality in eICU.** We report, per hospital, the share of stays with any recorded culture or antibiotic, and report hospitals with none separately.

**Flow numbers** (fill from counts only, no model results): stays screened, excluded by reason, final stays, septic stays, stays with t_c before onset, stays with no t_c, for each database.

---

## 4. Cohort-literature searches for you to run (send hits to Joyssree)
Databases: Scopus, medRxiv, Semantic Scholar (also Google Scholar, IEEE Xplore, arXiv as the team splits them).
Queries:
- "suspicion of infection" definition antibiotic culture Sepsis-3 MIMIC eICU
- "time zero" OR "onset time" sepsis cohort clinician action
- sepsis cohort definition variability antibiotics culture timing
- eICU antibiotic culture documentation hospital variation
- sepsis prediction evaluated relative to clinician treatment time
Record for every paper: the full citation, how it defines suspicion or treatment time, and whether it anchors a cohort on the clinician's first action.
Read in full: the part of Kamran et al. (2024) defining treatment-plan indicators. Only its abstract has been read so far, and the full text is paywalled, so use your institution's access.

---

## 5. Guardrails
- Counting stays and septic stays is fine. Do not look at any model performance on eICU before the OSF registration date is in HANDOFF.md.
- Send decisions with dates to Joyssree for HANDOFF.md.
