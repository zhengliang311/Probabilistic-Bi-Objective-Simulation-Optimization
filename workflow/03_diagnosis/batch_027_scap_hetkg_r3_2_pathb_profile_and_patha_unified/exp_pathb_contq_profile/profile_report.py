"""Matched Gate A summaries, shared by B and the conditional A2 analysis."""
from statistics import mean

from round27 import P, B, C, LABEL, CELLS, SEEDS, HD, HET, identities, tasks, controls_panel

table, verdict = P.table, P.verdict


def profile(rows, arm, paths=True):
    assert identities(rows) == set(tasks(arm, (5, 1)) + controls_panel(arm))
    data = dict(runs=rows)
    g = C.summarize(data, arm, tuple(range(6)))
    part = C.partition(data, arm)
    dx = {LABEL[c]: g["cells"][LABEL[c]]["contrast"] for c in HET}
    dp = dict(part["cells"], pooled=part["pooled"])
    for entry in dp.values():
        v = entry["by_seed"]
        total = sum(v)
        shares = [d/total for d in v] if total else []
        entry["max_seed_share"] = max(shares, default=None)
        entry["max_share_seed"] = SEEDS[shares.index(max(shares))] if shares else None
    g.update(D_X=dict(dx, pooled=g["pooled"]), D_P=dp, partition=part["rows"])
    controls = [r for r in rows if r["mode"] == "NoCross"]
    drift = dict(pair_checks=sum(r["pair_checks"] for r in controls),
                 cross=sum(r["cross"] for r in controls),
                 nonzero=sum(r["nonzero_drift"] for r in controls),
                 max_l1=max(r["max_other_variance_l1"] for r in controls))
    g["drift"] = drift
    checks = g["global_checks"]
    checks.update(positive_DP=dp["pooled"]["mean"] > 0 and dp["pooled"]["min_loso"] > 0,
                  zero_drift=drift["nonzero"] == drift["cross"] == drift["max_l1"] == 0,
                  nosplit=part["zero_splits"] and all(r["slopes"] == [4]*3 for r in part["rows"]))
    if paths:
        pairs = []
        for mode, cells in (("NoCross", HET), ("NoSplit", HD)):
            for c in cells:
                for f, ctrl in zip(B.panel(data, arm, c), B.panel(data, arm, c, mode), strict=True):
                    a, b = f["action_path"], ctrl["action_path"]
                    same = a == b
                    assert same == (f["action_seq_sha256"] == ctrl["action_seq_sha256"])
                    first = None if same else next(i for i, (x, y) in enumerate(zip(a, b), 1) if x != y)
                    pairs.append(dict(cell=LABEL[c], seed=f["seed"], mode=mode, first_different_block=first,
                                      same_path=same, splits=f["splits"], delta=f["u_cov"]-ctrl["u_cov"]))
        zero = [p for p in pairs if p["mode"] == "NoSplit" and not any(p["splits"])]
        checks["identity"] = all(p["same_path"] and p["delta"] == 0 for p in zero)
        g.update(paired_paths=pairs, zero_split_paths=zero)
    g["gate_a"] = g["passes"] == 6 and all(checks.values())
    return g


def scorecard(lines, panels):
    rows = []
    for c, (name, budget) in enumerate(CELLS):
        for tag, g in panels.items():
            cs = g["cells"][LABEL[c]]
            x = cs["Full"]
            rows.append([name, budget, tag, *(x[k] for k in ("u_cov", "hv_disp", "arch", "cvr")),
                         x["pos_hv"], x["dual"], x["splits_G"], x.get("total_splits"),
                         C.missed(c, x) or "PASS"])
    lines.extend(["## Six-cell comparison", "",
                  "Full means over seeds 100–104. HV is raw for Microgrid and ED. Synthetic HVr and archive "
                  "coverage use the frozen Gate A divisors. Counts are totals over five runs."])
    table(lines, ["Cell", "B", "Method", "U", "HV or HVr", "Arch", "CVR", "Pos", "Dual", "G",
                  "Null splits", "Test or reason for failure"], rows)
    lines.append("Microgrid requires U > 0, CVR ≤ .25 and at least four positive reports. "
                 "ED requires U ≥ .15 and five positive reports. RZDT2 requires HVr ≥ .960 and four dual reports. "
                 "Nonlin and Spectral require Arch ≥ .980 and .955, respectively. Both and Null require "
                 "CVR ≤ .10. Null must have zero splits in all channels.")
    lines.append("")


