# Zero-simulation review receipts

Task `t43690`: existing-record trace-cost and seed-sensitivity analysis.

- Scheduleurm identity: `S-HetMOO/review_b72d1f1/trace_cost_and_sensitivity`.
- Execution node: node004. PID: 212624. Log: `/tmp/sched_t43690.log`.
- Actual terminal status file: `/tmp/scheduleurm_exit_t43690_e41e9d5e15c3d679b74a3613.status`.
- Read terminal record: `0\t1796049012\t1796048958998870600:36368:4700`.
- Exit code 0; token matches queued task launch metadata.
- Zero new optimization or validation simulations. Input raw JSONL files remained on HPC.
- Outputs: cost/coverage JSON, final pilot evidence JSON, sensitivity CSVs and cost CSVs. Five small summaries totaling approximately 362 KB were retrieved.
- Recorded canonical cost 13,120,000; additional trace OOS 5,858,000 (including duplicated final trace OOS 842,000); canonical independent-run cost including trace OOS 18,978,000.
- Checks returned no endpoint HV/count discrepancy, nonincreasing trace-count sequence, or terminal OOS-count mismatch.

Task `t43691`: GPU2 Figure 3 redraw and compact evidence tables. PID3878082; actual terminal record `1\t1796049699\t1796049666231929300:36368:4700`. The script initially expected an explicit `problem` column in engineering trace CSVs; those two files instead identify the problem in their filename. The failure occurred before figure/table generation and used no simulator calls. The parser was corrected to the actual stored schema, and the failed receipt is retained.

Bounded corrected postprocessing task `t43692` uses the same verified GPU2 environment and a distinct output directory `figures_and_tables_corrected`. Inputs are saved summaries only; original figures remain preserved.

- GPU2 PID3879943; log `/tmp/sched_t43692.log`.
- Actual exit record `/tmp/scheduleurm_exit_t43692_5e99e19af9c345baffaa2b74.status`: `0\t1796049905\t1796049887009611900:46300:25952`.
- Exit 0 and matching launch token. Log: `FIGURE3_ONLY_COMPLETE; no simulation; GD/IGD valid denominators; partial cohorts unconnected`.
- Seven final output files: Figure 3 PDF/PNG; corrected per-checkpoint EC trace table; pilot-exclusion sensitivity table; actual trace-validation cost table; compact N800 CSV and sensitivity highlight JSON.
- Original experimental results and figures were preserved. Only the separate manuscript revision copy receives corrected artifacts.
