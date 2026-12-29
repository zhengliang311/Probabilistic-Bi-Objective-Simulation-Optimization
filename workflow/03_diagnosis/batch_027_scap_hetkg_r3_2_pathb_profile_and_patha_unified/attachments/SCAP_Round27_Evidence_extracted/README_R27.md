# Reproducing the Round 27 audit

The inputs are the research repository at cfca0dd3b8a2892995be01889e754d87e6275318, including its workflow tree. Use an LF checkout. Extract this archive to a separate scratch folder and work there. No generated solver is installed. All scored trajectories in the audit are replays of previously observed histories. No confirmation or withheld tasks are scheduled.

Linux used CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and the repository dependencies, including threadpoolctl. Retain assertions. Set SCAP_ROOT to an absolute path to that checkout.

```bash
export SCAP_ROOT=/absolute/path/to/cfca0dd
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
sha256sum --check SHA256SUMS
python -B -W error R27_Ledger.py
python -B -W error R27_Access.py
python -B -W error R28_Option1.py
```

The ledger uses the included A1a replay plus the original repository ledgers. R27_Access reads ten frozen Round 26 traces. R28_Option1 runs synthetic checks only. Its sources() and configure() helpers construct the single prospective candidate in memory. They contain no benchmark launch entry point. The generator depends on the exact source strings of the registered code. A manifest mismatch must be diagnosed before registration. The generator and observer lines are outside the five measured core files. The script prints the expected synthetic summary in R28_Option1_checks.json.

The two optional commands below repeat only already observed decisions on the specified dev seeds. Each command writes its local output file again. Use a separate scratch copy to keep the included bytes. Wall times, gzip metadata and floating-point ties can vary by environment. Compare per-seed action hashes for A1a, and the verified score, block and split fields for Linux references.

```bash
python -B -W error R27_EndpointAudit.py
python -B -W error R27_Reference.py
python -B -W error R27_Ledger.py
```

- R27_EndpointAudit.py reuses the original Path A preflight and five ED A1a tasks, then records the ordered prices and the next action after deleting the additional longer row. It never calls A1b or A2. In the compressed JSON, zero means all 63-quantile grid lower bounds vanish across depths. The endpoint group with a positive bound is separate. Each ordered entry contains action ID, priced prefix length, score and paid status. The remaining horizon is H. The execution still takes only the first block. The compressed JSON includes recommended-site probabilities, evaluation-bank violation rates and the ordered action arrays.
- R27_Reference.py replays five archived Linux RZDT2 c64 and five label64 references. The observer evaluates current access after the original decision. It never returns a modified decision. These Linux rows are historical references from Round 25. They are independent of the withheld Round 27 Path A RZDT2 screen.
- R27_Ledger.json contains paired effects and all same-seed deletions. Cell order is Microgrid, RZDT2, Nonlin, Spectral, Null, ED. The profile and c64 fields refer to the documented Windows panel. linux_c64 refers to the Linux reference. Seed order is 100 through 104.
- R27_Provenance.json records changed paths and Git blob IDs from the GitHub comparisons. Ref ordering is sufficient for the reported version comparisons. It cannot authenticate a local start time. The supplied reports matched the corresponding result blobs.
- R28_Option1.py is a proposed falsification specimen. No development trajectories have been run for this candidate. The script has not been preregistered, tested under the whole project suite or kernel-verified. Freeze the complete runner and scorer before any new benchmark trajectory.
