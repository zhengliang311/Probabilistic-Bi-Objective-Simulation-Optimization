
import json, pathlib, sys, time
from collections import defaultdict
import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, "/home/zhengliang01/scheduleurm_work/fh_hetkg_v7_2_dev_20261227/source")
from s_hetmoo_v7_2 import runner_v7_2 as R
from s_hetmoo_v2 import optimizer_v2 as O, woodbury_reml as W, tail_process as T, voi_kg as V

prob_name = sys.argv[1]
budget = int(sys.argv[2])
seed = int(sys.argv[3])
out_json = pathlib.Path(sys.argv[4])
out_json.parent.mkdir(parents=True, exist_ok=True)

prob = R._build_problem(prob_name)
timings = defaultdict(float)
counts = defaultdict(int)
stack = []

def enter(name):
    now = time.perf_counter()
    if stack:
        timings[stack[-1][0]] += now - stack[-1][1]
    stack.append([name, now])
    counts[name] += 1

def exit_scope():
    now = time.perf_counter()
    name, t0 = stack.pop()
    timings[name] += now - t0
    if stack:
        stack[-1][1] = now

def wrap(fn, name):
    def inner(*a, **kw):
        enter(name)
        try:
            return fn(*a, **kw)
        finally:
            exit_scope()
    return inner

W._fit_kernel_reml = wrap(W._fit_kernel_reml, "fit_kernel_reml")
W._fit_var_given_kernel = wrap(W._fit_var_given_kernel, "fit_var_given_kernel")
W._sobolev_spectral_lrt = wrap(W._sobolev_spectral_lrt, "sobolev_lrt")
W.fit_woodbury_reml_model = wrap(W.fit_woodbury_reml_model, "fit_woodbury_reml_other")
W.recondition_woodbury_reml_model = wrap(W.recondition_woodbury_reml_model, "recond_woodbury_reml")
O.recondition_woodbury_reml_model = W.recondition_woodbury_reml_model
W.select_basis_by_reml_evidence = wrap(W.select_basis_by_reml_evidence, "select_basis_outer")
O.select_basis_by_reml_evidence = W.select_basis_by_reml_evidence
T.fit_sectp_tail_model = wrap(T.fit_sectp_tail_model, "fit_sectp_tail")
O.fit_sectp_tail_model = T.fit_sectp_tail_model
T.recondition_sectp_tail_model = wrap(T.recondition_sectp_tail_model, "recond_sectp_tail")
O.recondition_sectp_tail_model = T.recondition_sectp_tail_model
W.WoodburyREMLModel.predict_mean = wrap(W.WoodburyREMLModel.predict_mean, "gp_predict_mean")
W.WoodburyREMLModel.predict_log_var = wrap(W.WoodburyREMLModel.predict_log_var, "gp_predict_log_var")
W.WoodburyREMLModel.train_posteriors_and_lodo = wrap(W.WoodburyREMLModel.train_posteriors_and_lodo, "gp_train_lodo")
T.SECTPTailModel.predict = wrap(T.SECTPTailModel.predict, "tail_predict")
T.SECTPTailModel.train_predict = wrap(T.SECTPTailModel.train_predict, "tail_train_predict")
O.compute_ehvi_and_pimp_2d = wrap(O.compute_ehvi_and_pimp_2d, "ehvi_2d")
O.compute_kg_exp = wrap(O.compute_kg_exp, "kg_exp")
O.compute_kg_rep = wrap(O.compute_kg_rep, "kg_rep")
O.select_bayes_optimal_frontier = wrap(O.select_bayes_optimal_frontier, "select_frontier")
prob.simulate = wrap(prob.simulate, "simulation")

opt = O.SHetKGOptimizer(prob, O.SHetKGConfig(total_budget=budget))
opt._generate_candidates = wrap(opt._generate_candidates, "candidate_gen")
opt._polish_top_candidates = wrap(opt._polish_top_candidates, "polish_outer")
opt._score_explore_candidates = wrap(opt._score_explore_candidates, "score_explore_outer")
opt._predict_all = wrap(opt._predict_all, "predict_all_outer")

with threadpool_limits(limits=1, user_api="blas"):
    t0 = time.perf_counter()
    enter("other_loop")
    res = opt.run(seed)
    exit_scope()
    tot = time.perf_counter() - t0

payload = {
    "problem": prob_name, "budget": budget, "seed": seed,
    "total_sec": tot, "n_unique": res.n_unique_designs,
    "n_seq_rep": res.n_seq_replicate, "basis": res.selected_basis,
    "n_rec": int(len(res.recommended_x)),
    "exclusive_sec": dict(sorted(timings.items(), key=lambda kv: -kv[1])),
    "calls": dict(counts),
}
out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps(payload, indent=2))
