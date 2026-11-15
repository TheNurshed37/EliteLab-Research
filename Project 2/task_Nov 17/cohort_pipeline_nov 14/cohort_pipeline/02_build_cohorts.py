#!/usr/bin/env python3
"""Step 2 of 3: build the cohort for one database and compute Table 1 counts.

Inputs (from 01_extract_ricu.R): stays_<src>.csv, events_<src>.csv
Raw PhysioNet tables (only patient/stay identifiers and eICU microLab are read):
  miiv : icustays.csv[.gz]                 (subject_id, stay_id, intime)
  eicu : patient.csv[.gz], microLab.csv[.gz]
Every number in the outputs is computed here; nothing is typed by hand.

Time axis: hours since ICU admission (hour 0 = admission).
Definitions
  t_c (main)       earliest of first systemic antibiotic and first body-fluid culture
  t_c (culture)    first body-fluid culture only
  t_c (antibiotic) first systemic antibiotic only
  Septic stay      ricu Sepsis-3 onset exists (onset_h not missing)
  onset - t_c      positive = suspicion action came BEFORE Sepsis-3 onset
  septic_group_*   per septic stay: tc_before_onset | tc_at_or_after | no_tc  (not_septic otherwise).
                   Which group(s) form the primary-endpoint denominator is a team decision;
                   the script reports all three so either choice can be computed.
Main-cohort rule: adult, first ICU stay per patient, and neither Sepsis-3 onset nor
main t_c within the first 4 h. The cohort is fixed by the MAIN t_c; the two variants
are recomputed on that same cohort.
"""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

VERSION = "0.1"
EXCL_H = 4.0


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def find(raw, *names):
    for n in names:
        for suf in ("", ".gz"):
            p = Path(raw) / (n + suf)
            if p.exists():
                return p
    sys.exit(f"missing raw table {names[0]} in {raw}")


def first_time(ev, kind):
    e = ev[ev.kind == kind]
    return e.groupby("stay_id").hour.min()


def course_start(hours, los, days=3):
    """First antibiotic hour from which antibiotics continue in every following
    24 h block for `days` days (or until the stay ends). Mirrors the YAIB rule
    used to exclude one-off prophylaxis; approximate: drug identity is not used."""
    hs = np.unique(np.asarray(hours, dtype=float))
    for h in hs:
        ok = True
        for k in range(1, days):
            lo = h + 24 * k
            if lo >= los:
                break
            i = np.searchsorted(hs, lo)
            if i >= len(hs) or hs[i] >= lo + 24:
                ok = False
                break
        if ok:
            return h
    return np.nan


