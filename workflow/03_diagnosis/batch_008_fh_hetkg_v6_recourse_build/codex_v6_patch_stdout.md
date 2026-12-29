Both surrogate fixes applied and verified.

- **Pytest:** 43 passed in 21.68 s, zero warnings.
- **Build:** 705 distinct runs, 45 disjoint shards, 56/56 frozen hashes matched.
- **Single-threaded B=800, seed 100:** ED-Staff 46.42 s, Microgrid 49.50 s, Het-RZDT2 35.83 s. **Pooled mean 43.92 s < 100 s.**

### Microgrid starvation check — B=800

| Seed | First eligible step | Eligible | Admitted | Inference exceptions |
|---|---:|---:|---:|---:|
| 101 | 460 | 14 | 1 | 0 |
| 103 | 36 | 137 | 2 | 0 |

Both seeds recovered from starvation. All five runs completed with zero inference exceptions and 11 nonconverged fit phases in total.

**`V6_SOURCE_SHA256`**
```text
16fbeed6b2c01ed80e82702a71e2a435f524eb22f22ccd27f76778afa0eafa91
```

[Build report updated](workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md). Zero protected-directory modifications. Three pre-existing untracked archives remain unchanged. No commit, push, or cluster submission.