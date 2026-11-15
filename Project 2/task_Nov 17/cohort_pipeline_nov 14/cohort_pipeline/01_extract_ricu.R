#!/usr/bin/env Rscript
# Step 1 of 3: extract per-stay data through the open ricu pipeline (the same
# concept dictionary YAIB uses). Writes plain CSVs for 02_build_cohorts.py.
#
# Usage:   Rscript 01_extract_ricu.R <out_dir> [miiv] [eicu]
# Needs:   ricu + data.table installed, and MIMIC-IV 3.1 / eICU-CRD 2.0 set up
#          with ricu::setup_src_data() (credentialed PhysioNet access).
#
# STATUS: NOT YET RUN. Written from the ricu documentation without R or the data
# available. Lines marked VERIFY use ricu behaviour I could not confirm; run the
# script on a small subset first and compare against the ricu docs.

suppressPackageStartupMessages({ library(ricu); library(data.table) })

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 1) stop("usage: Rscript 01_extract_ricu.R <out_dir> [miiv] [eicu]")
out_dir <- args[1]
srcs <- if (length(args) > 1) args[-1] else c("miiv", "eicu")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

hrs <- function(x) as.numeric(x, units = "hours")

extract_src <- function(src) {
  message("== ", src)
  # ICU stay windows: hour 0 = ICU admission (ricu's relative time axis).
  sw <- as.data.table(stay_windows(src, id_type = "icustay", interval = hours(1L))) # VERIFY columns: id, start, end
  stays <- data.table(stay_id = sw[[1]], los_h = hrs(sw[["end"]]) - hrs(sw[["start"]]))

  # Age (static concept). VERIFY: eICU ages above 89 are coded as 90 by ricu.
  age <- as.data.table(load_concepts("age", src, verbose = FALSE))
  setnames(age, c("stay_id", "age")[seq_len(ncol(age))])
  stays <- merge(stays, age[, .(stay_id = get(names(age)[1]), age = as.numeric(age))],
                 by = "stay_id", all.x = TRUE)

  # Sepsis-3 onset: first hour where ricu's sep3 concept is TRUE.
  # VERIFY: sep3 is TRUE from the onset hour, so the first TRUE is the onset.
  s3 <- as.data.table(load_concepts("sep3", src, interval = hours(1L), verbose = FALSE))
  s3 <- s3[sep3 == TRUE]
  onset <- s3[, .(onset_h = min(hrs(get(names(s3)[2])))), by = .(stay_id = get(names(s3)[1]))]
  stays <- merge(stays, onset, by = "stay_id", all.x = TRUE)

  # Event hours: systemic antibiotic (abx) and body-fluid sampling (samp).
  # ricu's samp time is the SAMPLING time, not the order time (state this in Methods).
  get_events <- function(concept) {
    res <- tryCatch(as.data.table(load_concepts(concept, src, interval = hours(1L), verbose = FALSE)),
                    error = function(e) { message("  no ", concept, " for ", src, ": ", conditionMessage(e)); NULL })
    if (is.null(res) || nrow(res) == 0) return(data.table(stay_id = integer(), kind = character(), hour = numeric()))
    res <- res[get(concept) == TRUE]
    data.table(stay_id = res[[1]], kind = concept, hour = hrs(res[[2]]))
  }
  ev <- rbind(get_events("abx"), get_events("samp"))

  fwrite(stays, file.path(out_dir, sprintf("stays_%s.csv", src)))
  fwrite(ev,    file.path(out_dir, sprintf("events_%s.csv", src)))
  message("  stays: ", nrow(stays), "  events: ", nrow(ev))
}

for (s in srcs) extract_src(s)
writeLines(c(paste("ricu", as.character(packageVersion("ricu"))), format(Sys.time())),
           file.path(out_dir, "extract_log.txt"))
