# Team 1 pipeline: URA vs baselines (MIMIC-IV, eICU)

Cohorts, pilot training, statistics and Figure 1 for the npj Digital Medicine project.
Every manuscript number must come from these scripts (see `manuscript_numbers.csv`).

## Files

| Order | File | Purpose |
|---|---|---|
| 1 | `00_cohorts.R` | ricu pipeline. Builds MIMIC-IV 3.1 and eICU-CRD 2.0 cohorts, applies inclusion rules, derives Sepsis-3 onset and t_c (culture or antibiotic, culture-only, antibiotic-only), writes Table 1, cohort flow and the eICU hospital culture audit. |
| 1b | `01_export_features.R` | Exports hourly ricu features (vitals, labs, GCS, urine; no culture/antibiotic features) and per-stay info (length, patient cluster, onset, t_c). |
| 1c | `02_build_npz.py` | Builds dense arrays: forward fill, MIMIC train medians, measured flags, patient-level 70/15/15 split of MIMIC-IV; eICU is external. Writes `data/miiv_train_val.npz` (no test rows) for the pilot. |
| 2 | `config_pilot.yaml` | Settings for the pilot (seed, horizon, snooze, target burden, lambda grid, training). |
| 3 | `pilot_ura.py` | Trains URA and B1 on the MIMIC-IV **train/validation split only**; burden-matched thresholding; lambda selection on validation. Test rows are dropped at load. |
| 4 | `config_analysis.yaml` | Settings for the final analysis (datasets, models, bootstrap size, main burden, H4). |
| 5 | `analysis.py` | Cluster bootstrap, Holm correction, H4 non-inferiority, calibration, lead time over t_c, Figure 1. Imports from `pilot_ura.py`, so keep both in one folder. |
| 5a | `03_train_and_score.py` | Run before `analysis.py`. Trains URA, B1, B4, B5 on MIMIC-IV train, tunes lambda and burden thresholds on validation, scores the test split and eICU, writes the analysis inputs. Needs `--i_confirm_protocol_frozen`. |
| - | `run_all.sh` | Runs everything in order, with a stop line before the test-set steps. |

## Requirements

- R with `ricu` and `data.table` (stage 1)
- Python 3.10+: `numpy pandas pyyaml scikit-learn scipy matplotlib` and `torch` (pilot only)
- Credentialed PhysioNet access to MIMIC-IV 3.1 and eICU-CRD 2.0 (CITI training + DUA)

## Quick test without real data

```bash
python pilot_ura.py --config config_pilot.yaml --synthetic     # outputs/pilot_synthetic/
python analysis.py  --config config_analysis.yaml --demo       # demo_outputs/
```

Synthetic numbers are meaningless. They only prove the pipeline runs end to end.

## Real-data run order

1. **Cohorts.** Edit `MIIV_DIR`, `EICU_DIR` in `00_cohorts.R` (set `IMPORT <- TRUE` on first run), then `Rscript 00_cohorts.R`.
   Outputs in `outputs/`: `table1.csv`, `cohort_flow.csv`, `eicu_hospital_culture_audit.csv`, `eicu_suspicion_definition.txt`, `sessionInfo.txt`.
2. **Feature export** (not included): export hourly features from the YAIB/ricu cohort to one `.npz` (contract below).
3. **Pilot.** Set `data_npz` in `config_pilot.yaml`, then `python pilot_ura.py --config config_pilot.yaml`.
   Outputs in `outputs/pilot/`: `val_metrics.json`, `lambda_selection.csv`, loss logs, `config_used.yaml`.
4. **Analysis.** Only after the protocol is frozen (this touches test data). Prepare inputs (below), then `python analysis.py --config config_analysis.yaml`.
   Outputs in `outputs/analysis/`: `models_summary.csv`, `comparisons.csv`, `h4.csv`, `boot_draws.npz`, `manuscript_numbers.csv`, `figure1.pdf/png`.

## Input contracts

**Pilot `.npz`** (train/val rows only; export without test rows): `X` (N,T,F) imputed hourly features, `length`, `onset_h`, `tc_h` (NaN if none), `split` in `train|val|test`. Hour 0 = ICU admission.

**Analysis** (`in_dir`): `{ds}_meta.npz` (`onset_h`, `tc_h`, `length`, `cluster` = patient id), `{ds}_{model}_score.npy` (N,T alert score), optional `{ds}_{model}_logit.npy` (sepsis-head logit, for calibration), and `thresholds.json` (`{ds: {model: {"0.5": thr}}}`, fixed beforehand on validation, never tuned in the analysis).

## Definitions used

- Time zero is ICU admission. Exclusion: age < 18, onset or t_c earlier than 4 h after admission.
- t_c = earliest of body-fluid culture order or systemic antibiotic (variants: culture-only, antibiotic-only).
- Alert score (URA) = `logit p_s - lambda * logit p_c`; 8 h snooze; threshold set for 0.5 alerts per patient-day.
- Pre-suspicion sensitivity = share of Sepsis-3 stays with an alert before t_c.
- Bootstrap: 2,000 cluster resamples, same resamples for all models (paired). P = two-sided bootstrap tail P (floor about 0.001); McNemar exact P reported as a check. Holm across URA vs B1, B4, B5 within each dataset. H4: one-sided 97.5% lower bound against `-margin`.
- Null results are labelled "NULL" in `comparisons.csv` and `h4.csv`.

## Open items to confirm with the team

- **B1** is implemented as a GRU with a sepsis head only, no censoring. Replace if the protocol differs.
- **B4** (gradient-boosted trees on current-hour features) and **B5** (URA without censoring at t_c) are PLACEHOLDER definitions in `03_train_and_score.py`. Replace them if the protocol defines them differently.
- **Split:** MIMIC-IV is split by patient 70/15/15 with a seed. Replace with the team's fixed split if one exists.
- **Hours cap:** stays are truncated at 168 h and sepsis stays with onset after that are dropped (the count is printed). Use `--t_max` to change; the arrays are large (check memory).
- **H4** metric and margin: `h4.margin` is `null` on purpose; the script skips H4 until it is set.
- **Horizon** (`horizon_h: 6`) is a placeholder.
- **Cluster id** should be patient, not stay, if patients have several stays.
- Check how ricu `sep3` timestamps onset; if it equals the suspicion time, onset minus t_c is degenerate.
- Calibration logits come from models trained with a positive-class weight, so expect an intercept shift unless recalibrated.

## Status

- `analysis.py`: tested on synthetic data.
- `pilot_ura.py`: alert, snooze, burden and endpoint code tested with stand-in scores; the PyTorch training path has not been run yet.
- `01_export_features.R`: not run; `stay_windows`, `load_concepts` and the feature names are from memory.
- `02_build_npz.py`, `03_train_and_score.py`: tested end to end on synthetic data with a stand-in for the GRU (plumbing only).
- `00_cohorts.R`: not run; ricu calls were written from memory and should be checked against `?load_concepts` and `?sep3`.

## Reproducibility

Set seeds in the configs, commit scripts and configs together, keep `sessionInfo.txt` and `config_used.yaml`, and cite `manuscript_numbers.csv` as the source of every reported number.
