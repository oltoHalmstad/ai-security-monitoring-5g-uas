"""Recovery-label sensitivity (revision R1): relabel the post-attack recovery window to 5 / 10 / 15 s using the
archived manifests, keep the dedicated suspicious-scenario labels unchanged, and refit the all-feature HGB pipeline on
frozen outer run folds (StratifiedGroupKFold, random_state=42, computed once on the archived labels).
Also writes the frozen fold assignment and the out-of-fold predictions of the primary (10 s) policy.
Run from the repository root with the Zenodo CSVs under data/ and manifests under manifests/."""
from pathlib import Path
import glob, hashlib, json, warnings
import numpy as np, pandas as pd, yaml
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
exec((ROOT / "analysis/reproduce_manuscript_analysis.py").read_text(encoding="utf-8").split("if not SYN.exists()")[0])
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "revision_R1"; OUT.mkdir(parents=True, exist_ok=True)
COS = ROOT / "data/cosimulation/drone_network_telemetry_cosim.csv"
cos = pd.read_csv(COS)
sha = hashlib.sha256(COS.read_bytes()).hexdigest()
cos["t"] = (pd.to_datetime(cos.timestamp, format="ISO8601") - pd.Timestamp("2026-01-01T00:00:00+00:00")).dt.total_seconds()
feats = [c for c in cos.columns if c not in exclude and c != "t"]

# ---- manifests: reproduce archived labels and derive alternative recovery policies
manifests = {}
for f in sorted(glob.glob(str(ROOT / "manifests/*.yaml"))):
    m = yaml.safe_load(open(f)); manifests[m["mission_id"]] = m
def labels_for(policy_sec):
    lab = pd.Series("normal", index=cos.index); stage = pd.Series("none", index=cos.index)
    for rid, m in manifests.items():
        d = cos[cos.mission_id == rid]
        wins = m["label_windows"]
        for w in wins:
            if w.get("attack_stage") == "recovery": continue
            sel = (d.t >= w["start_sec"]) & (d.t < w["end_sec"]); lab[d.index[sel]] = w["incident_label"]
        rec = [w for w in wins if w.get("attack_stage") == "recovery"]
        for w in rec:  # archived recovery window starts where the last malicious window ends
            s = w["start_sec"]; e = s + policy_sec
            sel = (d.t >= s) & (d.t < e) & (lab[d.index] != "malicious"); lab[d.index[sel]] = "suspicious"; stage[d.index[sel]] = "recovery"
    return lab, stage
lab10, stage10 = labels_for(10)
assert (lab10 == cos.incident_label).all(), "archived labels not reproduced"
policies = {5: labels_for(5), 10: (lab10, stage10), 15: labels_for(15)}

# ---- frozen folds from archived labels
cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
folds = list(cv.split(cos[feats], cos.incident_label, cos.mission_id))
assign = pd.DataFrame({"mission_id": cos.mission_id, "fold": -1})
for k, (_, te) in enumerate(folds): assign.loc[te, "fold"] = k + 1
fold_map = assign.drop_duplicates().sort_values(["fold", "mission_id"]); fold_map.to_csv(OUT / "frozen_fold_assignment_seed42.csv", index=False)

rows = []; oof_primary = None
for sec, (lab, stage) in policies.items():
    pred = pd.Series(index=cos.index, dtype=object); f1s = []
    for k, (tr, te) in enumerate(folds):
        m = hgb_pipe(cos.iloc[tr], feats); m.fit(cos.iloc[tr][feats], lab.iloc[tr]); p = m.predict(cos.iloc[te][feats]); pred.iloc[te] = p
        f1s.append(f1_score(lab.iloc[te], p, average="macro", zero_division=0))
    pr, rc, fc, sup = precision_recall_fscore_support(lab, pred, labels=classes, zero_division=0)
    sus = lab == "suspicious"; rec = sus & (stage == "recovery"); scen = sus & ~rec
    rows.append(dict(recovery_sec=sec, relabelled_rows_vs_10s=int((lab != lab10).sum()), suspicious_support=int(sus.sum()), recovery_rows=int(rec.sum()), scenario_rows=int(scen.sum()),
                     macro_f1_mean=np.mean(f1s), macro_f1_sd=np.std(f1s, ddof=1), suspicious_precision=pr[1], suspicious_recall=rc[1], suspicious_f1=fc[1],
                     malicious_f1=fc[2], normal_f1=fc[0], recall_scenario_rows=(pred[scen] == "suspicious").mean(), recall_recovery_rows=(pred[rec] == "suspicious").mean() if rec.sum() else np.nan,
                     recovery_rows_pred_normal=int((pred[rec] == "normal").sum()), recovery_rows_pred_malicious=int((pred[rec] == "malicious").sum()),
                     scenario_rows_pred_normal=int((pred[scen] == "normal").sum()), scenario_rows_pred_malicious=int((pred[scen] == "malicious").sum())))
    if sec == 10:
        oof_primary = cos[["mission_id", "timestamp", "source_component", "destination_component", "incident_label"]].assign(fold=assign.fold, predicted_label=pred.values)
res = pd.DataFrame(rows); res.to_csv(OUT / "recovery_label_sensitivity.csv", index=False); print(res.round(3).to_string())
oof_primary.to_csv(OUT / "oof_predictions_all_HGB_seed42.csv", index=False)
json.dump({"input": str(COS.relative_to(ROOT)), "sha256": sha, "n_rows": int(len(cos)), "folds": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42) on archived labels",
           "pipeline": "hgb_pipe (all features)", "policies_sec": [5, 10, 15], "note": "Recovery window re-derived from manifest label_windows (attack_stage=recovery start); dedicated suspicious scenarios unchanged; recovery after the final burst only, as archived."},
          open(OUT / "recovery_label_sensitivity_provenance.json", "w"), indent=1)
print("fold map:", fold_map.groupby("fold").mission_id.count().to_dict())
