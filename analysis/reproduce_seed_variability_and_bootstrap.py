"""Online Resource 7 (revision R1, Reviewer #1 Comment #3): seed-to-seed variability of median
per-window latency/jitter versus condition effects, and run-level bootstrap 95% CIs of the
random_state 42 out-of-fold predictions (HGB, all features and combined bundle).
Run from the package root: python analysis/reproduce_seed_variability_and_bootstrap.py
"""
import sys,numpy as np,pandas as pd,warnings
warnings.filterwarnings('ignore')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=open(ROOT/'analysis/reproduce_manuscript_analysis.py').read().split("if not SYN.exists() or not COS.exists():")[0]
if "def hgb_pipe(" not in src or "pd.read_csv(" in src:
    raise RuntimeError("Unexpected primary analysis layout. Use the matching GitHub revision.")
src=src.replace("OUT.mkdir(exist_ok=True)","")
exec(src)
OUT=ROOT/'results'/'revision_R1'; OUT.mkdir(exist_ok=True,parents=True)
ROOT=Path(__file__).resolve().parents[1]
cos=pd.read_csv(COS)
allf=[c for c in cos.columns if c not in exclude]
# ---- A: OOF predictions seed 42 for HGB all & combined
cv=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=42)
preds={}
for name,feats in [('all',allf),('combined',traffic+ctx)]:
    p=pd.Series(index=cos.index,dtype=object); fm=[]
    for tr,te in cv.split(cos[feats],cos.incident_label,cos.mission_id):
        m=hgb_pipe(cos.iloc[tr],feats); m.fit(cos.iloc[tr][feats],cos.iloc[tr].incident_label)
        pp=m.predict(cos.iloc[te][feats]); p.iloc[te]=pp
        fm.append(f1_score(cos.iloc[te].incident_label,pp,average='macro',zero_division=0))
    preds[name]=p.values
    print(name,'fold-mean macroF1 %.4f ± %.4f'%(np.mean(fm),np.std(fm,ddof=1)),
          'pooled macro %.4f'%f1_score(cos.incident_label,p,labels=classes,average='macro'),
          'susp F1 %.4f'%f1_score(cos.incident_label,p,labels=['suspicious'],average='macro'))
old=pd.read_csv(ROOT/'results/revision_R1/oof_predictions_all_HGB_seed42.csv')
print('all-HGB OOF identical to archived:',(old.predicted_label.values==preds['all']).all())
y=cos.incident_label.values; runs=cos.mission_id.values; ur=np.unique(runs)
idx={r:np.where(runs==r)[0] for r in ur}
rng=np.random.default_rng(20261220); B=2000; res=[]
def met(ii,p):
    return f1_score(y[ii],p[ii],labels=classes,average='macro'), f1_score(y[ii],p[ii],labels=['suspicious'],average='macro')
for b in range(B):
    s=rng.choice(ur,len(ur),replace=True); ii=np.concatenate([idx[r] for r in s])
    a=met(ii,preds['all']); c=met(ii,preds['combined'])
    res.append(dict(all_macro=a[0],all_susp=a[1],comb_macro=c[0],comb_susp=c[1],diff_macro=a[0]-c[0]))
R=pd.DataFrame(res); R.to_csv(OUT/'run_bootstrap_replicates.csv',index=False)
full=np.arange(len(y))
pt={'all_macro':met(full,preds['all'])[0],'all_susp':met(full,preds['all'])[1],'comb_macro':met(full,preds['combined'])[0],'comb_susp':met(full,preds['combined'])[1]}
pt['diff_macro']=pt['all_macro']-pt['comb_macro']
ci=pd.DataFrame([dict(metric=k,point=pt[k],ci_low=R[k].quantile(.025),ci_high=R[k].quantile(.975)) for k in R.columns])
ci.to_csv(OUT/'run_bootstrap_ci.csv',index=False); print(ci.round(3))
# ---- B: seed variation vs effects
mets=['latency_ms','jitter_ms','packet_loss_rate','throughput_kbps']
nrm=cos[cos.incident_label=='normal']
base=nrm[nrm.mission_id.str.startswith('B_BASE')].groupby('mission_id')[mets].median()
print(base.round(4))
bmean=base.mean(); brange=base.max()-base.min()
rows=[]
for r in sorted(cos.mission_id.unique()):
    d=cos[cos.mission_id==r]
    if r.startswith('M_'): sub=d[d.incident_label=='malicious']; kind='attack window'
    elif r.startswith('B_') and not r.startswith('B_BASE'): sub=d[d.incident_label=='normal']; kind='benign stressor'
    elif r.startswith('S'): sub=d[d.incident_label=='suspicious']; kind='suspicious window'
    else: continue
    med=sub[mets].median()
    row=dict(run=r,kind=kind)
    for m in mets: row[m+'_shift']=med[m]-bmean[m]; row[m+'_ratio_to_seed_range']=abs(med[m]-bmean[m])/brange[m] if brange[m]>0 else np.nan
    rows.append(row)
E=pd.DataFrame(rows); E.to_csv(OUT/'seed_range_vs_effects.csv',index=False)
pd.DataFrame({'baseline_mean':bmean,'seed_range':brange}).to_csv(OUT/'baseline_seed_range.csv')
print('seed range',brange.round(4).to_dict())
pd.set_option('display.width',250)
print(E[['run','kind','latency_ms_shift','latency_ms_ratio_to_seed_range','jitter_ms_shift','jitter_ms_ratio_to_seed_range','packet_loss_rate_shift']].round(3).to_string())
# paired suspicious seeds: window medians
S=cos[cos.mission_id.str.startswith('S')&(cos.incident_label=='suspicious')].groupby('mission_id')[mets+['failed_connection_attempts','api_request_count']].median()
print(S.round(3)); S.to_csv(OUT/'suspicious_pair_window_medians.csv')
