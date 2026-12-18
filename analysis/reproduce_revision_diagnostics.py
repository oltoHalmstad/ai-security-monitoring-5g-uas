"""Reviewer-requested supplementary analyses, using the authors' own pipeline
(analysis/reproduce_manuscript_analysis.py) on the public co-simulation dataset."""
from pathlib import Path
import numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
src = open(ROOT / "analysis/reproduce_manuscript_analysis.py").read().split("if not SYN.exists()")[0]
exec(src)
ROOT = Path(__file__).resolve().parents[1]
from sklearn.metrics import confusion_matrix
OUT = ROOT / "results" / "revision_R1"; OUT.mkdir(parents=True, exist_ok=True)
cos = pd.read_csv(ROOT / "data/cosimulation/drone_network_telemetry_cosim.csv")
all_features = [c for c in cos.columns if c not in exclude]
sets = {"traffic+5g": traffic + ctx, "all": all_features}
makers = {"RF": rf_pipe, "HGB": hgb_pipe}

def oof(df, features, maker, seed):
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    pred = pd.Series(index=df.index, dtype=object); fold_id = pd.Series(index=df.index, dtype=int); f1s=[]; accs=[]
    for k,(tr,te) in enumerate(cv.split(df[features], df.incident_label, df.mission_id)):
        m = maker(df.iloc[tr], features); m.fit(df.iloc[tr][features], df.iloc[tr].incident_label)
        p = m.predict(df.iloc[te][features]); pred.iloc[te] = p; fold_id.iloc[te] = k
        f1s.append(f1_score(df.iloc[te].incident_label, p, average="macro", zero_division=0))
        accs.append(accuracy_score(df.iloc[te].incident_label, p))
    return pred, fold_id, f1s, accs

# 1) Repeated group partitions (10 seeds) for all 4 configurations
rows=[]
for sname, feats in sets.items():
    for mname, maker in makers.items():
        for seed in range(10):
            _,_,f1s,accs = oof(cos, feats, maker, seed)
            rows.append(dict(feature_set=sname, model=mname, seed=seed, macro_f1=np.mean(f1s), macro_f1_sd=np.std(f1s,ddof=1), accuracy=np.mean(accs)))
rep = pd.DataFrame(rows); rep.to_csv(OUT/"repeated_partitions_per_seed.csv", index=False)
summ = rep.groupby(["feature_set","model"]).agg(mean_macro_f1=("macro_f1","mean"), sd_across_seeds=("macro_f1","std"), min_macro_f1=("macro_f1","min"), max_macro_f1=("macro_f1","max"), mean_accuracy=("accuracy","mean")).reset_index()
summ.to_csv(OUT/"repeated_partitions.csv", index=False); print(summ.round(3))

# 2-5) Seed-42 out-of-fold predictions for all-feature HGB and RF
for mname in ["HGB","RF"]:
    pred, fold_id, f1s, accs = oof(cos, all_features, makers[mname], 42)
    d = cos.assign(pred=pred.values, fold=fold_id.values)
    # per-fold class support and runs
    pf = d.groupby("fold").agg(runs=("mission_id","nunique"), rows=("incident_label","size"),
            normal=("incident_label", lambda s:(s=="normal").sum()), suspicious=("incident_label", lambda s:(s=="suspicious").sum()),
            malicious=("incident_label", lambda s:(s=="malicious").sum()))
    pf["macro_f1"]=f1s; pf["accuracy"]=accs
    pf["run_ids"] = d.groupby("fold").mission_id.unique().apply(lambda a: "; ".join(sorted(a)))
    pf.to_csv(OUT/f"fold_composition_{mname}_seed42.csv"); print(mname); print(pf.drop(columns="run_ids").round(3))
    # confusion matrix
    cm = confusion_matrix(d.incident_label, d.pred, labels=classes)
    pd.DataFrame(cm, index=[f"true_{c}" for c in classes], columns=[f"pred_{c}" for c in classes]).to_csv(OUT/f"confusion_{mname}_seed42.csv"); print(cm)
    # per attack family: recall as malicious, and as non-normal, within rows labelled malicious
    mal = d[d.incident_label=="malicious"]
    fam = mal.groupby("attack_type").agg(rows=("pred","size"), recall_malicious=("pred", lambda s:(s=="malicious").mean()),
            recall_non_normal=("pred", lambda s:(s!="normal").mean()), to_suspicious=("pred", lambda s:(s=="suspicious").mean())).reset_index()
    fam.to_csv(OUT/f"per_family_{mname}_seed42.csv", index=False); print(fam.round(3))
    # per malicious run (intensity)
    mr = mal.groupby("mission_id").agg(rows=("pred","size"), recall_malicious=("pred", lambda s:(s=="malicious").mean()), recall_non_normal=("pred", lambda s:(s!="normal").mean())).reset_index()
    mr.to_csv(OUT/f"per_malicious_run_{mname}.csv", index=False)
    # per benign run false-positive rate: normal rows predicted non-normal
    ben = d[d.mission_id.str.startswith("B_") & (d.incident_label=="normal")]
    fpr = ben.groupby("mission_id").agg(normal_rows=("pred","size"), fp_suspicious=("pred", lambda s:(s=="suspicious").sum()), fp_malicious=("pred", lambda s:(s=="malicious").sum()))
    fpr["fpr_any"] = (fpr.fp_suspicious+fpr.fp_malicious)/fpr.normal_rows; fpr["fpr_malicious"] = fpr.fp_malicious/fpr.normal_rows
    fpr.to_csv(OUT/f"benign_run_fpr_{mname}_seed42.csv"); print(fpr.round(3))
    # overall normal-row FPR in all runs
    nrm = d[d.incident_label=="normal"]; print(mname, "overall normal FPR any:", round((nrm.pred!="normal").mean(),4), "malicious:", round((nrm.pred=="malicious").mean(),4))
    # suspicious recall per suspicious scenario run and per recovery (M_ runs)
    sus = d[d.incident_label=="suspicious"]
    sr = sus.assign(kind=np.where(sus.mission_id.str.startswith("S"), "suspicious_scenario", "post_attack_recovery")).groupby(["kind"]).agg(rows=("pred","size"), recall_suspicious=("pred", lambda s:(s=="suspicious").mean()), to_normal=("pred", lambda s:(s=="normal").mean()), to_malicious=("pred", lambda s:(s=="malicious").mean())).reset_index()
    sr.to_csv(OUT/f"suspicious_breakdown_{mname}.csv", index=False); print(sr.round(3))
    srun = sus.groupby("mission_id").agg(rows=("pred","size"), recall_suspicious=("pred", lambda s:(s=="suspicious").mean())).reset_index()
    srun.to_csv(OUT/f"per_suspicious_run_{mname}.csv", index=False); print(srun.round(3))
print("done")
