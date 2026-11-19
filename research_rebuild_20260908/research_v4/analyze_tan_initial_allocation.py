"""Read-only, block-level scoring of the fixed Tan initial-allocation study.

``status`` reports saved calls without evaluator truth. ``analyze`` validates
all six three-arm 160-response histories before consulting Tan analytic truth.
It never calls a simulator or changes an action.
"""

import argparse
from collections import Counter
from itertools import product
import json
from math import isfinite
from pathlib import Path

import numpy as np

from .analyze_tan_p1_area_pilot import _score_policy, _truth_cache
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_initial_allocation_20261004"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
GEOMETRY_SEEDS = (2026100413, 2026100414)
ARMS = ("A", "B", "C")
RESPONSE_STREAM = 20261004
INITIAL_CALLS = 128
FINAL_CALL = 160
ALPHA = .05
POSTERIOR_CUTOFF = .95
SEVERE_CUTOFF = .10
Z95 = 1.6448536269514722


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(
        encoding="utf-8").splitlines()]


def _finite_vector(values):
    return len(values) == 3 and all(isfinite(float(x)) for x in values)


def _normalization(domain, designs):
    return np.asarray([domain.normalize(point) for point in designs], dtype=float)


def _nearest_summary(source, target, *, self_set=False):
    if len(source) == 0 or len(target) == 0:
        return None
    distances = np.linalg.norm(source[:, None, :] - target[None, :, :], axis=2)
    if self_set:
        np.fill_diagonal(distances, np.inf)
    nearest = np.min(distances, axis=1)
    return {"minimum": float(np.min(nearest)),
            "median": float(np.median(nearest)),
            "maximum": float(np.max(nearest))}


def status(output_root=OUTPUT_ROOT):
    """Count existing response/decision records, without any Tan truth call."""
    root = Path(output_root)
    blocks = []
    for problem, seed in product(PROBLEMS, GEOMETRY_SEEDS):
        block = root / f"{problem}_{seed}"
        shared_path = block / "shared/responses.jsonl"
        shared = len(_jsonl(shared_path)) if shared_path.exists() else 0
        arms = {}
        for arm in ARMS:
            folder = block / arm
            initial_path = folder / "initial_responses.jsonl"
            arms[arm] = {
                "initial_suffix_responses": len(_jsonl(initial_path))
                if initial_path.exists() else 0,
                "continuation_responses": len(list(folder.glob("response_*.json"))),
                "saved_decisions": len(list(folder.glob("decision_*.json"))),
                "prediction_128_saved": (folder / "prediction_128.json").exists(),
                "pending": len(list(folder.glob("pending*.json"))),
                "failures": len(list(folder.glob("failure*.json"))),
            }
        blocks.append({"problem": problem, "geometry_seed": seed,
                       "shared_responses": shared,
                       "shared_pending": len(list((block / "shared").glob(
                           "pending_*.json"))),
                       "shared_failures": len(list((block / "shared").glob(
                           "failure_*.json"))),
                       "arms": arms})
    return {"response_stream": RESPONSE_STREAM,
            "completion_marker_saved": (root / "completion.json").exists(),
            "blocks": blocks, "analytic_truth_queries": 0}


def _check_rows(rows, schedule, first_call, label):
    if len(rows) != len(schedule):
        raise ValueError(f"{label}: response count differs from schedule")
    for call, (row, design) in enumerate(zip(rows, schedule), first_call):
        if (row["call"] != call or row["design"] != design
                or not _finite_vector(row["response"])):
            raise ValueError(f"{label}: response {call} differs from schedule")


