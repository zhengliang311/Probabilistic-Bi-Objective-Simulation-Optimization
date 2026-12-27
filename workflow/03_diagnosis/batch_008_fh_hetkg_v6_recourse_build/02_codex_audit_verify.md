**Verdict: FAIL**  
**P0 Count: 1**  
**P1 Count: 0**  
**P2 Count: 0**

Counts cover the requested confirmation scope. One decision-changing conditional underflow remains despite all 50 tests passing.

## 1. Verification table

| Check | Result | Independent evidence |
|---|---|---|
| P0-A — Original rare-event witness | PASS | All three probes committed eight draws and released zero. Neutral log value and LP upper bound both equal −18520.823240. `allocation_v6.py:491–498,549–570` |
| P0-A — Rival preservation | PASS | The previously erased rival survived, with log value −18377.450738. Correctly released seven draws. `allocation_v6.py:603–614` |
| P0-A — General conditional scale preservation | **FAIL** | An unshifted static portfolio still loses every positive conditional gain and selects the wrong duration. `allocation_v6.py:549–570,658–663` |
| P0-B — Extreme admission probabilities | PASS | Recovered margins −10.986694 and −9.119498, log gains −287.517693 and −210.853114, and correctly selected site 4. Both admission tails and deterministic endpoints passed. `surrogate_v6.py:880–900,1222–1230` |
| P0-C — Seed isolation | PASS | Independently rejected 30 invalid inputs, including every seed 300–319, before RNG construction. All five development seeds reached the RNG sentinel. `optimizer_v6.py:24,324–332`; `runner_v6.py:31,147–152` |
| P1-B — Tail continuity | PASS | Relative increase across the −25 join was \(2.16\times10^{-12}\). Strict monotonicity verified. Correctly preferred 1.2999999. `allocation_v6.py:137–157` |
| P1-C — Eligibility censoring | PASS | Recovered 240.4 censored and 200.0 uncensored. All-never-eligible and absent-field cases passed. `analyze_v6_dev_on_hpc.py:192–197` |
| Protected directories | PASS | All 12 directories and 89 tracked files unchanged against `2ff08e5`. Git diff exited 0. Only the three previously documented untracked archives appeared. `codex_v6_build_report.md:51–59,237` |
| Source integrity | PASS | Independently recomputed 6/6 module hashes, 65/65 manifest hashes and 56/56 frozen dependency hashes. `runner_v6.py:55–64`; `SOURCE_MANIFEST_SHA256.json:2–67` |
| Panel and Slurm shards | PASS | 705 distinct identities, 17 cells, 141 items per seed, 45 disjoint exhaustive shards, 30×16 and 15×15 runs. Every shard allows exactly `slurm_node001` through `slurm_node006`. Separate canary `[241,242)` verified. `dev_panel_705.json:3–7768`; `dev_panel_45_tasks.jsonl:1–45` |

## 2. Remaining P0-A — Conditional underflow on an unshifted portfolio

The implementation activates log-domain continuation only when `plan.log_shift` is nonzero. A representable static gain can nevertheless become extremely small after observing the probe.

I reproduced this using the fitted Gaussian constraint fixture from `test_fh_hetkg_v6.py:263–269`, an opening with physical objectives \((0.2,0.2)\), and the original rare incumbent from lines 497–498.

For \(Z=(0,0,-2.5)\), independent high-precision positive integration produced the following results.

| Quantity | Result |
|---|---:|
| Static portfolio value | 0.2532811005 |
| Static log shift | 0 |
| Conditional log gain, \(b=7\) | −829.392347 |
| Conditional log gain, \(b=8\) | −811.787867 |
| Best remaining rival log gain | −18375.614878 |
| Correct commitment | **8** |
| Implemented commitment | **1** |
| Incorrectly released capacity | **7** |
| Returned log value | −690.775528 |

The internal `_conditional_log()` agrees with independent integration within \(6.25\times10^{-11}\). However, the execution path bypasses it, converts every gain to zero, and selects the shortest duration. The returned logarithm comes from the `1e-300` floor.

**Required correction:** Apply conditional log-domain comparison to every empty-front, zero-baseline continuation, independently of the static shift. Preserve residual rival logs and emit the corresponding branch diagnostics.

**Evidence:** `allocation_v6.py:501–509,543–570,603–614,658–663`; `optimizer_v6.py:517–529`.

## 3. Exact pytest output

Executed with bytecode writing, pytest caching and external plugin autoload disabled.

```text
pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q

..................................................                       [100%]
50 passed in 23.94s
```

**Exit code 0 · 50/50 passed · 0 warnings**

## 4. Confirmed source identity

```text
V6_SOURCE_SHA256 = 6c15ec09fcb9fc143916a977fc2c76e2bdc082174c2cc824f98753a5f79216c1
```

The independently computed digest matches both the source manifest and development panel.

## 5. Scope and release decision

The previous audit’s P1-A diagnostic Cut inconsistency, P2-A geometry fallback reporting and P2-B G1 classification remain outside the five requested corrections. Including those carryovers, the outstanding totals are **1 P0, 1 P1 and 2 P2**.

**Release decision — HOLD.** Resolve the remaining P0-A counterexample before development-pilot dispatch.

No repository files were modified. No remote tasks were submitted, and no blind-seed simulations were performed.

