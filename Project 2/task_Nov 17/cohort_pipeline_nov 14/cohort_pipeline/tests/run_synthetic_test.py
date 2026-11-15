#!/usr/bin/env python3
"""Checks the cohort logic on SYNTHETIC data with hand-worked answers.
This tests the Python logic only. It says nothing about ricu or the real databases.
Usage: python3 tests/run_synthetic_test.py <work_dir>"""
import subprocess, sys
from pathlib import Path
import pandas as pd

work = Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent.parent
LOS = 200.0

# ---------- MIMIC-IV-like ----------
# id: (patient, intime, age, los, onset, abx hours, culture hours)
M = {
 1: (101, "2020-01-01", 17, LOS, None, [], []),                      # minor -> excluded
 2: (102, "2020-01-01", 60, LOS, None, [], []),                      # first stay of patient 102 -> kept
 22:(102, "2020-06-01", 60, LOS, None, [], []),                      # second stay -> excluded
 3: (103, "2020-01-01", 60, LOS, None, [2, 26, 50], []),             # t_c 2 h -> excluded
 4: (104, "2020-01-01", 60, LOS, 3.0, [], []),                       # onset 3 h -> excluded
 5: (105, "2020-01-01", 60, LOS, 20.0, [10, 34, 58], [12]),          # septic, tc 10, onset-tc 10
 6: (106, "2020-01-01", 60, LOS, 8.0, [9, 33, 57], [8]),             # septic, tc 8 = onset -> not before
 7: (107, "2020-01-01", 60, LOS, 30.0, [], []),                      # septic, no t_c
 8: (108, "2020-01-01", 60, LOS, None, [15, 39, 63], []),            # non-septic, tc 15
 9: (109, "2020-01-01", 60, LOS, None, [], []),                      # non-septic, nothing
 10:(110, "2020-01-01", 60, LOS, 25.0, [30, 54, 78], []),            # septic, onset BEFORE tc (-5)
 11:(111, "2020-01-01", 60, 100.0, None, [6], []),                   # one-off dose: any rule tc 6, course rule none
 12:(112, "2020-01-01", None, LOS, None, [], []),                    # missing age -> excluded
}
d = work / "miiv_extract"; r = work / "miiv_raw"; d.mkdir(exist_ok=True); r.mkdir(exist_ok=True)
pd.DataFrame([{"stay_id": k, "los_h": v[3], "age": v[2], "onset_h": v[4]} for k, v in M.items()]).to_csv(d / "stays_miiv.csv", index=False)
ev = [{"stay_id": k, "kind": "abx", "hour": h} for k, v in M.items() for h in v[5]] + \
     [{"stay_id": k, "kind": "samp", "hour": h} for k, v in M.items() for h in v[6]]
pd.DataFrame(ev).to_csv(d / "events_miiv.csv", index=False)
pd.DataFrame([{"subject_id": v[0], "stay_id": k, "intime": v[1]} for k, v in M.items()]).to_csv(r / "icustays.csv", index=False)

# ---------- eICU-like ----------
# id: (patient, hospital, age, los, onset, abx hours, culture offsets in minutes)
E = {
 1: ("p1", 10, 70, LOS, 20.0, [10, 34, 58], [600]),      # hospital 10 has cultures; septic, tc(abx) 10
 2: ("p2", 10, 70, LOS, None, [12, 36, 60], []),         # non-septic, tc 12
 3: ("p3", 20, 70, LOS, 14.0, [8, 32, 56], []),          # hospital 20 has no cultures; septic, tc 8
 4: ("p4", 20, 70, LOS, None, [], []),                   # nothing
 5: ("p5", 20, 70, LOS, None, [2, 26, 50], []),          # tc 2 h -> excluded
}
d = work / "eicu_extract"; r = work / "eicu_raw"; d.mkdir(exist_ok=True); r.mkdir(exist_ok=True)
pd.DataFrame([{"stay_id": k, "los_h": v[3], "age": v[2], "onset_h": v[4]} for k, v in E.items()]).to_csv(d / "stays_eicu.csv", index=False)
pd.DataFrame([{"stay_id": k, "kind": "abx", "hour": h} for k, v in E.items() for h in v[5]]).to_csv(d / "events_eicu.csv", index=False)
pd.DataFrame([{"uniquepid": v[0], "patientunitstayid": k, "hospitalid": v[1], "patienthealthsystemstayid": k,
               "unitvisitnumber": 1, "hospitaldischargeyear": 2014} for k, v in E.items()]).to_csv(r / "patient.csv", index=False)