def _check_prediction(prediction, reference, geometry, decision, label):
    if (prediction["reference"] != reference
            or prediction["candidate_pool"] != decision["candidate_pool"]
            or prediction["training_responses"] != INITIAL_CALLS
            or prediction["response_stream"] != RESPONSE_STREAM
            or prediction["allocation"] != decision["allocation"]
            or not isfinite(float(prediction["seconds"]))
            or prediction["seconds"] < 0.):
        raise ValueError(f"{label}: prediction does not match saved decision")
    for slice_name in ("axis", "panel", "pool"):
        cell = prediction["sections"][slice_name]
        designs = cell["designs"]
        size = len(designs)
        if not size or len(set(map(tuple, designs))) != size:
            raise ValueError(f"{label}: {slice_name} designs are empty or duplicated")
        if (len(cell["objective_mean"]) != size
                or len(cell["objective_variance"]) != size):
            raise ValueError(f"{label}: {slice_name} objective prediction count")
        if (slice_name == "panel" and designs != geometry["panel"]
                or slice_name == "pool" and designs != decision["candidate_pool"]):
            raise ValueError(f"{label}: {slice_name} differs from frozen designs")
        for row in (*cell["objective_mean"], *cell["objective_variance"]):
            if len(row) != 2 or not all(isfinite(float(x)) for x in row):
                raise ValueError(f"{label}: invalid objective prediction")
        for model_name in ("b", "g0"):
            risk = cell[model_name]
            for field in ("next_event_violation_probability",
                          "posterior_chance_feasibility_probability"):
                values = risk[field]
                if len(values) != size or any(
                        not isfinite(float(x)) or not 0. <= x <= 1.
                        for x in values):
                    raise ValueError(f"{label}: invalid {model_name} {field}")
        q95 = cell["g0"]["conditional_q95"]
        if len(q95) != size or any(not isfinite(float(x)) for x in q95):
            raise ValueError(f"{label}: invalid G0 conditional q95")