def contrasts(lines, panels):
    lines.extend(["## Paired utility effects", "",
                  "D_X compares Full with NoCrossSiteVar. D_P compares Full with slope-preserving NoSplit. "
                  "Each difference uses the same cell and seed. Pooled effects average cells within seed. "
                  "Each LOSO fold drops the indicated seed from every contributing cell. Zero effects stay in the panel.", ""])
    for key in ("D_X", "D_P"):
        entries = [(tag, cell, x) for tag, g in panels.items() for cell, x in g[key].items()]
        lines.append(f"### {key}")
        table(lines, ["Method", "Cell", "Mean", *SEEDS],
              [[tag, cell, x["mean"], *x["by_seed"]] for tag, cell, x in entries])
        table(lines, ["Method", "Cell", "Min LOSO", *[f"Drop {s}" for s in SEEDS]],
              [[tag, cell, x["min_loso"], *x["loso"]] for tag, cell, x in entries])
        if key == "D_X":
            lines.append("In utility units, ΔU = Δdiscovered − Δomission − Δcharge. Discovered area uses "
                         "the reference rectangle. Omission removes unreported feasible area and charge is "
                         "the reported feasible area less realized utility.")
            rows = []
            for tag, g in panels.items():
                for c in HD:
                    x = g["cells"][LABEL[c]]
                    d = x["decomposition"]
                    rows.append([tag, LABEL[c], d["discovered"], -d["omission"], -d["charge"],
                                 x["contrast"]["mean"]])
            table(lines, ["Method", "Cell", "Δdiscovered", "Δomission", "Δcharge", "ΔU"], rows)
            table(lines, ["Method", "Pair checks", "Cross-site updates", "Nonzero drift", "Maximum off-site L1"],
                  [[tag, *g["drift"].values()] for tag, g in panels.items()])
        else:
            lines.append("The maximum single-seed share is max(d_s / Σd_s) using the net sum. "
                         "A zero sum has no defined share.")
            table(lines, ["Method", "Cell", "Seed", "Max share", "Full G-splits"],
                  [[tag, cell, x["max_share_seed"], x["max_seed_share"],
                    panels[tag]["hd_splits"] if cell == "pooled" else panels[tag]["cells"][cell]["Full"]["splits_G"]]
                   for tag, cell, x in entries])
    tag, g = next(iter(panels.items()))
    zero = g["zero_split_paths"]
    same = sum(p["same_path"] and p["delta"] == 0 for p in zero)
    lines.extend([f"### {tag} control checks", "",
                  f"NoSplit test for four slopes per channel and zero accepted splits across ten runs "
                  f"**{verdict(g['global_checks']['nosplit'])}**. Full had {g['hd_splits']} HD constraint splits. "
                  f"Of {len(zero)} Full runs with no splits in any channel, {same} matched the complete "
                  "ordered integer design and cost sequence and U exactly. Block numbers start at one. "
                  "The JSON also records first divergence against NoCross."])
    table(lines, ["Cell", "Seed", "Full splits", "Full U", "NoSplit U", "D_P", "Path equal", "First difference"],
          [[r["cell"], r["seed"], r["splits"], r["full"], r["unsplit"], r["D_P"], p["same_path"],
            p["first_different_block"]] for r, p in zip(g["partition"],
            [p for p in g["paired_paths"] if p["mode"] == "NoSplit"], strict=True)])


def losses(lines, data):
    rows = [r for r in data["runs"] if "coverage_loss" in r]
    if not rows:
        return
    lines.extend(["## Feasible coverage loss", "",
                  "D contains every sampled site, E keeps terminal probability ≥ .75 and S is the final report. "
                  "Only truly feasible sites contribute to each HV. All three ratios use the same unrounded "
                  "local reference_front() HV for that cell. Thus 1 − H_S = (1 − H_D) + (H_D − H_E) + (H_E − H_S)."])
    table(lines, ["Cell", "Local reference HV", "Gate A divisor"],
          [[LABEL[c], data["reference_hv"][str(c)], gate_unit(c)] for c in sorted({r["cell"] for r in rows})])
    if any(r["cell"] == 3 for r in rows):
        lines.append("Spectral uses the benchmark’s deterministic high-precision reference front. "
                     "Its local HV differs slightly from the archived Gate A divisor. This affects only scaling.")
    keys = ("H_D", "H_E", "H_S", "discovery_loss", "eligibility_loss", "selection_loss", "total_loss")
    groups = {}
    for r in rows:
        groups.setdefault((LABEL[r["cell"]], r["mode"]), []).append(r["coverage_loss"])
    out = []
    for (cell, mode), records in groups.items():
        out.append([cell, mode, "Mean", *(mean(v[k] for v in records) for k in keys)])
        out.extend([cell, mode, seed, *(v[k] for k in keys)] for seed, v in zip(SEEDS, records, strict=True))
    table(lines, ["Cell", "Mode", "Seed", "H_D", "H_E", "H_S", "Discovery", "Eligibility", "Selection", "Total"], out)


