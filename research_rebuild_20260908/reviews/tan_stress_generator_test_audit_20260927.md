# Stress benchmark physical-call accounting (2026-09-27)

Development tests invoked a stress simulator callable **64,521** times: 64,000 random full-vector responses from a discarded matched-probability construction and 521 deterministic injected-innovation stubs. The discarded random test was removed. None of these responses entered model fitting or the fixed-sequence experiments. They were not charged through `EvaluationBudget`, but remain physical generator calls and are counted here.

The quantile-anchored benchmark was used in two separate fixed-sequence experiments:

- Original risk-blind paths: 12 arms × 257 = **3,084** new random full-vector responses; the first two 136-call pilots were resumed within this total.
- New risk-screened (`feasible`) paths: 12 arms × 257 = **3,084** further random full-vector responses, using streams distinct from the blind paths; the first two 136-call pilots were likewise included.

Thus the two prediction experiments used **6,168** quantile-anchored random responses. Development tests plus both experiments account for **70,689** simulator callable invocations in this work. The later model refits and analytic-truth evaluations reused saved responses and made no further simulator calls. These counts are internal reproducibility records, not manuscript results.