def _preflight(output_root):
    """Require every saved physical/action record before returning any block."""
    root = Path(output_root)
    completion = _read(root / "completion.json")
    expected = {"blocks": 6, "arms_complete": 18, "shared_calls": 384,
                "initial_arm_calls": 1152, "continuation_calls": 576,
                "actual_physical_calls": 2112, "response_stream": RESPONSE_STREAM,
                "unresolved_attempts": 0}
    if any(completion.get(key) != value for key, value in expected.items()):
        raise ValueError("completion marker does not match fixed physical budget")
    saved = []
    for problem, seed in product(PROBLEMS, GEOMETRY_SEEDS):
        block = root / f"{problem}_{seed}"
        protocol = _read(block / "protocol.json")
        geometry = _read(block / "geometry.json")
        if (protocol["problem"] != problem
                or protocol["geometry_seed"] != seed
                or protocol["response_stream"] != RESPONSE_STREAM
                or protocol["regime"] != "heteroscedastic_gaussian"):
            raise ValueError(f"{block}: protocol differs from fixed study")
        common = geometry["common"]
        b_new = geometry["B_new"]
        c_new = geometry["C_new"]
        if (len(geometry["bank"]) != 4096 or len(common) != 16
                or len(b_new) != 16 or len(c_new) != 16
                or len(set(map(tuple, geometry["bank"]))) != 4096
                or len(set(map(tuple, (*common, *b_new, *c_new)))) != 48
                or geometry["bank"][:16] != common
                or geometry["bank"][16:32] != b_new
                or not set(map(tuple, c_new)).issubset(
                    set(map(tuple, geometry["bank"][32:])))
                or len(geometry["panel"]) != 256
                or len(set(map(tuple, geometry["panel"]))) != 256
                or not set(map(tuple, geometry["panel"])).issubset(
                    set(map(tuple, geometry["bank"])))
                or set(map(tuple, geometry["panel"])) &
                set(map(tuple, (*common, *b_new, *c_new)))):
            raise ValueError(f"{block}: frozen geometry differs from v4.9")
        schedules = geometry["initial_schedules"]
        shared_schedule = geometry["shared_schedule"]
        if (len(shared_schedule) != 64
                or Counter(map(tuple, shared_schedule)) !=
                {tuple(point): 4 for point in common}):
            raise ValueError(f"{block}: shared schedule must have 64 calls")
        shared = _jsonl(block / "shared/responses.jsonl")
        _check_rows(shared, shared_schedule, 1, f"{block}/shared")
        if (list((block / "shared").glob("pending_*.json"))
                or list((block / "shared").glob("failure_*.json"))):
            raise ValueError(f"{block}: unresolved shared physical call")
        per_arm = {}
        for arm in ARMS:
            folder = block / arm
            schedule = schedules[arm]
            expected_counts = ({tuple(point): 8 for point in common} if arm == "A"
                               else {tuple(point): 4 for point in
                                     (*common, *(b_new if arm == "B" else c_new))})
            if (len(schedule) != INITIAL_CALLS
                    or schedule[:64] != shared_schedule
                    or Counter(map(tuple, schedule)) != expected_counts):
                raise ValueError(f"{block}/{arm}: initial schedule differs")
            suffix = _jsonl(folder / "initial_responses.jsonl")
            _check_rows(suffix, schedule[64:], 65, f"{block}/{arm}")
            if list(folder.glob("pending*.json")) or list(folder.glob("failure*.json")):
                raise ValueError(f"{block}/{arm}: unresolved physical call")
            initial = [*shared, *suffix]
            seen = set(map(tuple, schedule))
            actions = []
            for call in range(INITIAL_CALLS + 1, FINAL_CALL + 1):
                decision = _read(folder / f"decision_{call}.json")
                response = _read(folder / f"response_{call}.json")
                design = decision["selected_design"]
                index = decision["selected_pool_index"]
                if (decision["calls_before"] != call - 1
                        or decision["learning_step"] != call - INITIAL_CALLS
                        or decision["policy"] != "G0"
                        or decision["allocation"] != arm
                        or decision["response_stream"] != RESPONSE_STREAM
                        or decision["action_stream"] != 20261005
                        or decision["geometry_seed"] != seed
                        or decision["action_seed"] !=
                        seed * 10 + {"A": 1, "B": 2, "C": 3}[arm]
                        or not 0 <= index < len(decision["candidate_pool"])
                        or decision["candidate_pool"][index] != design
                        or decision["selected_type"] !=
                        ("repeat" if tuple(design) in seen else "new")
                        or response["call"] != call
                        or response["response_stream"] != RESPONSE_STREAM
                        or response["physical_code"] !=
                        {"A": 1, "B": 2, "C": 3}[arm]
                        or response["design"] != design
                        or not _finite_vector(response["response"])):
                    raise ValueError(f"{block}/{arm}: call {call} action/response differs")
                seen.add(tuple(design))
                actions.append((decision, response))
            prediction = _read(folder / "prediction_128.json")
            _check_prediction(prediction, protocol["reference"], geometry,
                              actions[0][0], f"{block}/{arm}")
            per_arm[arm] = {"initial": initial, "actions": actions,
                            "prediction": prediction}
        saved.append({"problem": problem, "geometry_seed": seed,
                      "protocol": protocol, "geometry": geometry,
                      "arms": per_arm})
    return completion, saved


def _classification(accepted, safe, severe):
    accepted = np.asarray(accepted, dtype=bool)
    return {"accepted": int(np.count_nonzero(accepted)),
            "true_feasible_covered": int(np.count_nonzero(accepted & safe)),
            "false_accepted": int(np.count_nonzero(accepted & ~safe)),
            "severe_false_accepted": int(np.count_nonzero(accepted & severe))}