def gate_unit(c):
    name, budget = CELLS[c]
    z = B.SUMMARY["cells"][f"{name}|B{budget}"]["methods"]["SCAP-C"]
    return z["hv_raw"]/z["hv_disp"]


def provenance(lines, data):
    e = data["environment"]
    lines.extend(["## Execution record", "",
                  f"Manifest SHA-256 \x60{data['manifest_sha256']}\x60. Physical source length {data['total_loc']}. "
                  f"Windows Python {e['python']}, NumPy {e['numpy']}, SciPy {e['scipy']}. "
                  "Five local workers with OMP, MKL, OpenBLAS and NumExpr limited to one thread each. "
                  "Bytecode disabled. No Slurm jobs or confirmation seeds.", "",
                  "Each new row records its environment, manifest and SHA-256 of the compact ASCII JSON "
                  "array of ordered [integer design, block cost] pairs, including scheduled blocks. "
                  "Engineering scores use the original 1,000-draw evaluation banks. "
                  "The Windows c64 comparison comes from Round 25 exp_dp_r2_refinement/dp4c_64anti_results.json. "
                  "That file supplies the recorded scores without a separate environment dictionary.", ""])


def finish_b(data, prior, ref):
    rows = data["runs"] + prior["runs"]
    g = profile(rows, P.ARM)
    base = profile(ref["runs"], P.ref.ARM, paths=False)
    assert g["passes"] <= 5 and not g["cells"]["RZDT2"]["pass"]
    data["summary"] = dict(profile=g, c64=base, joined_rows=len(rows), release=False)
    panels = {"ContQ": g, "c64": base}
    rz = g["cells"]["RZDT2"]["Full"]
    dx, dp = g["D_X"]["pooled"], g["D_P"]["pooled"]
    failed = [f"{label} ({C.missed(LABEL.index(label), x['Full'])})"
              for label, x in g["cells"].items() if not x["pass"]]
    lines = ["# Protocol B · ContQ descriptive profile", "",
             f"**ContQ {g['passes']}/6, Windows c64 {base['passes']}/6. Non-releasing.** "
             f"Round 26 remains 1/2 with RZDT2 HVr {rz['hv_disp']} < .960 and {rz['dual']}/5 dual reports. "
             "Round 26 Gate A remains permanently ≤ 5/6. This profile cannot authorize release, merge or a lease.", "",
             "The 45 new runs comprise 20 Full, 15 NoCross and 10 NoSplit histories. "
             "The ten ED and RZDT2 Full rows entered the summary read-only from Round 26 after an exact "
             "environment match. Both original decision flags remain false.", "",
             "Failed cells were " + " and ".join(failed) + ".", "",
             f"Sharing variance information changed pooled U by {dx['mean']} with "
             f"{dx['positive']}/5 positive seed effects and minimum LOSO {dx['min_loso']}. "
             f"Enabling partitioning changed pooled U by {dp['mean']} with "
             f"{dp['positive']}/5 positive seed effects and minimum LOSO {dp['min_loso']}. "
             "Both contrasts measure changes over complete policies on the five reused development seeds.", ""]
    scorecard(lines, panels)
    contrasts(lines, panels)
    lines.extend(["## Per-run outcomes", "",
                  "Checked counts switchable comparisons, including equal-count ties. Flips count executed "
                  "changes from the short winner. The ten inherited rows retain their original telemetry."])
    table(lines, ["Cell", "Mode", "Seed", "U", "HV or HVr", "Arch", "CVR", "Size", "G", "Decisions",
                  "Checked", "Ties", "Flips", "Seconds"],
          [[LABEL[r["cell"]], r["mode"], r["seed"], r["u_cov"], r["hv_disp"], r["arch"], r["cvr"],
            r["size"], r["splits_G"], *(r.get("audit", r)[k] for k in
            ("decisions", "cont_checked", "cont_degen", "cont_flips")), r["wall_sec"]]
           for r in sorted(rows, key=C.identity)])
    losses(lines, data)
    provenance(lines, data)
    return "\n".join(lines)
