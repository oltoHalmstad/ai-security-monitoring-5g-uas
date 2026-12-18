"""(a) Per-run diagnostics for the paired suspicious scenarios and baseline seeds from the primary OOF predictions.
(b) External hold-out: fit all-feature HGB and RF on all 43 experiment runs and score the 8 setup-stage runs
    (independent earlier executions, 2,440 rows, no recovery labels). Secondary evidence only.
(c) Run inventory from the manifests (scenario family, seed, window, duration, cells, load, radio, attack window)."""
from pathlib import Path
import glob, hashlib, warnings
import numpy as np, pandas as pd, yaml
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
exec((ROOT / "analysis/reproduce_manuscript_analysis.py").read_text(encoding="utf-8").split("if not SYN.exists()")[0])
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "revision_R1"; OUT.mkdir(parents=True, exist_ok=True)
cos = pd.read_csv(ROOT / "data/cosimulation/drone_network_telemetry_cosim.csv")
feats = [c for c in cos.columns if c not in exclude]

# (a) paired runs from OOF predictions
oof = pd.read_csv(OUT / "oof_predictions_all_HGB_seed42.csv")
d = oof[oof.mission_id.str.match(r"^(S\d|B_BASE)")]
g = d.groupby("mission_id").apply(lambda x: pd.Series({
    "fold": x.fold.iloc[0], "rows": len(x), "suspicious_rows": int((x.incident_label == "suspicious").sum()),
    "suspicious_recall": (x[x.incident_label == "suspicious"].predicted_label == "suspicious").mean() if (x.incident_label == "suspicious").any() else np.nan,
    "suspicious_to_normal": (x[x.incident_label == "suspicious"].predicted_label == "normal").mean() if (x.incident_label == "suspicious").any() else np.nan,
    "suspicious_to_malicious": (x[x.incident_label == "suspicious"].predicted_label == "malicious").mean() if (x.incident_label == "suspicious").any() else np.nan,
    "normal_rows": int((x.incident_label == "normal").sum()), "fpr_any": (x[x.incident_label == "normal"].predicted_label != "normal").mean()})).reset_index()
g.to_csv(OUT / "paired_runs_diagnostics_HGB_seed42.csv", index=False); print(g.round(3).to_string())

# (b) setup-stage hold-out
setup_path = ROOT / "data/cosimulation/setup_stage/drone_network_telemetry_cosim_setup.csv"
if setup_path.exists():
    s = pd.read_csv(setup_path)
    rows = []; fam_rows = []
    for name, maker in [("RF", rf_pipe), ("HGB", hgb_pipe)]:
        m = maker(cos, feats); m.fit(cos[feats], cos.incident_label); p = m.predict(s[feats])
        pr, rc, fc, _ = precision_recall_fscore_support(s.incident_label, p, labels=classes, zero_division=0)
        rows.append(dict(model=name, test_rows=len(s), accuracy=accuracy_score(s.incident_label, p), macro_f1=f1_score(s.incident_label, p, average="macro", zero_division=0),
                         suspicious_f1=fc[1], suspicious_recall=rc[1], malicious_f1=fc[2], malicious_recall=rc[2], normal_f1=fc[0],
                         normal_fpr=(p[(s.incident_label == "normal").values] != "normal").mean()))
        fam = s[s.incident_label == "malicious"].assign(pred=p[(s.incident_label == "malicious").values]).groupby("attack_type").pred.apply(lambda q: (q == "malicious").mean())
        print(name, "per-family recall on setup runs:", fam.round(3).to_dict())
        fam_rows.extend(dict(model=name, attack_type=k, malicious_rows=int((s.attack_type == k).sum()), recall_as_malicious=v) for k, v in fam.items())
    r = pd.DataFrame(rows); r["setup_sha256"] = hashlib.sha256(setup_path.read_bytes()).hexdigest(); r.to_csv(OUT / "setup_stage_holdout.csv", index=False); print(r.round(3).to_string())
    pd.DataFrame(fam_rows).to_csv(OUT / "setup_stage_holdout_per_family.csv", index=False)

# (c) run inventory
inv = []
for f in sorted(glob.glob(str(ROOT / "manifests/*.yaml"))):
    m = yaml.safe_load(open(f)); sim = m["simulation"]; a = m.get("attack", {})
    inv.append(dict(run_id=m["mission_id"], scenario_family=m["scenario_family"], seed=sim.get("seed"), drones=sim.get("drone_count"), speed_mps=sim.get("mission_speed_mps"), duration_sec=sim.get("duration_sec"),
                    window_sec=sim.get("aggregation_window_sec"), cells=sim.get("cells"), background_traffic=sim.get("background_traffic"), slice_profile=sim.get("network_slice_profile"),
                    wireless_condition=sim.get("wireless_condition"), mission_profile=sim.get("mission_profile"), attack_type=a.get("attack_type"), injection_point=a.get("injection_point"),
                    intensity=a.get("intensity"), attack_start_sec=a.get("start_sec"), attack_end_sec=a.get("end_sec"), trace_reference=f"flight_traces/{m['mission_id']}_pose.txt", manifest=f"manifests/{Path(f).name}"))
pd.DataFrame(inv).to_csv(OUT / "run_inventory.csv", index=False); print(pd.DataFrame(inv)[["run_id","seed","cells","background_traffic","wireless_condition","injection_point"]].to_string())