def _score_prediction_slices(prediction, benchmark):
    reference = np.asarray(prediction["reference"], dtype=float)
    result = {}
    for slice_name in ("axis", "panel", "pool"):
        cell = prediction["sections"][slice_name]
        designs = [tuple(point) for point in cell["designs"]]
        true_y = np.asarray([benchmark.mean_response(point)[:2]
                             for point in designs], dtype=float)
        true_p = np.asarray([benchmark.violation_probability(point)
                             for point in designs], dtype=float)
        true_q95 = np.asarray([benchmark.mean_response(point)[2]
                               + Z95 * benchmark.noise_scale(point)
                               for point in designs], dtype=float)
        predicted_y = np.asarray(cell["objective_mean"], dtype=float)
        safe, severe = true_p <= ALPHA, true_p > SEVERE_CUTOFF
        inside = np.all(true_y < reference, axis=1)
        predicted_inside = np.all(predicted_y < reference, axis=1)
        relevant = safe & inside
        risk = {}
        for model_name in ("b", "g0"):
            saved = cell[model_name]
            p = np.asarray(saved["next_event_violation_probability"], dtype=float)
            q = np.asarray(saved["posterior_chance_feasibility_probability"],
                           dtype=float)
            scored = {"next_event_probability_mae": float(np.mean(np.abs(p-true_p))),
                      "next_event_p_at_most_005": _classification(
                          p <= ALPHA, safe, severe),
                      "posterior_Q_at_least_095": _classification(
                          q >= POSTERIOR_CUTOFF, safe, severe)}
            joint = predicted_inside & (q >= POSTERIOR_CUTOFF)
            scored["joint_objective_mean_and_posterior_Q"] = {
                "accepted": int(np.count_nonzero(joint)),
                "true_relevant": int(np.count_nonzero(relevant)),
                "true_relevant_covered": int(np.count_nonzero(joint & relevant)),
                "true_relevant_missed": int(np.count_nonzero(~joint & relevant)),
                "false_accepted": int(np.count_nonzero(joint & ~relevant)),
                "severe_false_accepted": int(np.count_nonzero(joint & severe)),
            }
            if model_name == "g0":
                predicted_q95 = np.asarray(saved["conditional_q95"], dtype=float)
                scored["conditional_q95_mae"] = float(np.mean(
                    np.abs(predicted_q95 - true_q95)))
                scored["conditional_q95_bias"] = float(np.mean(
                    predicted_q95 - true_q95))
            risk[model_name.upper()] = scored
        result[slice_name] = {
            "designs": len(designs), "true_feasible": int(safe.sum()),
            "true_feasible_inside_reference": int(relevant.sum()),
            "true_inside_reference": int(inside.sum()),
            "predicted_objective_mean_inside_reference": int(predicted_inside.sum()),
            "missed_true_feasible_inside_reference": int(np.count_nonzero(
                relevant & ~predicted_inside)),
            "false_predicted_inside_reference": int(np.count_nonzero(
                predicted_inside & ~inside)),
            "objective_mean_mae": np.mean(np.abs(predicted_y-true_y),
                                           axis=0).tolist(),
            "objective_mean_bias": np.mean(predicted_y-true_y, axis=0).tolist(),
            "risk": risk,
        }
    return result


def _score_geometry(geometry, domain):
    common = geometry["common"]
    axis = [(first,) + (0,) * (domain.dimension - 1)
            for first in domain.levels[0]]
    common_x, axis_x = _normalization(domain, common), _normalization(domain, axis)
    panel_x = _normalization(domain, geometry["panel"])
    result = {}
    for arm in ARMS:
        designs = common if arm == "A" else [
            *common, *(geometry["B_new"] if arm == "B" else geometry["C_new"])]
        x = _normalization(domain, designs)
        added = designs[16:]
        result[arm] = {
            "initial_unique_designs": len(designs),
            "initial_nearest_neighbor": _nearest_summary(x, x, self_set=True),
            "initial_to_public_axis": _nearest_summary(x, axis_x),
            "public_axis_to_initial": _nearest_summary(axis_x, x),
            "heldout_panel_to_initial": _nearest_summary(panel_x, x),
            "added_to_common": _nearest_summary(
                _normalization(domain, added), common_x) if added else None,
            "added_to_public_axis": _nearest_summary(
                _normalization(domain, added), axis_x) if added else None,
        }
    return result


