# Patch list for sepsis_code_corrected.ipynb
Apply in order. Every edit names the cell by its title comment or markdown heading. The code was syntax-checked and the new helper functions (E8, E9) were tested on synthetic data. Nothing was run on real PhysioNet or MIMIC-IV data.

## E1. LightGBM early stopping (Cell 4, `train_lgbm_model`)
Put the metric in the constructor, so log-loss is not tracked, and stop on the first metric only.
```python
def train_lgbm_model(data):
    y = data["train"]["y"]
    m = LGBMClassifier(n_estimators=CFG["lgbm_trees"], learning_rate=0.05, num_leaves=63, subsample=0.8, subsample_freq=1,
                       colsample_bytree=0.8, scale_pos_weight=_pos_weight(y), n_jobs=-1, random_state=SEED, verbose=-1,
                       metric="average_precision")                      # <- ONLY this metric is evaluated
    m.fit(data["train"]["X"], y, eval_set=[(data["es"]["X"], data["es"]["y"])],
          callbacks=[lgb.early_stopping(25, first_metric_only=True, verbose=False)])
    print(f"[LightGBM] best iteration = {m.best_iteration_} of {CFG['lgbm_trees']}")   # should be well above ~30
    return m
```

## E2. Hard unit check (Cell 10, right after `dist = compare_feature_distributions(...)`)
Replace the `compare_feature_distributions(raw_df, mimic_df)` line and add the assert. This uses the development patients as the reference.
```python
ref_df = raw_df[raw_df.patient_id.isin(SPLITS["train_all"])]
dist = compare_feature_distributions(ref_df, mimic_df); dist.to_csv(RESULTS_DIR / "mimic_vs_physionet_feature_check.csv", index=False)
UNIT_CHECK_EXEMPT = {"HospAdmTime", "ICULOS", "Age"}       # genuine population differences; edit deliberately, not to silence the check
bad = dist[(dist.shift_in_ref_iqr.abs() > 2) & ~dist.feature.isin(UNIT_CHECK_EXEMPT)]
assert bad.empty, f"Possible unit/scale mismatch - fix before any experiment:\n{bad.round(2).to_string(index=False)}"
```

## E3. ICU-type mapping (Cell 9, `harmonize_mimic_to_physionet`)
Replace the `micu`/`sicu` lines and print the counts, so the rule is a visible decision.
```python
    cu = df["first_careunit"].fillna("").str.upper()
    other_units = cu.str.contains("CARDIAC|CORONARY|NEURO")
    micu = cu.str.contains("MEDICAL") & ~cu.str.contains("SURGICAL") & ~other_units
    sicu = (cu.str.contains("SURGICAL") | cu.str.contains("TRAUMA")) & ~cu.str.contains("MEDICAL") & ~other_units   # TSICU -> SICU
    df["Unit1"] = micu.astype(np.float32); df["Unit2"] = sicu.astype(np.float32)
    print(df.drop_duplicates("patient_id")["first_careunit"].value_counts().to_string())   # aggregate counts only
```

## E4. Count onsets beyond the 336 h grid (Cell 9, `MIMIC_CONSORT_SQL` select list)
Add one line before the closing quotes of the SELECT, with a comma after the previous line:
```sql
       (SELECT COUNTIF(onset_hour > 335) FROM valid_cohort) AS n_onset_after_grid_cap,
```
Remove the trailing comma if it is the last item. If this count is not tiny, raise the 335 cap in `GENERATE_ARRAY`, or report it as a limitation.

## E5. Platt convergence check (Cell 8, inside `fit_candidate`, after `platt = fit_platt(...)`)
```python
    _chk = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(va_raw).reshape(-1, 1), data["val"]["y"])
    assert abs(_chk.coef_[0, 0] - platt["b"]) < 0.02 and abs(_chk.intercept_[0] - platt["a"]) < 0.05, ("Platt mismatch", platt, _chk.coef_, _chk.intercept_)
```

## E6. Reproducible code release
1. Move `CausalSepsisPreprocessor`, the model classes, `build_seq_model` and the helper functions into `sepsis_lib.py` (`%%writefile sepsis_lib.py`), and `from sepsis_lib import *` in the notebook. Re-freeze the models afterwards, because the old `.joblib` files point at `__main__`.
2. Generate `requirements.txt` from the versions already in `results/versions.json`.
3. Add the TRIPOD+AI checklist as a separate file.
4. Publish only aggregate files from `results/`.

## E7. Methods text for the metric definitions (paper, not code)
"A septic stay counts as detected if at least one alert falls within [-12 h, +3 h] of onset. Alerts earlier than 12 h before onset count as false alerts. Alerts more than 3 h after onset are reported separately and are not counted as false alerts. Stays whose onset falls after the 336-hour window are labelled non-septic by the label query."

## E8. Fixed-burden operating point (new cell after Cell 8; also use in Exp 1/3)
```python
def threshold_for_burden(probs, um, alerts_per_pday: float) -> float:
    """Threshold on VALIDATION probabilities that yields about `alerts_per_pday` hourly alerts per patient-day."""
    k = max(int(round(alerts_per_pday * um["lens"].sum() / 24.0)), 1)
    return float(np.sort(probs)[::-1][min(k, len(probs)) - 1])

BURDEN = 1.0     # alerts per patient-day; set to the team-agreed value (e.g. 0.5 in the URA design)
tau_burden = threshold_for_burden(CAND[BEST]["va_cal"], CAND[BEST]["val_um"], BURDEN)
# then, for any evaluation set:  evaluate_predictions(dfs, probs, tau_burden, um)  -> report as a third operating point
```

## E9. Alert episodes with a refractory period (new cell; reported next to hourly alerts)
```python
def alert_episodes_per_pday(probs, thr, um, refractory_h: int = 12) -> float:
    pred = probs >= thr; total = 0
    for s, e in zip(um["starts"], um["ends"]):
        idx = np.flatnonzero(pred[s:e]); last = -10**9
        for t in idx:
            if t - last >= refractory_h: total += 1; last = t
    return total / (um["lens"].sum() / 24.0)
```

## E10. Three seeds for the winning model (optional; matches the agreed small design)
Thread the seed through three places, then loop `for sd in (42, 43, 44)`, report the mean and range, and freeze only seed 42:
```python
def train_arch(arch, data, seed=SEED):
    set_seed(seed)
    if arch in SEQ_MODELS:
        return train_seq_model(arch, data, precompute_patient_utility_arrays(data["es"]["df"]), seed=seed)
    return {"LogReg": train_logreg_model, "RF": train_rf_model, "XGBoost": train_xgb_model, "LightGBM": train_lgbm_model}[arch](data)

def fit_candidate(arch, data, seed=SEED):
    model = train_arch(arch, data, seed)          # rest of the function unchanged
    ...
```
This is exact for GRU, LSTM and Transformer. The tree models use the global `random_state=SEED` and would need the same threading.
