"""Bounded, read-only source inspection; writes a new factual inventory only.

No simulator imports, parameter estimation, CDF evaluation, or integration.
Existing histories are read only to count complete design keys.
"""
from pathlib import Path
from fractions import Fraction
from collections import Counter
import hashlib
import json
import math

WORKSPACE = Path(__file__).resolve().parents[2]
REBUILD = WORKSPACE / "research_rebuild_20260908"
SOURCES = {}


def read(path):
    path = WORKSPACE / path
    raw = path.read_bytes()
    SOURCES[path.relative_to(WORKSPACE).as_posix()] = hashlib.sha256(raw).hexdigest()
    return raw.decode("utf-8-sig")


def js(path):
    return json.loads(read(path))


def dimensions(path):
    d = js(path)
    levels = [math.floor(Fraction(str(hi))) - math.ceil(Fraction(str(lo))) + 1
              for lo, hi in d["bounds"]]
    assert len(levels) == d["d"] and min(levels) > 0
    return dict(decision_dimension=d["d"], levels_per_coordinate=levels,
                level_count_frequencies=dict(sorted(Counter(levels).items())),
                nominal_cartesian_size_exact=str(math.prod(levels)),
                cardinality_scope="integer bounds product, not independently validated engineering admissible-space size",
                actual_engineering_admissible_size=None)


