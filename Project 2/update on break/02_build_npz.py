"""Build dense hourly arrays from the R export.

  python 02_build_npz.py --src miiv      # FIRST: computes train medians, writes the train/val file
  python 02_build_npz.py --src eicu      # SECOND: reuses the MIMIC medians and feature order

Writes to --out_dir:
  miiv_all.npz, miiv_train_val.npz (no test rows; this is what pilot_ura.py reads), eicu_all.npz
  feature_stats.json (feature names + train medians from MIMIC-IV)
Split (MIMIC-IV only): by patient (cluster), seeded random. eICU is external: split = 'test' for all.
Missing values: forward fill within stay, then MIMIC train median; plus a 'measured this hour' flag.
"""
import argparse, json, os
import numpy as np, pandas as pd


def ffill_T(A):
    idx = np.where(~np.isnan(A), np.arange(A.shape[1])[None, :], 0)
    np.maximum.accumulate(idx, axis=1, out=idx)
    return np.take_along_axis(A, idx, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, choices=["miiv", "eicu"])
    ap.add_argument("--in_dir", default="outputs"); ap.add_argument("--out_dir", default="data")
    ap.add_argument("--t_max", type=int, default=168); ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--frac", type=float, nargs=3, default=[0.70, 0.15, 0.15])
    ap.add_argument("--no_indicators", action="store_true"); a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True); T = a.t_max

    info = pd.read_csv(f"{a.in_dir}/stay_info_{a.src}.csv")
    feat = pd.read_csv(f"{a.in_dir}/features_{a.src}.csv.gz")
    stats_p = f"{a.out_dir}/feature_stats.json"
    if a.src == "eicu":
        names = json.load(open(stats_p))["names"]
        for c in names:
            if c not in feat.columns: feat[c] = np.nan; print("eICU lacks feature:", c)
    else:
        names = [c for c in feat.columns if c not in ("id", "hour")]

    n0 = len(info)
    info = info.dropna(subset=["length_h", "cluster"]).copy()
    info["length"] = np.clip(np.floor(info.length_h), 0, T).astype(int)
    info = info[info.length >= 1]
    late = info.onset_h.notna() & (info.onset_h >= T)
    print(f"{a.src}: {n0} cohort stays -> dropped {n0 - len(info)} (no length/cluster/zero length) "
          f"and {int(late.sum())} sepsis stays with onset >= {T} h")
    info = info[~late].reset_index(drop=True)

    N, F = len(info), len(names)
    row = pd.Series(np.arange(N), index=info.id)
    feat = feat[feat.id.isin(row.index)]
    r = row.loc[feat.id].values; h = feat.hour.values.astype(int); length = info.length.values
    ok = h < length[r]
    X = np.full((N, T, F), np.nan, dtype=np.float32)
    for j, nm in enumerate(names):
        v = feat[nm].values; m = ok & ~np.isnan(v); X[r[m], h[m], j] = v[m]
    ind = None if a.no_indicators else (~np.isnan(X)).astype(np.float32)
    for j in range(F): X[:, :, j] = ffill_T(X[:, :, j])
    age = np.repeat(info.age.fillna(info.age.median()).values.astype(np.float32)[:, None, None], T, 1)
    X = np.concatenate([X, age] + ([ind] if ind is not None else []), axis=2)
    all_names = names + ["age"] + ([f"{n}_measured" for n in names] if ind is not None else [])

    # split
    if a.src == "miiv":
        rng = np.random.default_rng(a.seed); cl = info.cluster.values; u = rng.permutation(np.unique(cl))
        cut1, cut2 = int(a.frac[0] * len(u)), int((a.frac[0] + a.frac[1]) * len(u))
        lab = {c: "train" for c in u[:cut1]}; lab.update({c: "val" for c in u[cut1:cut2]}); lab.update({c: "test" for c in u[cut2:]})
        split = np.array([lab[c] for c in cl])
        tr = split == "train"; sub = X[tr][:, :, :F]
        flat = sub.reshape(-1, F)[rng.choice(sub.shape[0] * T, min(2_000_000, sub.shape[0] * T), replace=False)]
        med = np.nan_to_num(np.nanmedian(flat, axis=0), nan=0.0)
        json.dump(dict(names=names, medians=med.tolist()), open(stats_p, "w"))
    else:
        split = np.array(["test"] * N); med = np.array(json.load(open(stats_p))["medians"])
    for j in range(F):                                   # remaining NaN -> MIMIC train median
        col = X[:, :, j]; col[np.isnan(col)] = med[j]

    common = dict(X=X, length=length, onset_h=info.onset_h.values.astype(float), tc_h=info.tc_h.values.astype(float),
                  split=split, cluster=info.cluster.values.astype(np.int64), stay_id=info.id.values.astype(np.int64),
                  feature_names=np.array(all_names))
    np.savez(f"{a.out_dir}/{a.src}_all.npz", **common)
    if a.src == "miiv":
        k = split != "test"
        np.savez(f"{a.out_dir}/miiv_train_val.npz", **{c: common[c][k] for c in ("X", "length", "onset_h", "tc_h", "split")})
    for s in np.unique(split):
        k = split == s; print(f"{a.src} {s}: stays={k.sum()}, sepsis={(~np.isnan(common['onset_h'][k])).sum()}")
    print("features:", len(all_names), "| array shape", X.shape)


if __name__ == "__main__":
    main()