pd.DataFrame([{"patientunitstayid": k, "culturetakenoffset": o} for k, v in E.items() for o in v[6]]).to_csv(r / "microLab.csv", index=False)

out = work / "out"
def run(src, *extra):
    cmd = [sys.executable, "-I", str(here / "02_build_cohorts.py"), "--src", src, "--extract-dir", str(work / f"{src}_extract"),
           "--raw-dir", str(work / f"{src}_raw"), "--out-dir", str(out), *extra]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
run("miiv"); run("eicu")
subprocess.run([sys.executable, "-I", str(here / "03_make_table1.py"), str(out)], check=True, stdout=subprocess.DEVNULL)

def t1(src):
    t = pd.read_csv(out / f"table1_{src}.csv", dtype=str)
    return dict(zip(t.metric, t.value))
fails = []
def check(label, got, want):
    ok = str(got) == str(want)
    print(("PASS " if ok else "FAIL ") + f"{label}: got {got!r}, want {want!r}")
    if not ok: fails.append(label)

m = t1("miiv")
flow = pd.read_csv(out / "flow_miiv.csv")
check("miiv final cohort", m["ICU stays (final cohort)"], 8)
check("miiv flow last row", flow.n_stays.iloc[-1], 8)
check("miiv Sepsis-3 n", m["Sepsis-3 n"], 4)
check("miiv main stays with t_c", m["[main] stays with t_c"], 5)
check("miiv main septic with t_c", m["[main] septic stays with t_c"], 3)
check("miiv main before onset", m["[main] septic stays, t_c before onset (n)"], 1)
check("miiv main onset-tc", m["[main] onset minus t_c, h, median [IQR] (septic with t_c)"], "0.0 [-2.5, 5.0]")
check("miiv main septic without t_c", m["[main] septic stays with no t_c"], 1)
check("miiv culture-only septic with t_c", m["[culture-only] septic stays with t_c"], 2)
check("miiv culture-only before onset", m["[culture-only] septic stays, t_c before onset (n)"], 1)
check("miiv culture-only onset-tc", m["[culture-only] onset minus t_c, h, median [IQR] (septic with t_c)"], "4.0 [2.0, 6.0]")
check("miiv antibiotic-only before onset", m["[antibiotic-only] septic stays, t_c before onset (n)"], 1)
check("miiv main t_c at/after onset", m["[main] septic stays, t_c at or after onset (n)"], 2)
check("miiv groups add up", int(m["[main] septic stays, t_c before onset (n)"]) + int(m["[main] septic stays, t_c at or after onset (n)"]) , 3)
coh = pd.read_csv(out / "cohort_miiv.csv")
check("miiv septic_group_main counts", {k: int(v) for k, v in coh.septic_group_main.value_counts().items()},
      {"not_septic": 4, "tc_at_or_after": 2, "tc_before_onset": 1, "no_tc": 1})
check("miiv patient ids unique", bool(coh.patient_id.is_unique), True)
check("miiv hospitals", m["hospitals"], 1)
check("miiv rule differs (stay 11)", m["stays where t_c(main) differs: any antibiotic vs course start"], 1)

e = t1("eicu")
check("eicu final cohort", e["ICU stays (final cohort)"], 4)
check("eicu hospitals", e["hospitals"], 2)
check("eicu Sepsis-3 n", e["Sepsis-3 n"], 2)
check("eicu main (antibiotic) before onset", e["[main] septic stays, t_c before onset (n)"], 2)
check("eicu main onset-tc", e["[main] onset minus t_c, h, median [IQR] (septic with t_c)"], "8.0 [7.0, 9.0]")
check("eicu culture-only stays with t_c", e["[culture-only] stays with t_c"], 1)
check("eicu t_c rule", e["t_c(main) rule used"], "abx; antibiotic rule any")
h = pd.read_csv(out / "eicu_hospital_flags.csv").set_index("hospital_id")
check("eicu hospital 20 flagged no cultures", bool(h.loc[20, "flag_no_cultures"]), True)
check("eicu hospital 10 not flagged", bool(h.loc[10, "flag_no_cultures"]), False)
check("eicu hospitals with no cultures", e["hospitals with no recorded cultures (all adult stays)"], 1)

# the course-start option must change stay 11 only
run("miiv", "--abx-rule", "course3d")
m2 = t1("miiv")
check("course3d: stays with t_c", m2["[main] stays with t_c"], 4)
print("\nALL PASSED" if not fails else f"\n{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
