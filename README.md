# AI-Assisted Security Monitoring in 5G-Enabled UAS Wireless Networks

Reproducibility repository supporting the manuscript **“AI-Assisted Security Monitoring in 5G-Enabled UAS Wireless Networks: Run-Wise Validation and Cross-Domain Transfer”**, prepared for Springer *Wireless Networks* and the collection **AI-powered Secure and Smart Wireless Networks**.

**Authors:** Olga Torstensson; Basudeo Shrestha; Dmytro Prokopovych-Tkachenko; Oleksandr Galushchenko; Raul Ceretta Nunes; Edison Pignaton de Freitas.

## Evidence and headline results

The manuscript evaluates the same ordered 44-column 5G/UAS security-telemetry schema across two evidence levels: a 10,000-row synthetic reference and a 17,779-row co-simulation dataset from 43 independent Gazebo/PX4/ROS 2 + OMNeT++/INET/Simu5G runs.

Publication-facing result anchors in this repository are:

- `results/fair_groupwise_comparison.csv`: matched five-fold mission/run-group validation. All-feature HGB macro-F1 is **0.998 ± 0.001** on the synthetic reference and **0.598 ± 0.057** on co-simulation; the historical artifact label `traffic+5g` reaches **0.597 ± 0.061** on co-simulation (values corrected in 2.2.0; see `docs/REPRODUCIBILITY.md`).
- `results/cross_domain_transfer_results.csv`: complete RF/HGB zero-shot transfer. Synthetic→co-simulation RF reaches **0.413** macro-F1 with all features and **0.308** with `traffic+5g`; the latter predicts all target rows as normal.
- `results/distribution_shift_results.csv`: all-row and normal-only KS diagnostics. Normal packet-count KS D is **0.993** and normal API-request-count D rounds to **1.000**.
- `results/window_level_model_metrics.csv`: secondary 70/30 window-level comparison. HGB reaches **0.824** macro-F1 with the full co-simulation feature set and **0.820** with `traffic+5g`.

**Feature-label note.** The archived result tables and scripts retain `traffic+5g` for backward compatibility. It is a **17-feature combined context bundle**, not a pure 5G-only ablation: 9 traffic/QoS fields; `source_port`, `destination_port`, and `protocol`; plus `network_slice_id`, `cell_id`, `signal_quality_dbm`, `handover_event`, and `handover_count`. Results for this bundle therefore should not be interpreted as establishing an isolated causal benefit of 5G-specific features.

Companion Zenodo **v2.2.0** (revision R1; [archive DOI](https://doi.org/10.5281/zenodo.25400944)). Previous published version v2.1.0: **10.5281/zenodo.22722487**.

Public record: https://zenodo.org/records/25400944

Previous published companion version: **v2.0.0**, DOI **10.5281/zenodo.22709680**.

The precursor synthetic dataset remains public at DOI **10.5281/zenodo.20825334**.

## Repository structure

```text
analysis/       reproducible analysis and repository-validation scripts
docs/           dataset, reproducibility, and manuscript-artifact alignment notes
results/        publication-facing validation, transfer, shift, and window-level tables
schema/         44-column telemetry schema reference
.github/        GitHub Actions validation workflow
```

Large research data, 43 per-run CSVs, 43 YAML manifests, exact manuscript figures, source co-simulation code, and representative provenance are included in the companion **Zenodo v2.2.0** artifact at https://doi.org/10.5281/zenodo.25400944 rather than duplicated in this lightweight GitHub repository.

## Quick repository validation

```bash
python -m pip install -r requirements.txt
python analysis/validate_repository.py
```

## Reproduce manuscript analyses

Download the companion [Zenodo v2.2.0 artifact](https://doi.org/10.5281/zenodo.25400944) and place its aggregate datasets at:

```text
data/synthetic_reference/drone_network_telemetry_dataset.csv
data/cosimulation/drone_network_telemetry_cosim.csv
```

Then run:

```bash
python analysis/reproduce_manuscript_analysis.py
```

The script regenerates matched group-wise validation, RF/HGB zero-shot transfer, and KS distribution-shift tables under `analysis_outputs/`.

## Revision R1 diagnostics

`results/revision_R1/` holds the partition-stability, fold-composition, confusion-matrix, per-family, benign false-positive-rate, feature-ablation and compute-cost tables added in the first revision (Tables 5–7 and Section 5.3), produced by `analysis/reproduce_revision_diagnostics.py` and `analysis/reproduce_revision_ablation.py`. See `docs/REPRODUCIBILITY.md` for the correction to the group-validation results now reported in Table 4.

### Online Resource 7 (Tables S15–S16)

The [analysis script](analysis/reproduce_seed_variability_and_bootstrap.py) compares simulator-seed variability with condition effects and computes paired 95% percentile intervals from 2,000 complete-run bootstrap samples (seed 20261220). It regenerates five-fold HGB predictions once per feature set, then holds them fixed during resampling. The GitHub copy adapts the helper-loading step to this repository's primary analysis script.

From [Zenodo v2.2.0](https://doi.org/10.5281/zenodo.25400944), place the following inputs at their original relative paths:

- `data/cosimulation/drone_network_telemetry_cosim.csv`
- `results/revision_R1/oof_predictions_all_HGB_seed42.csv`

Run from the repository root in the study environment:

```bash
python analysis/reproduce_seed_variability_and_bootstrap.py
```

Check that the printed comparison with archived all-feature predictions is True. The script writes five CSVs under `results/revision_R1/`, including `run_bootstrap_ci.csv` and `seed_range_vs_effects.csv`. The [Zenodo v2.3.0 supplement](https://doi.org/10.5281/zenodo.25464914) contains the original script and reference outputs.

### Revised manuscript figures

- [Figure 2 — Feature provenance and the 44-column schema](figures/Fig02.webp)
- [Figure 3 — Run-group validation, zero-shot transfer and marginal shift](figures/Fig03.webp)

## Reproducibility boundary

The original co-simulation environment used Ubuntu 24.04, ROS 2 Jazzy, Gazebo Sim 8.11.0, PX4 SITL/x500, OMNeT++ 6.0.1, INET 4.5, and Simu5G 1.2.2. Third-party simulator installations and several gigabytes of regenerable `.vec` and `.mcap` intermediates are not redistributed. The study therefore supports simulation/co-simulation claims, not field- or testbed-validation claims.

## Licensing

Datasets, documentation, metadata, reports, and figures are licensed under **CC BY 4.0**. Original research code is additionally licensed under the **MIT License**. See `LICENSE` and `LICENSE_CODE_MIT`.

## Citation and archival record

Use `CITATION.cff`. The companion archival DOI for version 2.2.0 is **https://doi.org/10.5281/zenodo.25400944**. Version 2.1.0 remains available at **https://doi.org/10.5281/zenodo.22722487**. The previous published version 2.0.0 remains at **https://doi.org/10.5281/zenodo.22709680**.

Repository: https://github.com/oltoHalmstad/ai-security-monitoring-5g-uas
