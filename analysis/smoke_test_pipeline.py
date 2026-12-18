"""CI smoke test: build a small schema-conforming random dataset and run the group-wise pipeline end to end.
Verifies that the analysis code executes with the pinned environment without needing the archival CSVs."""
from pathlib import Path
import json, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / "analysis/reproduce_manuscript_analysis.py").read_text(encoding="utf-8").split("if not SYN.exists()")[0]
exec(src)
schema = json.loads((ROOT / "schema/schema_reference.json").read_text(encoding="utf-8"))
rng = np.random.default_rng(0); n = 600
df = pd.DataFrame({c: rng.random(n) for c in schema["columns"]})
for c, vals in schema.get("categorical_values", {}).items():
    df[c] = rng.choice(vals, n)
df["mission_id"] = rng.choice([f"RUN_{i:02d}" for i in range(12)], n)
df["incident_label"] = rng.choice(["normal", "suspicious", "malicious"], n, p=[0.8, 0.1, 0.1])
feats = [c for c in df.columns if c not in exclude]
cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=0)
for maker in (rf_pipe, hgb_pipe):
    for tr, te in cv.split(df[feats], df.incident_label, df.mission_id):
        m = maker(df.iloc[tr], feats); m.fit(df.iloc[tr][feats], df.iloc[tr].incident_label)
        assert len(m.predict(df.iloc[te][feats])) == len(te)
print("SMOKE TEST: PASSED (RF and HGB group-wise pipelines executed on a 600-row schema-conforming sample)")
