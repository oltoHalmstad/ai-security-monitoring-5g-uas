"""CI validation for the publication-facing 5G/UAS reproducibility repository."""
from pathlib import Path
import csv
import json
import math
import re
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
CURRENT_VERSION = "2.2.0"
CURRENT_DOI = "10.5281/zenodo.25400944"
PRECURSOR_DOI = "10.5281/zenodo.20825334"
REQUIRED_FILES = [
    "README.md", "CITATION.cff", ".zenodo.json", "LICENSE", "LICENSE_CODE_MIT", "requirements.txt", "CHANGELOG.md",
    "analysis/validate_repository.py", "analysis/reproduce_manuscript_analysis.py",
    "analysis/reproduce_revision_diagnostics.py", "analysis/reproduce_revision_ablation.py", "analysis/smoke_test_pipeline.py",
    "results/expected_anchors.json",
    "results/revision_R1/repeated_partitions.csv", "results/revision_R1/per_family_HGB_seed42.csv",
    "results/revision_R1/benign_run_fpr_HGB_seed42.csv", "results/revision_R1/feature_ablation.csv",
    "results/superseded/fair_groupwise_comparison_v2.1.0_archived.csv", "analysis/make_fig06.py",
    "docs/REPRODUCIBILITY.md", "docs/DATASET_CARD.md", "docs/MANUSCRIPT_ARTIFACT_ALIGNMENT.md",
    "results/fair_groupwise_comparison.csv", "results/cross_domain_transfer_results.csv",
    "results/distribution_shift_results.csv", "results/window_level_model_metrics.csv", "schema/schema_reference.json",
]
RESULT_TABLES = [
    "results/fair_groupwise_comparison.csv", "results/cross_domain_transfer_results.csv",
    "results/distribution_shift_results.csv", "results/window_level_model_metrics.csv",
]
EXPECTED_AUTHORS = [
    "Torstensson, Olga", "Shrestha, Basudeo", "Prokopovych-Tkachenko, Dmytro",
    "Galushchenko, Oleksandr", "Nunes, Raul Ceretta", "de Freitas, Edison Pignaton",
]
errors = []

def fail(message): errors.append(message)
def approx(value, expected, tol=5e-4):
    try: return math.isclose(float(value), expected, abs_tol=tol)
    except (TypeError, ValueError): return False

def dict_rows(rel):
    path = ROOT / rel
    if not path.is_file(): return []
    with path.open(newline="", encoding="utf-8") as h: return list(csv.DictReader(h))

for rel in REQUIRED_FILES:
    if not (ROOT / rel).is_file(): fail(f"missing required file: {rel}")

for rel in RESULT_TABLES:
    path = ROOT / rel
    if not path.is_file(): continue
    with path.open(newline="", encoding="utf-8") as h: rows = list(csv.reader(h))
    if len(rows) < 2: fail(f"result table has no data rows: {rel}")
    elif len(rows[0]) != len(set(rows[0])): fail(f"result table has duplicate header fields: {rel}")

schema_path = ROOT / "schema/schema_reference.json"
if schema_path.is_file():
    try: schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except Exception as exc: fail(f"invalid schema JSON: {exc}")
    else:
        columns = schema.get("columns")
        if not isinstance(columns, list) or len(columns) != 44: fail("schema must contain 44 ordered columns")
        elif len(columns) != len(set(columns)): fail("schema contains duplicate column names")
        elif columns[-1] != "incident_label": fail("schema final column must be incident_label")
        if schema.get("categorical_values", {}).get("incident_label") != ["normal", "suspicious", "malicious"]:
            fail("schema incident_label values are incorrect")
        provenance = schema.get("provenance", {})
        if provenance.get("reference_doi") != PRECURSOR_DOI:
            fail("schema precursor DOI mismatch")
        if provenance.get("companion_archive_doi") != CURRENT_DOI:
            fail("schema companion archive DOI mismatch")
        for source in provenance.get("sources", []):
            if "Seput" in source or source.startswith("data_ref/") or source.startswith("source_documents/"):
                fail(f"schema contains stale provenance path: {source}")

