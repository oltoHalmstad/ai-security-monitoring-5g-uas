"""Feature-set ablation under the same StratifiedGroupKFold protocol (authors' pipeline), 10 partitions,
plus training/inference cost measurement."""
from pathlib import Path
import time, pickle, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
exec(open(ROOT / "analysis/reproduce_manuscript_analysis.py").read().split("if not SYN.exists()")[0])
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "revision_R1"; OUT.mkdir(parents=True, exist_ok=True)
cos = pd.read_csv(ROOT / "data/cosimulation/drone_network_telemetry_cosim.csv")
all_features = [c for c in cos.columns if c not in exclude]
generic = ["source_port","destination_port","protocol"]
mobile = ["network_slice_id","cell_id","signal_quality_dbm","handover_event","handover_count"]
security = ["authentication_status","command_channel_activity","video_stream_activity","telemetry_stream_activity","api_request_count","failed_connection_attempts","unusual_destination_flag","session_reuse_flag","traffic_burst_flag"]
sets = {"traffic": traffic, "traffic+generic": traffic+generic, "traffic+mobile": traffic+mobile,
        "traffic+5g (combined)": traffic+ctx, "traffic+security": traffic+security, "all": all_features}
rows=[]
for sname, feats in sets.items():
    for mname, maker in [("RF", rf_pipe), ("HGB", hgb_pipe)]:
        for seed in range(10):
            cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed); f=[]; yt=[]; yp=[]
            for tr,te in cv.split(cos[feats], cos.incident_label, cos.mission_id):
                m=maker(cos.iloc[tr],feats); m.fit(cos.iloc[tr][feats], cos.iloc[tr].incident_label); p=m.predict(cos.iloc[te][feats])
                f.append(f1_score(cos.iloc[te].incident_label,p,average="macro",zero_division=0)); yt.extend(cos.iloc[te].incident_label); yp.extend(p)
            pr,rc,fc,_=precision_recall_fscore_support(yt,yp,labels=classes,zero_division=0)
            rows.append(dict(feature_set=sname,n_features=len(feats),model=mname,seed=seed,macro_f1=np.mean(f),sus_f1=fc[1],mal_f1=fc[2]))
        print(sname, mname, "done", flush=True)
df=pd.DataFrame(rows); df.to_csv(OUT/"feature_ablation_per_seed.csv",index=False)
s=df.groupby(["feature_set","n_features","model"]).agg(macro_f1_mean=("macro_f1","mean"),macro_f1_sd=("macro_f1","std"),macro_f1_min=("macro_f1","min"),macro_f1_max=("macro_f1","max"),sus_f1=("sus_f1","mean"),mal_f1=("mal_f1","mean")).reset_index()
s.to_csv(OUT/"feature_ablation.csv",index=False); print(s.round(3).to_string())

# cost measurement: fit on 4/5 of runs, predict on the rest, time per row, model size
import os, platform
cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42); tr,te = next(cv.split(cos[all_features], cos.incident_label, cos.mission_id))
crow=[]
for sname in ["traffic+5g (combined)","all"]:
    feats=sets[sname]
    for mname, maker in [("RF", rf_pipe), ("HGB", hgb_pipe)]:
        m=maker(cos.iloc[tr],feats); t0=time.perf_counter(); m.fit(cos.iloc[tr][feats], cos.iloc[tr].incident_label); tfit=time.perf_counter()-t0
        X=cos.iloc[te][feats]; m.predict(X.head(100))
        t0=time.perf_counter();
        for _ in range(3): m.predict(X)
        tpred=(time.perf_counter()-t0)/3
        # single-row latency
        one=X.head(1); t0=time.perf_counter()
        for _ in range(200): m.predict(one)
        tone=(time.perf_counter()-t0)/200
        size=len(pickle.dumps(m))
        est=m.named_steps["model"]; extra = {"n_trees": getattr(est,"n_estimators",None), "n_iter": getattr(est,"n_iter_",None)}
        crow.append(dict(feature_set=sname,model=mname,train_rows=len(tr),fit_s=tfit,batch_rows=len(te),batch_pred_s=tpred,us_per_row=tpred/len(te)*1e6,single_row_ms=tone*1e3,model_MB=size/1e6,**extra))
c=pd.DataFrame(crow); c["cpu"]=platform.processor() or os.uname().machine; c["n_cpu"]=os.cpu_count(); c.to_csv(OUT/"section53_compute_cost.csv",index=False); print(c.round(3).to_string())
