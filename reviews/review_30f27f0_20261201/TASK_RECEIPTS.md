# OR-v12 independent statistical review receipt

This is a zero-simulation review of existing Wilcoxon p-values. It does not rerun optimization, objective evaluations, constraint responses, or OOS simulation.

## Task identity and bounded recovery

- Original task: `t43828`, signature `S-HetMOO/review_30f27f0/holm_family_audit`, GPU2, 1 CPU, 512 MB.
- The initial submission mistakenly supplied two remote paths to `wait_for_files`, which Scheduleurm checks with the controller's local `os.stat`. The task remained `queued`; a fresh state read confirmed `node=null`, `remote_pids=[]`, `exit_status_path=null`, and `exit_status_token=null`.
- The supported Scheduleurm cancellation returned `cancelled queued task t43828 by Liang@TrafficS`. No remote process had started and no calculation was consumed.
- Replacement `t43832` kept the same signature, command, resource limits, remote input and output directory, omitting the incorrect local prerequisite field. Actual remote input and interpreter existence had already been verified. No scheduler source or shared queue JSON was edited, and the two tasks never ran concurrently.

## Execution and terminal evidence

- Node: `gpu2`; remote host returned `erzhu419-Super-Server`.
- Process: `117145`.
- Working directory: `/home/erzhu419/shetmoo_review_30f27f0_20261201`.
- Interpreter: `/home/erzhu419/shetmoo_venv/bin/python`.
- Script: `/home/erzhu419/shetmoo_review_30f27f0_20261201/audit_holm_family.py`.
- Input: `/home/erzhu419/shetmoo_review_b72d1f1_20261130/sensitivity_wilcoxon_holm.csv` (65,350 bytes, retained original; no raw response download).
- Output: `/home/erzhu419/shetmoo_review_30f27f0_20261201/results`.
- Log: `/tmp/sched_t43832.log`.
- Actual terminal record: `/tmp/scheduleurm_exit_t43832_a4bdb567806a564b2c620b27.status`.
- Record contents: `0\t1796115082\t1796115048380355300:35196:35396`.
- Exit code `0`; terminal launch token equals the queue token `1796115048380355300:35196:35396`. The scheduler's cached status still read `running` during collection while its recorded `exit_code` was already `0`; completion here rests on the matching actual terminal record and complete outputs.

## Result and retrieved scope

The audit checked 588 existing comparisons in 72 groups, retained 516, and independently reconstructed the archived old-family Holm values with zero discrepancies. There are 11 changed rejection states: five in the 20-seed cohort and six in the 15-seed cohort. The N=800 headline claims and 12 sensitivity-table external-comparator counts were retained.

Only these three small result files were retrieved, totalling 77,553 bytes:

| File | Bytes |
|---|---:|
| `HOLM_RETAINED_COMPARISONS.csv` | 68,577 |
| `HOLM_FAMILY_SHIFTS.csv` | 1,639 |
| `HOLM_FAMILY_AUDIT.json` | 7,337 |

The review script is archived locally alongside these outputs. This receipt certifies the stated task and arithmetic audit; it is not an end-to-end rerun of all figures or a renewed audit of the optimizer.
