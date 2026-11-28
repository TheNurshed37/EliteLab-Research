#!/usr/bin/env bash
# Full pipeline. Edit MIIV_DIR / EICU_DIR in 00_cohorts.R and 01_export_features.R first,
# and set IMPORT <- TRUE in 00_cohorts.R on the very first run.
set -euo pipefail

Rscript 00_cohorts.R                      # 1. cohorts, t_c, Table 1
Rscript 01_export_features.R              # 2. hourly features + stay info
python 02_build_npz.py --src miiv         # 3. dense arrays (MIMIC-IV first: sets medians and split)
python 02_build_npz.py --src eicu
sed -i 's#^data_npz:.*#data_npz: data/miiv_train_val.npz#' config_pilot.yaml
python pilot_ura.py --config config_pilot.yaml          # 4. pilot on train/val only (no test)

# ---- STOP HERE until the protocol is frozen and the team has read the pilot results ----
# Set h4.margin in config_analysis.yaml, then run the lines below (they use the TEST split and eICU).
python 03_train_and_score.py --pilot_cfg config_pilot.yaml --analysis_cfg config_analysis.yaml \
       --data_dir data --i_confirm_protocol_frozen      # 5. train 4 models, tune on val, score test + eICU
python analysis.py --config config_analysis.yaml        # 6. bootstrap, Holm, H4, figure 1