zenodo = None
if (ROOT / ".zenodo.json").is_file():
    try: zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    except Exception as exc: fail(f"invalid .zenodo.json: {exc}")
    else:
        if zenodo.get("license") != "CC-BY-4.0": fail("Zenodo primary license must be CC-BY-4.0")
        if str(zenodo.get("version")) != CURRENT_VERSION: fail(f"Zenodo version must be {CURRENT_VERSION}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(zenodo.get("publication_date", ""))): fail("Zenodo publication_date must be YYYY-MM-DD")
        if zenodo.get("doi") != CURRENT_DOI: fail("Zenodo metadata DOI mismatch")
        if CURRENT_DOI not in str(zenodo.get("description", "")): fail("Zenodo description does not contain current DOI")
        if [c.get("name") for c in zenodo.get("creators", [])] != EXPECTED_AUTHORS: fail("Zenodo creator order mismatch")

citation = None
if (ROOT / "CITATION.cff").is_file():
    try: citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    except Exception as exc: fail(f"invalid CITATION.cff: {exc}")
    else:
        cff_names = [f"{a.get('family-names')}, {a.get('given-names')}" for a in citation.get("authors", [])]
        if cff_names != EXPECTED_AUTHORS: fail("CITATION.cff author order mismatch")
        if str(citation.get("version")) != CURRENT_VERSION: fail(f"CITATION.cff version must be {CURRENT_VERSION}")
        if citation.get("doi") != CURRENT_DOI: fail("CITATION.cff DOI mismatch")

if isinstance(zenodo, dict) and isinstance(citation, dict):
    if zenodo.get("title") != citation.get("title"): fail("artifact title mismatch between .zenodo.json and CITATION.cff")
    if zenodo.get("license") != citation.get("license"): fail("license mismatch between .zenodo.json and CITATION.cff")
    if str(zenodo.get("version")) != str(citation.get("version")): fail("version mismatch between .zenodo.json and CITATION.cff")

license_text = (ROOT / "LICENSE").read_text(encoding="utf-8") if (ROOT / "LICENSE").is_file() else ""
mit_text = (ROOT / "LICENSE_CODE_MIT").read_text(encoding="utf-8") if (ROOT / "LICENSE_CODE_MIT").is_file() else ""
if "CC BY 4.0" not in license_text or "MIT" not in license_text: fail("dual-license notice incomplete")
if "MIT License" not in mit_text: fail("MIT code license missing")

for n, raw in enumerate((ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines(), 1) if (ROOT / "requirements.txt").is_file() else []:
    line = raw.strip()
    if line and not line.startswith("#") and "==" not in line: fail(f"requirements line {n} is not pinned: {line}")

ANCHORS = json.loads((ROOT / "results/expected_anchors.json").read_text(encoding="utf-8")) if (ROOT / "results/expected_anchors.json").is_file() else {}
for anchor in ANCHORS.get("anchors", []):
    rows = dict_rows(anchor["file"])
    r = next((x for x in rows if all(x.get(k) == str(val) for k, val in anchor["where"].items())), None)
    if not r or not approx(r.get(anchor["column"]), float(anchor["expected"]), anchor.get("tol", 5e-4)):
        fail(f"anchor mismatch: {anchor['label']} ({anchor['file']})")
transfer = dict_rows("results/cross_domain_transfer_results.csv")
if len(transfer) != 12 or {r.get("model") for r in transfer} != {"RF", "HGB"}: fail("transfer table must contain 12 RF/HGB rows")
window = dict_rows("results/window_level_model_metrics.csv")
if len(window) != 15: fail("window-level model table must contain 15 rows")
rep = dict_rows("results/revision_R1/repeated_partitions.csv")
if len(rep) != 4: fail("repeated-partition table must contain 4 configuration rows")
abl = dict_rows("results/revision_R1/feature_ablation.csv")
if len(abl) != 12: fail("feature-ablation table must contain 12 rows (6 feature sets x 2 models)")

for rel in ("README.md", "docs/REPRODUCIBILITY.md", "analysis/reproduce_manuscript_analysis.py"):
    path = ROOT / rel
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if CURRENT_DOI not in text: fail(f"{rel} does not contain current Zenodo DOI")
        if rel == "analysis/reproduce_manuscript_analysis.py" and "Zenodo v2.0.0 artifact" in text:
            fail("reproduction script contains stale Zenodo v2.0.0 guidance")
        for script in re.findall(r"\bpython(?:3)?\s+([A-Za-z0-9_./-]+\.py)\b", text):
            if not (ROOT / script).is_file(): fail(f"{rel} references missing script: {script}")

readme_text = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
if "not a pure 5G-only ablation" not in readme_text:
    fail("README must clarify that traffic+5g is a combined context bundle")

gitignore_text = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").is_file() else ""
if "data/" not in gitignore_text: fail(".gitignore must ignore downloaded data/")

if errors:
    print("REPOSITORY VALIDATION: FAILED")
    for error in errors: print("-", error)
    sys.exit(1)
print(f"REPOSITORY VALIDATION: PASSED ({len(REQUIRED_FILES)} required files checked; {len(ANCHORS.get('anchors', []))} result anchors checked; Zenodo {CURRENT_VERSION} metadata aligned)")
