# Round 26 independent audit

The main decision appears in SCAP_Round26_AE_Review.md. SCAP_R26_Diagnostics.png shows the principal results. R26_PathA.py builds an experimental controller in memory. The alternative has no scored trajectories, no claim to clear the screen, and no release authorization. The original controller was replayed directly on its Part 2 tasks. No executable in this bundle schedules Part 3.

## Provenance and inputs

Use a clean checkout of zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization at 51f29c17c7338f53e5195f217f884769c864f23b including workflow and the extracted Round 25 attachment. Set SCAP_ROOT to that checkout. Use CPython 3.12, NumPy 2.3.5, SciPy 1.17.0, threadpoolctl and the repository's simulation dependencies on Linux. Matplotlib is only needed for the figure. The exact environment and source manifests are in r26data/preflight.json and r26data/prototype.json. The archive is self-contained for reading outputs. Recomputation requires the pinned repository.

The history files use 1 for RZDT2 and 5 for ED. The final number is the development seed. Both problems have budget 300. Each .json.gz is a gzip-compressed JSON document.

- github.json lists the verified paths and Git blob IDs. r2_reference.json records the R2 comparator and frozen baselines in the relevant two development cells.
- shadow_* gives the Linux Part 1 replays with all fixed-plan prices. abandonment.json records additional same-site singleton and pair counts at the late origin nominees. The latter is a repeat of three existing histories, with no additional independent seeds.
- run_* gives the original Part 2 summary rows on Linux. trace_* contains pre-action states, priced menus, draws summarized by score statistics, actions, responses, and terminal fitted report inputs. The separate execution time is instrumented and should not be compared to solver benchmarks.
- audit.json contains both screen summaries, matched sensitivity, repeat accounting and feasible coverage decomposition. The underlying terminal outcomes are invariant to the post-run oracle diagnostics. The drift list uses exact float inequality on Part 2 fields. See synthesis.json for magnitudes.
- path_a_* contains hypothetical first choices on ContQ histories. R26_ShadowA.py reconsumes recorded responses, checks every original action, terminates the original optimization, and only then prices Path A. The extra actions are never executed. The full-endpoint fallback and the numerical integration convention are recorded in the review. Identical count vectors can have multiple first actions.
- synthesis.json summarizes these choices and terminal one-site score interventions. property_checks.json reports small synthetic checks. Neither the historical IDs in diagnostic code nor OOS truth enters the controller.
- SHA256SUMS covers the other files. No disjoint data beyond the development scope was used.

## Recheck outputs

From this extracted folder, use normal Python assertions. Run in a working copy if preserving unmodified receipts.

```bash
sha256sum -c SHA256SUMS
export SCAP_ROOT=/absolute/path/to/51f29c1
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B -W error R26_Forensics.py
python -B -W error R26_Synthesis.py
python -B -W error R26_Checks.py
python -B -W error R26_Figure.py
```

## Regenerate local development evidence

Start from another extracted copy. The scripts overwrite their own diagnostic outputs. Use a separate directory for a different platform. The pinned same-platform replay tests intentionally stop if the reference histories diverge. Do not disable their assertions to pass another environment. The two independent generators do not invoke the stock cached main routine.

```bash
python -B -W error R26_Part1.py
python -B -W error R26_Abandonment.py
python -B -W error R26_Part2.py
python -B -W error R26_Forensics.py
python -B -W error R26_ShadowA.py
python -B -W error R26_Synthesis.py
python -B -W error R26_Checks.py
python -B -W error R26_Figure.py
```

No Slurm submission, branch edit or Lean verification is performed by these scripts. The fixed-action NoCross fixture uses simulated test responses and forces policy choices. Passing this fixture cannot establish the effect of the proposed policy on a matched ablation panel.
