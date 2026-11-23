# One-Click Replication Package for `S-HetMOO`

This directory (`s_hetmoo_2026/`) is a self-contained, fully reproducible replication package for the manuscript *"Structured Heteroscedastic Multi-Objective Simulation Optimization with Chance Constraints over Massive Discrete Spaces"*.

## 1. Environment Requirements

Verified on both Windows (Python 3.13) and homogeneous Linux HPC compute nodes (Python 3.11.15: `numpy 2.0.2`, `scipy 1.14.1`, `pandas 2.2.3`, `torch 2.4.1+cpu`, `botorch 0.17.2`, `gpytorch 1.15.2`, `pyro-ppl 1.9.2`, `pymoo 0.6.1`, `matplotlib`, `pytest`, `pdflatex`). Note: pin `botorch==0.17.2` for native Pyro NUTS support in `SAASBO-cMOO`.

```bash
pip install -r cluster/requirements_cluster.txt
```

## 2. Fast Verification (< 90 Seconds): 15 Unit Tests + Figure & PDF Regeneration

Run all 15 mathematical identity, Phase 0 errata, `S-HetMOO v2.3`, real CAISO 2024 CSV, `SAASBO-cMOO` NUTS, and engineering simulator unit tests, regenerate all 4 publication-grade vector figures directly from the SHA-256-verified 20-seed JSONL/CSV archives, and compile both PDFs:

```bash
python run_replication.py --fast
```

## 3. Full From-Scratch Experimental Reproduction (6,320 Paired 20-Seed Runs + 80 Phase 0 Runs)

```bash
# (0) Real Full-Year 2024 CAISO Hourly Dataset (366 days = 8,784 hours; already archived & SHA-256 verified)
python -m data.download_caiso_2024

# (1) Phase 0: Errata-Fixed Tan GPR-KG + VEPM (10 seeds, 111 evals, 80 runs)
python -m phase0_tan_errata.run_phase0_repro

# (2) Ultra-High-Parallel 20-Seed Cluster Manifest Generation (192 shards = 6,320 runs across 3 waves):
#     - Wave 1: ED-Staff-24 (480 + 80 gamma) + Microgrid-BESS-24 CAISO 2024 (480) + Ablations/Sens (480) = 1,520 runs
#     - Wave 2: All 10 Synthetic Benchmarks x 8 Methods x 20 Seeds at N in {300, 500} = 3,200 runs
#     - Wave 3: All 10 Synthetic Benchmarks x 8 Methods x 20 Seeds at N = 800 = 1,600 runs
python -m cluster.build_p1_manifests --out-dir cluster/manifests_p1_20seeds

# Execute any shard independently with isolated outputs:
python -m cluster.shard_worker --manifest cluster/manifests_p1_20seeds/wave1_eng_and_abl.json --shard-id 0 --out-dir results_shards

# Verify zero missing/duplicate/orphan/corrupt records, 160/160 cross-table identity, and emit SHA-256 certificate:
python -m cluster.verify_and_merge_shards --manifest-dir cluster/manifests_p1_20seeds --shards-dir results_shards --out-dir merged_verified

# (3) Regenerate Figures 1-4 & Compile Manuscript (27 pp.) + Electronic Companion (13 pp.) PDFs
python -m paper.generate_figures
cd paper && pdflatex S_HetMOO_Operations_Research_Manuscript.tex && pdflatex S_HetMOO_Operations_Research_Manuscript.tex
cd paper && pdflatex S_HetMOO_Electronic_Companion.tex && pdflatex S_HetMOO_Electronic_Companion.tex
```

## 4. SHA-256 Verified 20-Seed Archives & Cluster Bundle

- Audited merge certificate: `cluster/MERGE_AUDIT_CERTIFICATE_20SEEDS.json` (`6,320/6,320` verified, `160/160` exact cross-table identity).
- Archived 2024 CAISO CSV & provenance: `data/caiso_2024/caiso_2024_hourly_sp15.csv` & `PROVENANCE_AND_CHECKSUMS.json`.
- Self-contained Linux cluster bundle: `cluster/s_hetmoo_2026_cluster_bundle.tar.gz` (see `cluster/README_CLUSTER.md`).
