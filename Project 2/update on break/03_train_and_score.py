"""Train URA, B1, B4, B5 on MIMIC-IV train, tune lambda and thresholds on MIMIC-IV validation,
then score the MIMIC-IV TEST split and eICU. Writes the inputs that analysis.py expects.

  python 03_train_and_score.py --pilot_cfg config_pilot.yaml --analysis_cfg config_analysis.yaml \
         --data_dir data --i_confirm_protocol_frozen

Models (B4/B5 are PLACEHOLDER definitions; replace them if the protocol says otherwise):
  URA : two-head GRU, trained censored at t_c, score = logit p_s - lambda * logit p_c (lambda tuned on val)
  B1  : GRU with sepsis head only, score = logit p_s
  B4  : gradient-boosted trees on current-hour features, score = log-odds
  B5  : URA architecture trained WITHOUT censoring at t_c (ablation), lambda tuned on val
Thresholds are burden-matched on MIMIC-IV validation only and applied unchanged to test and eICU.
"""
import argparse, csv, json, os
import numpy as np, yaml
import pilot_ura as pu


def prep(d, mu, sd):
    return dict(X=((d["X"] - mu) / sd).astype("float32"), length=d["length"], onset_h=d["onset_h"], tc_h=d["tc_h"])


def choose_lambda(ls, lc, va, cfg, grid, crit, path):
    rows = [dict(lam=l, **pu.evaluate(ls - l * lc, va, cfg)) for l in grid]
    best = max(rows, key=lambda r: r[crit] if not np.isnan(r[crit]) else -1)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return best["lam"]


def gbm_fit(tr, seed):
    from sklearn.ensemble import HistGradientBoostingClassifier
    r, c = np.nonzero(tr["at_risk"]); rng = np.random.default_rng(seed)
    sel = rng.choice(len(r), min(len(r), 500_000), replace=False)
    x, y = tr["X"][r[sel], c[sel]], tr["ys"][r[sel], c[sel]]
    w = np.where(y == 1, np.clip((y == 0).sum() / max(y.sum(), 1), 1, 50), 1.0)
    return HistGradientBoostingClassifier(max_iter=200, early_stopping=True, random_state=seed).fit(x, y, sample_weight=w)


def gbm_logit(clf, X, chunk=512):
    N, T, F = X.shape; out = np.zeros((N, T), dtype="float32")
    for i in range(0, N, chunk):
        xc = X[i:i + chunk]; out[i:i + chunk] = clf.decision_function(xc.reshape(-1, F)).reshape(len(xc), T)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot_cfg", required=True); ap.add_argument("--analysis_cfg", required=True)
    ap.add_argument("--data_dir", default="data"); ap.add_argument("--i_confirm_protocol_frozen", action="store_true")
    a = ap.parse_args()
    if not a.i_confirm_protocol_frozen:
        raise SystemExit("This script scores the TEST split and eICU. Re-run with --i_confirm_protocol_frozen "
                         "once the protocol is frozen.")
    pc = yaml.safe_load(open(a.pilot_cfg)); ac = yaml.safe_load(open(a.analysis_cfg))
    pu.set_seed(pc["seed"]); H, grid = pc["horizon_h"], ac["burden_grid"]
    out = pc["outdir"] + "_final"; os.makedirs(out, exist_ok=True); os.makedirs(ac["in_dir"], exist_ok=True)

    mi = dict(np.load(f"{a.data_dir}/miiv_all.npz")); ei = dict(np.load(f"{a.data_dir}/eicu_all.npz"))
    tr_k = mi["split"] == "train"
    mu = mi["X"][tr_k].reshape(-1, mi["X"].shape[-1]).mean(0); sd = mi["X"][tr_k].reshape(-1, mi["X"].shape[-1]).std(0) + 1e-6
    sub = lambda k: {c: mi[c][k] for c in ("X", "length", "onset_h", "tc_h")}
    data = {"train": prep(sub(tr_k), mu, sd), "val": prep(sub(mi["split"] == "val"), mu, sd)}
    sets = {"miiv": (prep(sub(mi["split"] == "test"), mu, sd), mi["cluster"][mi["split"] == "test"]),
            "eicu": (prep({c: ei[c] for c in ("X", "length", "onset_h", "tc_h")}, mu, sd), ei["cluster"])}
    for D in list(data.values()) + [s[0] for s in sets.values()]: pu.labels_masks(D, H)
    va = data["val"]; models = ac["models"]
    scoring = {ds: {} for ds in sets}; sc_val = {}; chosen = {}

    def add(name, f_val, f_ds):                    # f_*: X -> (score, logit)
        sc_val[name] = f_val(va["X"])
        for ds, (D, _) in sets.items(): scoring[ds][name] = f_ds(D["X"])

    for name, kind in (("B1", "b1"), ("URA", "ura"), ("B5", "ura_nocens")):
        if name not in models: continue
        m = pu.train_model(kind, data, pc, out)
        if kind == "b1":
            f = lambda X, m=m: (lambda ls: (ls, ls))(pu.predict(m, X)[0]); add(name, f, f)
        else:
            lam = choose_lambda(*pu.predict(m, va["X"]), va, pc, pc["lambda_grid"], pc["lambda_criterion"],
                                f"{out}/lambda_selection_{name}.csv"); chosen[name] = lam
            f = lambda X, m=m, lam=lam: (lambda ls, lc: (ls - lam * lc, ls))(*pu.predict(m, X)); add(name, f, f)
    if "B4" in models:
        clf = gbm_fit(data["train"], pc["seed"]); f = lambda X: (lambda z: (z, z))(gbm_logit(clf, X)); add("B4", f, f)

    thr = {ds: {} for ds in sets}
    for name in models:
        t = {str(b): float(pu.burden_threshold(sc_val[name][0], va["at_risk"], b, pc["snooze_h"])[0]) for b in grid}
        for ds in sets: thr[ds][name] = t
    for ds, (D, cl) in sets.items():
        np.savez(f"{ac['in_dir']}/{ds}_meta.npz", onset_h=D["onset_h"], tc_h=D["tc_h"], length=D["length"], cluster=cl)
        for name in models:
            s, lg = scoring[ds][name]
            np.save(f"{ac['in_dir']}/{ds}_{name}_score.npy", s.astype("float32"))
            np.save(f"{ac['in_dir']}/{ds}_{name}_logit.npy", lg.astype("float32"))
    json.dump(thr, open(f"{ac['in_dir']}/thresholds.json", "w"), indent=1)
    json.dump(dict(lambda_selected=chosen), open(f"{out}/lambda_selected.json", "w"))
    print("lambda selected on validation:", chosen, "| inputs written to", ac["in_dir"])


if __name__ == "__main__":
    main()