def analyze(output_root=OUTPUT_ROOT):
    """Score all completed arms; no Tan evaluator is read before _preflight."""
    completion, blocks = _preflight(output_root)
    results = []
    for block in blocks:
        problem = block["problem"]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        truth = _truth_cache(benchmark)
        front = set(benchmark.reference_designs())
        reference = block["protocol"]["reference"]
        front_hv = hypervolume_2d([truth(point)[1] for point in front], reference)
        if front_hv <= 0.:
            raise ValueError(f"{problem}: analytic reference front HV is zero")
        arms = {}
        for arm in ARMS:
            saved = block["arms"][arm]
            expected_axis = [[first] + [0] * (benchmark.domain.dimension - 1)
                             for first in benchmark.domain.levels[0]]
            if saved["prediction"]["sections"]["axis"]["designs"] != expected_axis:
                raise ValueError(f"{problem}/{arm}: public first-axis panel differs")
            trajectory = _score_policy(saved["initial"], saved["actions"],
                                       truth, front, reference, ALPHA)
            arms[arm] = {
                "initial_effective_responses": INITIAL_CALLS,
                "final_effective_responses": FINAL_CALL,
                "initial_unique_designs": len(set(tuple(row["design"])
                                                  for row in saved["initial"])),
                "public_axis_training_designs": len(
                    set(map(tuple, expected_axis)) &
                    {tuple(row["design"]) for row in saved["initial"]}),
                "prediction_128_compute_seconds": saved["prediction"]["seconds"],
                "initial_visited_true_feasible_hv_ratio":
                    trajectory["initial_visited_true_feasible_hv"] / front_hv,
                "final_visited_true_feasible_hv_ratio":
                    trajectory["final_visited_true_feasible_hv"] / front_hv,
                "visited_true_feasible_hv_gain_ratio":
                    trajectory["visited_true_feasible_hv_gain"] / front_hv,
                "learning_new": trajectory["new"],
                "learning_repeat": trajectory["repeat"],
                "learning_queries_true_p_above_005":
                    trajectory["learning_queries_true_p_above_005"],
                "learning_queries_true_p_above_010":
                    trajectory["learning_queries_true_p_above_010"],
                "learning_queries_next_event_p_le_005_true_p_gt_005":
                    trajectory["learning_queries_predicted_safe_true_unsafe"],
                "learning_queries_next_event_p_le_005_true_p_gt_010":
                    trajectory["learning_queries_predicted_safe_true_severely_unsafe"],
                "selected_true_feasible_in_reference_steps":
                    trajectory["selected_true_feasible_in_reference_steps"],
                "steps_with_true_feasible_reference_candidate":
                    trajectory["steps_with_true_feasible_reference_candidate"],
                "recorded_decision_compute_seconds":
                    trajectory["recorded_decision_compute_seconds"],
                "recorded_decision_compute_seconds_total":
                    trajectory["recorded_decision_compute_seconds_total"],
                "visited_hv_ratio_trajectory": [
                    {"call": row["call"],
                     "ratio": row["visited_true_feasible_hv"] / front_hv}
                    for row in trajectory["hv_trajectory"]],
                "prediction_128": _score_prediction_slices(
                    saved["prediction"], benchmark),
            }
        differences = {f"{left}_minus_{right}": {
            metric: arms[left][metric] - arms[right][metric]
            for metric in ("initial_visited_true_feasible_hv_ratio",
                           "final_visited_true_feasible_hv_ratio",
                           "visited_true_feasible_hv_gain_ratio")}
            for left, right in (("B", "A"), ("C", "A"), ("C", "B"))}
        results.append({
            "problem": problem, "geometry_seed": block["geometry_seed"],
            "reference": reference,
            "dimension": benchmark.domain.dimension,
            "levels_per_coordinate": [len(levels)
                                      for levels in benchmark.domain.levels],
            "discrete_domain_size": int(np.prod(
                [len(levels) for levels in benchmark.domain.levels],
                dtype=np.int64)),
            "analytic_true_feasible_front_hv": float(front_hv),
            "geometry": _score_geometry(block["geometry"], benchmark.domain),
            "arms": arms, "paired_differences": differences,
        })
    return {"response_stream": RESPONSE_STREAM,
            "physical_calls": completion["actual_physical_calls"],
            "physical_calls_by_stage": {key: completion[key] for key in
                                        ("shared_calls", "initial_arm_calls",
                                         "continuation_calls")},
            "effective_calls_per_arm": FINAL_CALL,
            "independent_terminal_validation_calls": 0,
            "blocks": results}