def main():
    current_path = "research_rebuild_20260908/reviews/rebuild_case_scale_inventory.json"
    current = js(current_path)
    for p, h in current["source_hashes"].items():
        full = "research_rebuild_20260908/" + p
        read(full)
        assert SOURCES[full] == h
    cases = current["cases"]
    for row in cases:
        row["sources"] = ["research_rebuild_20260908/" + p for p in row["sources"]]
        row["evidence_location"] = "reconstruction"

    rzdt_rows = []
    for folder in ("server311_checkpointed_full_20260519", "server311_nv_full_20260520"):
        for p in sorted((WORKSPACE / "Final_Submission" / folder).glob("*/*/result.json")):
            name = p.relative_to(WORKSPACE).as_posix()
            d = js(name)
            meta = js(p.with_name("run_meta.json").relative_to(WORKSPACE).as_posix())
            assert d["completed"] and d["N"] == meta["N"] == 150 and d["d"] == meta["d"] == 5
            h = d["observation_history"]
            assert len(h) == d["n_simulations"] == 150
            u = len({tuple(x["x"]) for x in h})
            rzdt_rows.append(dict(source=name, problem=d["problem"], method=d["method"],
                                  rep=d["rep"], budget=150, initialization=30,
                                  logged_calls=len(h), unique_complete_designs=u))
    assert len(rzdt_rows) == 60
    for problem, levels in [("RZDT1", [101]*5), ("RZDT2", [101]*5), ("RZDT5_RR", [101]+[51]*4)]:
        rows = [r for r in rzdt_rows if r["problem"] == problem]
        cases.append(dict(case_id="legacy_"+problem, evidence_location="legacy",
                          decision_dimension=5, levels_per_coordinate=levels,
                          design_space_size=math.prod(levels), budget=150, initialization=30,
                          runs=len(rows), actual_online_calls=sum(r["logged_calls"] for r in rows),
                          repeated_runs=sum(r["unique_complete_designs"] < 150 for r in rows),
                          repeat_calls=sum(150-r["unique_complete_designs"] for r in rows),
                          unique_design_range=[min(r["unique_complete_designs"] for r in rows),max(r["unique_complete_designs"] for r in rows)],
                          within_run_repetition="present in saved complete-design histories; not strict one-call evidence",
                          evidence_role="historical GPR-KG/GPR-KG-nV, not current method validation",
                          cost_unit="one Gaussian three-response vector; components are not three independent problem replications",
                          sources=["Final_Submission/GPR_KG_Code/gpr_kg.py", "Final_Submission/README_REPRODUCE.md"]+[r["source"] for r in rows]))

    traffic = "Final_Submission/GPR_KG_Code/results/ingolstadt21"
    td = dimensions(traffic+"/decision_space.json")
    traffic_rows = []
    for p in sorted((WORKSPACE/traffic).glob("*/summary.json")):
        name = p.relative_to(WORKSPACE).as_posix()
        d = js(name)
        assert d["d"] == 44 and d["N"] == 300 and d["n0"] == 100
        traces = [json.loads(line) for line in read(p.with_name("snapshots.jsonl").relative_to(WORKSPACE).as_posix()).splitlines() if line.strip()]
        keys = [tuple(t["x_selected"]) for t in traces]
        assert len(keys) == 200
        traffic_rows.append(dict(source=name, method=d["method"], partition=d.get("partition_method"),
                                 seed=d["seed"], budget=d["N"], initialization=d["n0"],
                                 declared_unique_designs=d["n_unique_solutions"],
                                 logged_adaptive_calls=len(keys), logged_adaptive_unique=len(set(keys)),
                                 recorded_wall_seconds=d["wall_time_sec"]))
    assert len(traffic_rows) == 40
    baseline=js(traffic+"/baseline.json"); hetero=js(traffic+"/hetero_test.json")
    cases.append(dict(case_id="legacy_ingolstadt21_local_phase_variant",evidence_location="legacy",**td,
                      budget=300,initialization=100,runs=40,declared_online_calls=12000,
                      checked_adaptive_response_records=8000,
                      duplicate_run_sources=[r["source"] for r in traffic_rows if r["declared_unique_designs"]<300],
                      separately_recorded_baseline_calls=baseline["n_reps"],
                      separately_recorded_variance_diagnostic_calls=hetero["M"]*hetero["R"],
                      within_run_repetition="39 summaries say 300 unique; one says 299 and its adaptive trace independently contains a repeated complete design",
                      cost_unit="one 3600-s modeled SUMO scenario returns three correlated traffic summaries; normalization baseline and variance diagnostics extra",
                      cost_scope="12000 counts declared optimization calls only; no claim all historical diagnostics/evaluations are completely accounted for",
                      admissibility_scope="current application code replaces selected green phase durations, keeps other phases and states; no fixed-cycle equality or network-wide legal-plan audit established here",
                      limitation="local 44-dimensional network differs from exact RESCO 45-dimensional network; current defaults 400 do not replace saved N300; old measured/predicted HV is not new finite-sample-safe HV",
                      sources=[traffic+"/decision_space.json",traffic+"/case_study_aggregate_summary.json",
                               "Final_Submission/GPR_KG_Code/experiments/ingolstadt21/sumo_sim.py",
                               "Final_Submission/GPR_KG_Code/experiments/ingolstadt21/ingolstadt21_problem.py",
                               "Final_Submission/GPR_KG_Code/experiments/ingolstadt21/config.py",
                               "Final_Submission/GPR_KG_Code/experiments/ingolstadt21/data/SOURCE_PROVENANCE.md"]+[r["source"] for r in traffic_rows]))

    old_intas="Final_Submission/GPR_KG_Code/results/intas/snapshots/2026-05-02_phase2_complete"
    it=dimensions(old_intas+"/decision_space.json")
    ir=[]
    for p in sorted((WORKSPACE/old_intas).glob("*/summary.json")):
        name=p.relative_to(WORKSPACE).as_posix(); d=js(name)
        assert d["d"]==88 and d["N"]==300 and d["n0"]==100
        ir.append(dict(source=name,method=d["method"],budget=300,initialization=100,
                       declared_unique_designs=d["n_unique_solutions"],recorded_wall_seconds=d["wall_time_sec"]))
    assert len(ir)==2
    now=dimensions("Final_Submission/GPR_KG_Code/results/intas/decision_space.json")
    cases.append(dict(case_id="legacy_intas_archived_88_dimensions",evidence_location="legacy",**it,
                      budget=300,initialization=100,runs=2,declared_online_calls=600,
                      within_run_repetition="both summaries declare 300 unique; raw histories not audited in this bounded inspection",
                      cost_unit="one large SUMO network scenario; recorded total run times include computation and simulation",
                      current_map_dimension=now["decision_dimension"],
                      limitation="current map is 36-dimensional, while completed summaries and archived map are 88-dimensional; current map must not be applied retrospectively. No complete engineering admissibility audit or new-method validation.",
                      sources=[old_intas+"/decision_space.json","Final_Submission/GPR_KG_Code/results/intas/decision_space.json"]+[r["source"] for r in ir]))

    protected="Final_Submission/GPR_KG_Code/results/correctness_gate/protected_shared_formal_calibration_e43118d7_20260908"
    panel=js(protected+"/formal_panel.json")
    assert panel["budget_per_cell"]==90 and panel["cell_count"]==30 and panel["total_response_vector_count"]==2700
    cases.append(dict(case_id="legacy_protected_variance_calibration",evidence_location="legacy",
                      decision_dimension=5,levels_per_coordinate=[3]*5,design_space_size=243,
                      budget=90,runs=30,actual_online_calls=2700,within_run_repetition="declared one design one call",
                      evidence_role="six generated response families x five seeds; variance calibration only, no design optimization or terminal portfolio efficacy",
                      sources=[protected+"/formal_panel.json",protected+"/summary.json",
                               "Final_Submission/GPR_KG_Code/generated_component_specialist_identifiability.py",
                               "Final_Submission/GPR_KG_Code/generated_protected_shared_component_identifiability.py"]))
    available=[
       dict(case_id="exact_resco_v1",decision_dimension=45,levels_per_coordinate=None,design_space_size=None,
            execution_status="future fresh mapping and rerun required; no current-rebuild execution",
            sources=["Final_Submission/GPR_KG_Code/experiments/ingolstadt21/data/SOURCE_PROVENANCE.md"]),
       dict(case_id="legacy_SVCC",decision_dimension=5,levels_per_coordinate=[7]*5,design_space_size=7**5,
            execution_status="analytic full enumeration and opened historical learnability/calibration development; no reconstructed optimizer performance panel",
            sources=["Final_Submission/GPR_KG_Code/prospective_svcc.py","Final_Submission/GPR_KG_Code/POST_C10_B0_SVCC_OUTCOME_20260817.md"]),
       dict(case_id="Profile_SVCC",decision_dimension=10,levels_per_coordinate=[3]*10,design_space_size=3**10,
            execution_status="source mechanism available; this bounded inspection does not validate a matching executed optimizer study",
            sources=["Final_Submission/GPR_KG_Code/prospective_profile_svcc.py"]),
       dict(case_id="StageContam_raw",decision_dimension=12,levels_per_coordinate=[2]*12,design_space_size=2**12,
            execution_status="new raw Markov adapter and small tests only; no reconstructed optimization panel",
            response_unit="one initial state plus 12 transitions, joint burden and terminal indicator; old batch64 moment-matched Gaussian is a different observation law, not 64 saved raw trajectories",
            sources=["research_rebuild_20260908/reviews/stage_contam_adapter_review.md","research_rebuild_20260908/research_v3/stage_contam_raw.py","Final_Submission/GPR_KG_Code/stage_contam_mocc.py"]),
       dict(case_id="PestControl_MOCC",decision_dimension=25,levels_per_coordinate=[5]*25,design_space_size=5**25,
            execution_status="source adapter available; no matching executed current optimizer panel established",
            response_unit="one 25-stage path; five nominal categories per stage, not an ordinal five-level metric without justification",
            sources=["Final_Submission/GPR_KG_Code/pest_control_mocc.py"]),
       dict(case_id="Changsha_VISSIM",decision_dimension=None,levels_per_coordinate=None,design_space_size=None,
            execution_status="historical manuscript description; a matching decision map and complete run-level call accounting were not established by this bounded inspection",
            limitation="15 signalized intersections is a network count, not verified decision dimension",
            sources=["research_rebuild_20260908/reviews/project_history_review.md"])]
    tv=js("research_rebuild_20260908/outputs/terminal_verification_development/summary.json")
    terminal_calls=sum(g["external_raw_calls"] for g in tv["groups"])
    assert terminal_calls==184440
    auxiliary=dict(terminal_verification=dict(original_rows=576,external_repeats_per_original_recommended_design=120,
                      actual_external_calls=terminal_calls,design_space_size=289,
                      scope="separate repeated-point validation, not strict globally one-response-per-design; rows share original instances and random streams",
                      sources=["research_rebuild_20260908/outputs/terminal_verification_development/protocol.json","research_rebuild_20260908/outputs/terminal_verification_development/summary.json"]),
                   analytical_replays=dict(scope="mixture/constant-variance comparisons, quality bounds, information bounds, constructive/curved integrals and 48 derived enclosures reuse data or exact mechanisms; zero new primitive trajectories, not new independent studies"))
    for row in cases+available:
        for p in row.get("sources",[]): read(p)
    read(auxiliary["terminal_verification"]["sources"][0])
    report=dict(date="2026-09-09",status="bounded_source_inventory_completed",
                scope="Major named executed cases plus explicitly separated historical/available mechanisms; not an exhaustive re-audit of all legacy runs",
                cases=cases,available_or_planned_not_current_performance=available,auxiliary_costs_and_reuse=auxiliary,
                legacy_run_checks=dict(rzdt=rzdt_rows,traffic44=traffic_rows,intas88=ir),
                warnings=["decision dimension differs from statistical parameter dimension, basis dimension, output count, or prediction-node count",
                          "traffic bounds products are nominal encoding sizes, not established engineering-admissible counts",
                          "current code identity is not automatically historical execution source identity",
                          "no grand total of project simulation calls or independent samples is claimed"],
                new_simulator_calls=0,new_response_draws=0,new_cdf_calls=0,new_integrals=0,
                distinct_saved_response_history_entries_examined_for_key_counts=17000,
                source_hashes=dict(sorted(SOURCES.items())))
    target=REBUILD/"reviews/case_dimension_budget_inventory.json"
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(output=target.as_posix(),cases=len(cases),available=len(available),
                         source_count=len(SOURCES),rzdt_repeat_runs=sum(r["unique_complete_designs"]<150 for r in rzdt_rows),
                         rzdt_repeat_calls=sum(150-r["unique_complete_designs"] for r in rzdt_rows),
                         traffic44_size=td["nominal_cartesian_size_exact"],
                         intas88_size=it["nominal_cartesian_size_exact"],new_simulation_calls=0),ensure_ascii=False))


if __name__ == "__main__":
    main()
