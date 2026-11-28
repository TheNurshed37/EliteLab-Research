# 01_export_features.R
# Exports hourly features and per-stay info for the cohorts written by 00_cohorts.R.
# Run AFTER 00_cohorts.R:  Rscript 01_export_features.R
# Output (outputs/): features_{miiv,eicu}.csv.gz  (long-wide: id, hour, one column per feature)
#                    stay_info_{miiv,eicu}.csv    (id, age, onset_h, tc_h, length_h, cluster)
# Time zero = ICU admission, 1 h grid. NO culture/antibiotic features are exported
# (they define t_c and would leak the suspicion label).

suppressPackageStartupMessages({library(ricu); library(data.table)})

MIIV_DIR <- "path/to/mimiciv/3.1"
EICU_DIR <- "path/to/eicu-crd/2.0"
OUT      <- "outputs"
T_MAX    <- 168   # hours kept per stay

FEATURES <- c("hr", "map", "sbp", "dbp", "resp", "temp", "o2sat",
              "crea", "bili", "plt", "lact", "wbc", "glu", "na", "k", "hgb", "bun",
              "ph", "po2", "pco2", "fio2", "gcs", "urine")   # unavailable ones are skipped with a message

export_src <- function(src, tag) {
  coh <- fread(file.path(OUT, sprintf("cohort_%s.csv", tag)))
  ids <- coh$id
  parts <- list()
  for (f in FEATURES) {
    x <- tryCatch(load_concepts(f, src, interval = hours(1L), verbose = FALSE), error = function(e) NULL)
    if (is.null(x)) { message("[", tag, "] feature not available, skipped: ", f); next }
    idv <- id_vars(x); tv <- index_var(x); vv <- data_vars(x)[1]
    d <- as.data.table(x)
    d <- d[, .(id = get(idv), hour = floor(as.numeric(get(tv), units = "hours")),
               feat = f, v = as.numeric(get(vv)))]
    d <- d[id %in% ids & hour >= 0 & hour < T_MAX & !is.na(v)]
    parts[[f]] <- d[, .(v = v[.N]), by = .(id, hour, feat)]
  }
  long <- rbindlist(parts)
  wide <- dcast(long, id + hour ~ feat, value.var = "v")
  fwrite(wide, file.path(OUT, sprintf("features_%s.csv.gz", tag)))
  message("[", tag, "] features used: ", paste(setdiff(names(wide), c("id", "hour")), collapse = ", "))

  # stay length in hours (from ricu stay windows; fallback = last observed hour + 1)
  sw0 <- tryCatch(stay_windows(src, interval = hours(1L)), error = function(e) NULL)
  if (!is.null(sw0)) {
    sw <- as.data.table(sw0); i2 <- id_vars(sw0)
    len <- sw[, .(id = get(i2), length_h = as.numeric(end, units = "hours") - as.numeric(start, units = "hours"))]
  } else {
    message("[", tag, "] stay_windows failed; using last observed hour + 1 as length")
    len <- wide[, .(length_h = max(hour) + 1), by = id]
  }

  # cluster = patient id (several stays per patient share one cluster)
  if (tag == "miiv") {
    ic <- fread(file.path(MIIV_DIR, "icu", "icustays.csv.gz"), select = c("stay_id", "subject_id"))
    cl <- ic[, .(id = stay_id, cluster = subject_id)]
  } else {
    pt <- fread(file.path(EICU_DIR, "patient.csv.gz"), select = c("patientunitstayid", "uniquepid"))
    cl <- pt[, .(id = patientunitstayid, cluster = as.integer(factor(uniquepid)))]
  }
  info <- Reduce(function(a, b) merge(a, b, by = "id", all.x = TRUE),
                 list(coh[, .(id, age, onset_h = onset, tc_h = tc_or)], len, cl))
  fwrite(info, file.path(OUT, sprintf("stay_info_%s.csv", tag)))
}

export_src("miiv", "miiv")
export_src("eicu", "eicu")