def build(args):
    ex, raw, src = Path(args.extract_dir), args.raw_dir, args.src
    stays = pd.read_csv(ex / f"stays_{src}.csv")
    ev = pd.read_csv(ex / f"events_{src}.csv")
    inputs = {str(ex / f"stays_{src}.csv"): md5(ex / f"stays_{src}.csv"),
              str(ex / f"events_{src}.csv"): md5(ex / f"events_{src}.csv")}

    # ---- identifiers from the raw tables
    if src == "miiv":
        p = find(raw, "icustays.csv")
        ids = pd.read_csv(p, usecols=["subject_id", "stay_id", "intime"], parse_dates=["intime"])
        ids = ids.rename(columns={"subject_id": "patient_id", "intime": "order_key"})
        ids["hospital_id"] = 1
        ids["order_key"] = ids["order_key"].astype("int64")
        inputs[str(p)] = md5(p)
    else:
        p = find(raw, "patient.csv")
        ids = pd.read_csv(p, usecols=["uniquepid", "patientunitstayid", "hospitalid",
                                      "patienthealthsystemstayid", "unitvisitnumber",
                                      "hospitaldischargeyear"])
        # eICU has no absolute dates; stays of one patient are ordered by discharge year,
        # health-system stay id, then unit visit number. LIMITATION: id order is not
        # guaranteed chronological. Reported in the work log.
        ids = ids.sort_values(["uniquepid", "hospitaldischargeyear", "patienthealthsystemstayid",
                               "unitvisitnumber"])
        ids["order_key"] = ids.groupby("uniquepid").cumcount()
        ids = ids.rename(columns={"patientunitstayid": "stay_id", "uniquepid": "patient_id",
                                  "hospitalid": "hospital_id"})
        ids = ids[["patient_id", "stay_id", "hospital_id", "order_key"]]
        inputs[str(p)] = md5(p)
        # eICU culture events come from the raw microLab table (ricu has no usable samp)
        pm = find(raw, "microLab.csv", "microlab.csv")
        ml = pd.read_csv(pm, usecols=["patientunitstayid", "culturetakenoffset"])
        ml = ml.dropna().rename(columns={"patientunitstayid": "stay_id"})
        ml["hour"] = ml.culturetakenoffset / 60.0
        ml["kind"] = "samp"
        ev = pd.concat([ev[ev.kind != "samp"], ml[["stay_id", "kind", "hour"]]], ignore_index=True)
        inputs[str(pm)] = md5(pm)

    df = stays.merge(ids, on="stay_id", how="left")
    flow = [("ICU stays in extract", len(df))]
    df = df[df.patient_id.notna()]
    flow.append(("with identifiers in raw tables", len(df)))

    # ---- inclusion
    n_age_missing = int(df.age.isna().sum())
    df = df[df.age >= 18]
    flow.append((f"adults (age >= 18; {n_age_missing} with missing age dropped)", len(df)))
    flags = df.copy()  # adult stays, used for data-availability flags
    n_multi = int((df.groupby("patient_id").stay_id.transform("size") > 1).groupby(df.patient_id).first().sum())

    df = df.sort_values(["patient_id", "order_key"]).drop_duplicates("patient_id", keep="first")
    flow.append((f"first ICU stay per patient ({n_multi} patients had more than one adult stay; later stays dropped)", len(df)))

    # ---- suspicion times (all computed before the 4 h rule)
    evs = ev[ev.stay_id.isin(df.stay_id)]
    abx_any = first_time(evs, "abx")
    cult = first_time(evs, "samp")
    los = df.set_index("stay_id").los_h
    abx_course = {}
    for sid, g in evs[evs.kind == "abx"].groupby("stay_id"):
        abx_course[sid] = course_start(g.hour.values, los.get(sid, np.inf))
    abx_course = pd.Series(abx_course, dtype=float)
    abx = abx_course if args.abx_rule == "course3d" else abx_any

    df = df.set_index("stay_id")
    df["t_abx"] = abx.reindex(df.index)
    df["t_cult"] = cult.reindex(df.index)
    df["t_abx_any"] = abx_any.reindex(df.index)
    df["t_abx_course"] = abx_course.reindex(df.index)
    main_rule = args.main_rule or ("abx" if src == "eicu" else "both")
    df["t_main"] = df[["t_abx", "t_cult"]].min(axis=1) if main_rule == "both" else df["t_abx"]

    # ---- 4 h exclusion
    early_onset = df.onset_h < EXCL_H
    early_tc = df.t_main < EXCL_H
    n_o, n_t, n_b = int((early_onset & ~early_tc).sum()), int((early_tc & ~early_onset).sum()), int((early_onset & early_tc).sum())
    df = df[~(early_onset | early_tc)]
    flow.append((f"excluded onset or t_c < {EXCL_H:g} h (onset only {n_o}, t_c only {n_t}, both {n_b})", len(df)))
    flow.append(("final cohort", len(df)))
    df = df.reset_index()
    assert df.patient_id.is_unique, "cohort must have one stay per patient"

    # Group of each septic stay, per t_c definition:
    #   tc_before_onset  : t_c < onset  (action BEFORE sepsis onset)
    #   tc_at_or_after   : t_c >= onset (action at/after onset)
    #   no_tc            : no suspicion action in the stay
    #   not_septic       : no Sepsis-3 onset
    for g, col in {"main": "t_main", "cult": "t_cult", "abx": "t_abx"}.items():
        grp = np.select([df.onset_h.isna(), df[col].isna(), df[col] < df.onset_h],
                        ["not_septic", "no_tc", "tc_before_onset"], default="tc_at_or_after")
        df[f"septic_group_{g}"] = grp

    # ---- Table 1
    rows = []
    def add(metric, value):
        rows.append({"source": src, "metric": metric, "value": value})
    def qfmt(x):
        if len(x) == 0:
            return "NA"
        q1, md, q3 = np.percentile(x, [25, 50, 75])
        return f"{md:.1f} [{q1:.1f}, {q3:.1f}]"
    sep = df.onset_h.notna()
    add("ICU stays (final cohort)", len(df))
    add("patients", df.patient_id.nunique())
    add("hospitals", df.hospital_id.nunique())
    add("age, median [IQR]", qfmt(df.age.dropna().values))
    add("ICU length of stay, h, median [IQR]", qfmt(df.los_h.dropna().values))
    add("Sepsis-3 n", int(sep.sum()))
    add("Sepsis-3 %", f"{100 * sep.mean():.1f}" if len(df) else "NA")
    defs = {"main": "t_main", "culture-only": "t_cult", "antibiotic-only": "t_abx"}
    for name, col in defs.items():
        has = df[col].notna()
        s = df[sep & has]
        before = s[col] < s.onset_h
        add(f"[{name}] stays with t_c", int(has.sum()))
        add(f"[{name}] stays with t_c < {EXCL_H:g} h (variants only; not excluded)", int((df[col] < EXCL_H).sum()))
        add(f"[{name}] septic stays with t_c", len(s))
        add(f"[{name}] septic stays, t_c before onset (n)", int(before.sum()))
        add(f"[{name}] septic stays, t_c before onset (% of septic with t_c)", f"{100 * before.mean():.1f}" if len(s) else "NA")
        add(f"[{name}] onset minus t_c, h, median [IQR] (septic with t_c)", qfmt((s.onset_h - s[col]).values))
        add(f"[{name}] septic stays, t_c at or after onset (n)", int((~before).sum()))
        add(f"[{name}] septic stays with no t_c", int((sep & ~has).sum()))
    add("stays where t_c(main) differs: any antibiotic vs course start", int(
        ((df.t_abx_any != df.t_abx_course) & ~(df.t_abx_any.isna() & df.t_abx_course.isna())).sum()))
    add("t_c(main) rule used", f"{main_rule}; antibiotic rule {args.abx_rule}")

    # ---- eICU hospital data-availability flags (all adult stays, before exclusions)
    hosp = None
    if src == "eicu":
        fe = ev[ev.stay_id.isin(flags.stay_id)]
        flags = flags.assign(
            has_culture=flags.stay_id.isin(fe[fe.kind == "samp"].stay_id),
            has_abx=flags.stay_id.isin(fe[fe.kind == "abx"].stay_id),
            sepsis3=flags.onset_h.notna())
        hosp = flags.groupby("hospital_id").agg(
            n_stays=("stay_id", "size"), n_any_culture=("has_culture", "sum"),
            n_any_abx=("has_abx", "sum"), n_sepsis3=("sepsis3", "sum")).reset_index()
        hosp["share_with_culture"] = (hosp.n_any_culture / hosp.n_stays).round(4)
        hosp["share_with_abx"] = (hosp.n_any_abx / hosp.n_stays).round(4)
        hosp["sepsis3_prevalence"] = (hosp.n_sepsis3 / hosp.n_stays).round(4)
        hosp["flag_no_cultures"] = hosp.n_any_culture == 0
        hosp["flag_prev_lt_15pct"] = hosp.sepsis3_prevalence < 0.15  # descriptive; Moor et al. rule, not applied
        add("hospitals with no recorded cultures (all adult stays)", int(hosp.flag_no_cultures.sum()))
        add("hospitals in adult stays", len(hosp))

    return df, pd.DataFrame(rows), pd.DataFrame(flow, columns=["step", "n_stays"]), hosp, inputs, main_rule


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, choices=["miiv", "eicu"])
    ap.add_argument("--extract-dir", required=True)
    ap.add_argument("--raw-dir", required=True, help="folder with the raw PhysioNet tables")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--main-rule", choices=["both", "abx"], default=None,
                    help="t_c(main) built from culture+antibiotic ('both') or antibiotic only ('abx'). "
                         "Default: both for miiv, abx for eicu (pending team decision)")
    ap.add_argument("--abx-rule", choices=["any", "course3d"], default="any",
                    help="first antibiotic of any kind, or start of a course meeting the 3-day rule "
                         "(pending team decision)")
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df, t1, flow, hosp, inputs, main_rule = build(a)
    df.to_csv(out / f"cohort_{a.src}.csv", index=False)
    t1.to_csv(out / f"table1_{a.src}.csv", index=False)
    flow.to_csv(out / f"flow_{a.src}.csv", index=False)
    if hosp is not None:
        hosp.to_csv(out / "eicu_hospital_flags.csv", index=False)
    (out / f"run_{a.src}.json").write_text(json.dumps(
        {"pipeline_version": VERSION, "args": vars(a), "main_rule_used": main_rule, "input_md5": inputs}, indent=2))
    print(flow.to_string(index=False))
    print(t1.to_string(index=False))


if __name__ == "__main__":
    main()