def markdown(result):
    lines = ["# Tan 初始评价分配试验", "",
             f"六个几何区组、三臂各 160 次有效完整评价；实际物理调用 "
             f"**{result['physical_calls']}** 次（公共前缀共享）。解析真值只在全部"
             "响应与行动记录完整后用于开发评分；独立终端验证 0 次。", "",
             "| 问题/序列 | 臂 | 128 次访问集 HV/真前沿 | 160 次访问集 HV/真前沿 | "
             "新点/重复 | 真风险 >.10 查询 | 未观测面板目标漏判 | "
             "未观测面板 B/G0 联合保留 | 未观测面板 B/G0 联合严重误纳 | 决策计算秒 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for block in result["blocks"]:
        label = f"{block['problem']}/{str(block['geometry_seed'])[-2:]}"
        for arm in ARMS:
            row = block["arms"][arm]
            panel = row["prediction_128"]["panel"]
            b_joint = panel["risk"]["B"]["joint_objective_mean_and_posterior_Q"]
            g0_joint = panel["risk"]["G0"]["joint_objective_mean_and_posterior_Q"]
            lines.append(
                f"| {label} | {arm} | "
                f"{row['initial_visited_true_feasible_hv_ratio']:.3f} | "
                f"{row['final_visited_true_feasible_hv_ratio']:.3f} | "
                f"{row['learning_new']}/{row['learning_repeat']} | "
                f"{row['learning_queries_true_p_above_010']} | "
                f"{panel['missed_true_feasible_inside_reference']}/"
                f"{panel['true_feasible_inside_reference']} | "
                f"{b_joint['true_relevant_covered']}/"
                f"{g0_joint['true_relevant_covered']}/"
                f"{panel['true_feasible_inside_reference']} | "
                f"{b_joint['severe_false_accepted']}/"
                f"{g0_joint['severe_false_accepted']} | "
                f"{row['recorded_decision_compute_seconds_total']:.1f} |")
    lines += ["", "表中目标漏判、联合保留和严重误纳均仅针对各区组共同的 256 个"
              "未观测设计。联合保留列依次为 B、G0 与真实机会可行且位于目标参考域内的"
              "设计数；联合判别要求预测目标均值进入参考域且后验机会可行概率"
              " Q≥.95。成对差值按六个几何区组逐组保存在 JSON 中；公共前缀"
              "使三臂相关，每次查询及面板内设计都不是独立重复。B 与 G0 的"
              "下次违约概率和后验机会可行概率也分别保存在各面板评分中。", "",
              "RZDT1/2 的共同未观测面板每组仅有 0 或 1 个真实可行且位于"
              "目标参考域内的设计，不能据此判断相关区域的覆盖。RZDT2/14 的 B 臂"
              "在公开首轴上由 G0 联合判别严重误纳 14 个设计，尽管表中该臂"
              "未观测面板为 0；RZDT2/13 的 C 臂在第 129 次候选池中由 G0 "
              "联合保留 66/70 个真实相关设计，但最终已访问真可行超体积比例"
              "为 0.805，低于 A 臂的 0.939。预测支持不能单独证明搜索优势。", "",
              "## 局限", "",
              "这是 Tan 人工问题上 160 次预算的开发比较；已知首轴与解析前沿只"
              "用于评分。尚未完成 8192 次搜索、其他约束分布或独立终端推荐验证。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "analyze"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--markdown-output", type=Path)
    args = parser.parse_args()
    result = status(args.output_root) if args.command == "status" else analyze(
        args.output_root)
    output = args.json_output or (args.output_root / "analysis.json"
                                  if args.command == "analyze" else None)
    if output is not None:
        with output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    if args.command == "analyze":
        report = args.markdown_output or ROOT / "reviews/tan_initial_allocation_result_20260928.md"
        with report.open("x", encoding="utf-8") as stream:
            stream.write(markdown(result))
    print(json.dumps(result if args.command == "status" else {
        "command": args.command, "blocks": len(result["blocks"]),
        "physical_calls": result["physical_calls"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
