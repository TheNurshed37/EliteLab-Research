# Cohort and t_c pipeline (MIMIC-IV 3.1 + eICU-CRD 2.0)

Owner: Nurshed (Cohort & Clinical Data). Version 0.1, 2026-11-14.

## Status (read first)
| Part | Status |
|---|---|
| `02_build_cohorts.py`, `03_make_table1.py` | Written. Logic tested on SYNTHETIC data only (25 checks pass). Never run on real data. |
| `01_extract_ricu.R` | Written from the ricu documentation. **Never run** (no R, no data in the session where it was written). Lines marked `VERIFY` need checking. |
| Real-data Table 1 | **Not produced.** Run the three steps below on the machine with the data. |

## Run
```
Rscript 01_extract_ricu.R extract/                      # needs ricu + both datasets set up
python3 02_build_cohorts.py --src miiv --extract-dir extract --raw-dir <mimiciv>/icu --out-dir out
python3 02_build_cohorts.py --src eicu --extract-dir extract --raw-dir <eicu-crd> --out-dir out
python3 03_make_table1.py out
python3 tests/run_synthetic_test.py /some/scratch/dir    # should print ALL PASSED
```
`--raw-dir` for MIMIC-IV must contain `icustays.csv(.gz)`; for eICU, `patient.csv(.gz)` and `microLab.csv(.gz)`.
Raw data and the `extract/` and `out/` folders must stay out of Git (add to `.gitignore`).

## Outputs (all computed, nothing typed by hand)
`cohort_<src>.csv` (stay level), `flow_<src>.csv` (inclusion flow), `table1_<src>.csv`, `table1.md`,
`eicu_hospital_flags.csv` (per-hospital culture and antibiotic availability), `run_<src>.json` (arguments and input checksums).

## Definitions implemented
* Time axis: hours since ICU admission.
* t_c (main) = earliest of first antibiotic and first culture; culture-only; antibiotic-only.
* Inclusion: adult, first ICU stay per patient, no Sepsis-3 onset and no main t_c in the first 4 h.
* The cohort is fixed by the main t_c; the two variants are recomputed on it.
* eICU culture events come from the raw `microLab` table because ricu's `samp` concept has little eICU data.
* Table 1: stays, patients, hospitals, Sepsis-3 n, t_c before onset (n, %), onset minus t_c (median [IQR], h), for each t_c definition.

## Septic-stay groups (Rownak, 15 Nov)
Every septic stay is put in one group per t_c definition (columns `septic_group_main|cult|abx` in `cohort_<src>.csv`):
`tc_before_onset` (action before Sepsis-3 onset), `tc_at_or_after` (action at or after onset), `no_tc`. Rownak proposes that the primary
endpoint uses `tc_before_onset` only, with the others reported separately. The script reports all groups, so either denominator can be computed.
`patient_id` is kept in the cohort file; the script asserts one stay per patient, and the flow table counts patients who had more than one adult stay.

## Pending team decisions (defaults are switches, not final)
1. eICU main t_c is antibiotic-only (`--main-rule`, default `abx` for eICU, `both` for MIMIC-IV).
2. Antibiotic event: any first antibiotic vs start of a 3-day course (`--abx-rule any|course3d`, default `any`). The count of stays that differ is in Table 1.
3. Hospital exclusion rule for eICU: not applied. Prevalence under 15% is only flagged.

## Known limitations
* eICU stays have no absolute dates; "first stay per patient" orders by discharge year, health-system stay id and unit visit number, which may not be chronological.
* `course3d` ignores drug identity and death time (approximation of YAIB's rule).
* ricu culture times are sampling times; Kamran et al. used order times.
* Not read: the YAIB/ricu source code for the eICU suspicion-time logic (see the checklist in the work log).
