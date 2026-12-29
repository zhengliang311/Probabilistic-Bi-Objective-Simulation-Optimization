**All five audit findings fixed.** Pytest passed **50/50 tests with zero warnings** in 23.43 seconds.

- **P0-A** — All three probes correctly commit eight draws. Independent log-integral checks passed.
- **P0-B** — Extreme admission margins preserved. Site 4 correctly selected.
- **P0-C** — Prohibited seeds rejected before RNG construction.
- **P1-B** — Ranking and continuity checks passed using one additional asymptotic term.
- **P1-C** — Censored and uncensored means correctly return 240.4 and 200.0.

Manifests regenerated successfully. All 56 frozen dependencies matched, and all 12 protected directories have zero tracked diff.

**V6_SOURCE_SHA256**
```text
6c15ec09fcb9fc143916a977fc2c76e2bdc082174c2cc824f98753a5f79216c1
```

The [build report](workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md) was updated. `runner_v6.py` remained unchanged under the strict whitelist, with a regression enforcing agreement between both seed ranges.

No commit, push, or pilot dispatch occurred.

