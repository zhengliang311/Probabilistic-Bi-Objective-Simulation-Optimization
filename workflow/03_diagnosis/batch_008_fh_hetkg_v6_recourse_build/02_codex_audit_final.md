Verdict: FAIL  
P0 Count: 1  
P1 Count: 0  
P2 Count: 0

**The original §2 counterexample is fixed. However, P0-A remains open because a supported singleton-front continuation still loses a decision-changing rival.**

## Verification

| Check | Result | Independent evidence |
|---|---|---|
| Original §2 counterexample | PASS | Static value `0.2532811004697169`, shift `0`. Both logs equal `-811.7878670376494`. Commitment `8`, released `0`. Independent quadrature error below `1.5e-11`. `allocation_v6.py:543–570` |
| Every empty-front, zero-baseline continuation | **FAIL** | Singleton deletion leaves an empty continuation front with zero baseline, but rival logs were discarded earlier. `allocation_v6.py:319–325,549–559,663–669,685–696` |
| Static-scale rival preservation | PASS | Original rival `-18375.614877948374` retained. An additional underflowed rival at `-749.5408155167597` correctly wins, releasing seven draws. `allocation_v6.py:603–620` |
| All-zero continuation | PASS | Both logs equal `-inf`, with zero physical value and upper bound. `allocation_v6.py:517–523,566–570` |
| Shifted and ordinary nonempty-front regressions | PASS | All three original shifted probes and 168 ordinary nonempty-front probes passed. Maximum LP error `5.56e-17`. `test_fh_hetkg_v6.py:505–539,594–604` |
| Protected directories | PASS | Zero tracked changes across 12 directories and 89 files against `2ff08e5`. Git diff exited 0. `neon_astra_harness_prompt.md:17–29` |
| Source integrity | PASS | Independently recomputed 6/6 module hashes, 65/65 manifest hashes and 56/56 frozen dependencies. `runner_v6.py:55–64`, `SOURCE_MANIFEST_SHA256.json:2–67` |
| Development panel | PASS | 705 distinct items, 45 exhaustive disjoint shards, exactly `slurm_node001..006`. Separate canary `[241,242)` confirmed. `dev_panel_705.json:2663–2673,7765–7768`, `dev_panel_45_tasks.jsonl:1–45`, `dev_canary_1_task.jsonl:1` |

## Remaining P0-A

Using the existing `belief()` fixture from `test_fh_hetkg_v6.py:30–35`:

```python
old = belief([[.8, .8]], [.75], information=480.)
fresh = belief([[.2, .2]], [.6], information=1.62e-5)
```

The actual frontier selector admits site `0`. Removing that incumbent produces `front_minus_j=[]` and `L0=0`. At `Z=(0,0,-2.5)`, independent 48-digit positive integration across all eight durations gives:

| Quantity | Correct | Implemented |
|---|---:|---:|
| Log value | −795.0514355500923 | −935.0237357093453 |
| Commitment | **1** | 8 |
| Released capacity | **7** | 0 |

Both cached and uncached opening paths reproduce the failure. The rival disappears because static log-curve preservation depends on the original front being empty, while continuation selection depends on the front **after removing the incumbent**.

Additionally, unshifted branch logs remain absent from persisted decision diagnostics at `optimizer_v6.py:525–529`.

## Exact pytest output

```text
pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q
```

```text
.....................................................                    [100%]
53 passed in 23.70s
```

**Exit code 0 · 53/53 passed · 0 warnings**

## Confirmed source identity

```text
V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018
```

**Release decision — HOLD.** Preserve rival logs for the singleton-deletion case before closing P0-A.

No repository files were modified. No remote tasks were submitted.