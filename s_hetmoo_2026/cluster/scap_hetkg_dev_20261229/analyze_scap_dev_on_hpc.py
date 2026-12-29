"""Aggregate and certify SCAP-HetKG Stage-2A/2B results remotely on HPC against frozen fh_dev.json."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from s_hetmoo_scap.runner import DEV_SEED_ALLOWLIST

PUBLISHED_BASELINES = (
    "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA", "SHetKG",
)


def load_and_verify(manifest_path: Path, results_dir: Path) -> tuple[dict, list[dict], dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_keys = {it["item_key"]: it for it in manifest["items"]}
    expected_sha = manifest["scap_source_sha256"]

    rows: list[dict] = []
    seen: set[str] = set()
    errors: list[str] = []
    receipts = sorted(results_dir.glob("shard_*.receipt.json"))
    valid_receipts = 0

    for rp in receipts:
        rc = json.loads(rp.read_text(encoding="utf-8"))
        jp = results_dir / rc["jsonl_file"]
        if not jp.exists():
            errors.append(f"Missing JSONL {rc['jsonl_file']}")
            continue
        raw = jp.read_bytes()
        if hashlib.sha256(raw).hexdigest() != rc["jsonl_sha256"]:
            errors.append(f"SHA mismatch for {rc['jsonl_file']}")
            continue
        if rc.get("scap_source_sha256") != expected_sha:
            errors.append(f"Source SHA mismatch in {rp.name}")
            continue
        shard_rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
        if len(shard_rows) != rc["n_expected"]:
            errors.append(f"Row count mismatch in {rp.name}: {len(shard_rows)} vs {rc['n_expected']}")
            continue
        valid_receipts += 1
        for r in shard_rows:
            k = r["item_key"]
            if k in seen:
                errors.append(f"Duplicate item_key {k}")
                continue
            if k not in expected_keys:
                errors.append(f"Unexpected item_key {k}")
                continue
            if int(r["seed"]) not in DEV_SEED_ALLOWLIST:
                errors.append(f"Disallowed seed in {k}")
                continue
            if int(r["total_evals"]) != int(r["budget"]):
                errors.append(f"Budget mismatch in {k}: {r['total_evals']} != {r['budget']}")
                continue
            seen.add(k)
            rows.append(r)

    missing = sorted(set(expected_keys) - seen)
    if missing:
        errors.append(f"Missing {len(missing)} items (first 5: {missing[:5]})")

    cert = dict(
        phase=manifest["phase"],
        scap_source_sha256=expected_sha,
        expected_items=len(expected_keys),
        valid_items=len(rows),
        receipts_found=len(receipts),
        valid_receipts=valid_receipts,
        missing_count=len(missing),
        errors=errors,
        complete=(not errors and len(rows) == len(expected_keys)),
    )
    return manifest, rows, cert


def load_frozen_baselines() -> dict[tuple[str, int, str], dict]:
    fh_path = ROOT / "s_hetmoo_cov" / "verification" / "fh_dev.json"
    if not fh_path.exists():
        return {}
    fh = json.loads(fh_path.read_text(encoding="utf-8"))
    out = {}
    for c in fh.get("cells", []):
        m = c.get("method")
        if m in PUBLISHED_BASELINES:
            out[(c["problem"], int(c["budget"]), m)] = dict(
                u_cov=float(c["u_cov"]),
                hv=float(c["hv"]),
                cvr=float(c["cvr"]),
                u_excl=float(c.get("u_excl", np.nan)),
            )
    return out


def summarize(manifest: dict, rows: list[dict], cert: dict, baselines: dict) -> tuple[dict, str]:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["problem"], int(r["budget"]), r["method"])].append(r)

    cells = sorted({(r["problem"], int(r["budget"])) for r in rows})
    methods = sorted({r["method"] for r in rows})

    cell_table = {}
    for prob, bud in cells:
        ckey = f"{prob}|B{bud}"
        entry = {}
        for m in methods:
            rs = groups.get((prob, bud, m), [])
            if not rs:
                continue
            hv_vals = [r["hv_ratio"] if r["hv_ratio"] is not None else r["hv"] for r in rs]
            entry[m] = dict(
                n=len(rs),
                u_cov=float(np.mean([r["u_cov"] for r in rs])),
                u_cov_sd=float(np.std([r["u_cov"] for r in rs], ddof=1)) if len(rs) > 1 else 0.0,
                hv_disp=float(np.mean(hv_vals)),
                hv_raw=float(np.mean([r["hv"] for r in rs])),
                cvr=float(np.mean([r["cvr"] for r in rs])),
                gd_feas=float(np.mean([r["gd_feas"] for r in rs])) if rs[0]["gd_feas"] is not None else None,
                igd_feas=float(np.mean([r["igd_feas"] for r in rs])) if rs[0]["igd_feas"] is not None else None,
                wall_sec=float(np.mean([r["wall_time_sec"] for r in rs])),
                splits=float(np.mean([r["n_splits_accepted"] for r in rs])),
                cross=float(np.mean([r["cross_site_var_updates"] for r in rs])),
                pairs=float(np.mean([r["n_fresh_pairs"] for r in rs])),
                kg_flips=float(np.mean([r["kg_flips"] for r in rs])),
                n_rep=float(np.mean([r["n_reported"] for r in rs])),
                per_seed={str(r["seed"]): dict(u_cov=r["u_cov"], hv=r["hv_ratio"] if r["hv_ratio"] is not None else r["hv"], cvr=r["cvr"]) for r in rs},
            )
        # Attach frozen baselines if available for this cell
        base_entry = {}
        for bm in PUBLISHED_BASELINES:
            if (prob, bud, bm) in baselines:
                base_entry[bm] = baselines[(prob, bud, bm)]
        cell_table[ckey] = dict(problem=prob, budget=bud, methods=entry, frozen_baselines=base_entry)

    # Route ranking & LOSO stability for Stage-2A competing routes
    route_summary = {}
    routes = [m for m in ("SCAP-A", "SCAP-B", "SCAP-C") if m in methods]
    if routes:
        ranks = defaultdict(list)
        loso_means = {s: defaultdict(list) for s in DEV_SEED_ALLOWLIST}
        beats_all_ext_u = defaultdict(int)
        beats_all_ext_cells = 0
        for prob, bud in cells:
            ckey = f"{prob}|B{bud}"
            ct = cell_table[ckey]
            scores = [(ct["methods"][r]["u_cov"], r) for r in routes if r in ct["methods"]]
            if len(scores) == len(routes):
                ordered = sorted(scores, key=lambda x: -x[0])
                for pos, (_, r) in enumerate(ordered, 1):
                    ranks[r].append(pos)
            if ct["frozen_baselines"]:
                beats_all_ext_cells += 1
                best_ext_u = max(v["u_cov"] for v in ct["frozen_baselines"].values())
                for r in routes:
                    if r in ct["methods"] and ct["methods"][r]["u_cov"] > best_ext_u:
                        beats_all_ext_u[r] += 1
            for s in DEV_SEED_ALLOWLIST:
                for r in routes:
                    if r in ct["methods"]:
                        vals = [v["u_cov"] for sk, v in ct["methods"][r]["per_seed"].items() if int(sk) != s]
                        if vals:
                            loso_means[s][r].append(float(np.mean(vals)))
        for r in routes:
            all_u = [cell_table[f"{p}|B{b}"]["methods"][r]["u_cov"] for p, b in cells if r in cell_table[f"{p}|B{b}"]["methods"]]
            all_cvr = [cell_table[f"{p}|B{b}"]["methods"][r]["cvr"] for p, b in cells if r in cell_table[f"{p}|B{b}"]["methods"]]
            all_t = [cell_table[f"{p}|B{b}"]["methods"][r]["wall_sec"] for p, b in cells if r in cell_table[f"{p}|B{b}"]["methods"]]
            ops_u = [cell_table[f"{p}|B{b}"]["methods"][r]["u_cov"] for p, b in cells if p in ("ED-Staff-24", "Microgrid-BESS-24") and r in cell_table[f"{p}|B{b}"]["methods"]]
            route_summary[r] = dict(
                mean_u_cov=float(np.mean(all_u)),
                ops_mean_u_cov=float(np.mean(ops_u)) if ops_u else None,
                mean_cvr=float(np.mean(all_cvr)),
                mean_wall_sec=float(np.mean(all_t)),
                max_wall_sec=float(max(r_row["wall_time_sec"] for r_row in rows if r_row["method"] == r)),
                mean_within_cell_rank=float(np.mean(ranks[r])) if ranks[r] else None,
                beats_all_6_frozen_baselines_u_cov=f"{beats_all_ext_u[r]}/{beats_all_ext_cells}",
                loso_u_cov={str(s): float(np.mean(loso_means[s][r])) for s in DEV_SEED_ALLOWLIST},
            )

    summary = dict(certificate=cert, route_summary=route_summary, cells=cell_table)

    # Render crisp markdown report
    lines = [
        f"# SCAP-HetKG {manifest['phase'].upper()} HPC Verified Summary",
        "",
        f"- **Source SHA-256**: `{cert['scap_source_sha256']}`",
        f"- **Merge Certificate**: `complete={cert['complete']}` (`{cert['valid_items']}/{cert['expected_items']}` items, `{cert['valid_receipts']}/{cert['receipts_found']}` valid receipts, errors={len(cert['errors'])})",
        "",
    ]
    if route_summary:
        lines.extend([
            "## 1. Competing-Route Summary (Dev Seeds 100..104)",
            "",
            "| Route | Mean $U_{\\mathrm{cov}}$ (20 cells) | Ops Mean $U_{\\mathrm{cov}}$ (6 cells) | Mean CVR | Mean Rank (1=best) | Beats Best of 6 Frozen Baselines ($U_{\\mathrm{cov}}$) | Mean Wall (s) | Max Wall (s) |",
            "| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |",
        ])
        for r, st in route_summary.items():
            lines.append(
                f"| `{r}` | {st['mean_u_cov']:+.5f} | {st['ops_mean_u_cov']:+.5f} | {st['mean_cvr']:.4f} | "
                f"{st['mean_within_cell_rank']:.2f} | **{st['beats_all_6_frozen_baselines_u_cov']}** | "
                f"{st['mean_wall_sec']:.1f} | {st['max_wall_sec']:.1f} |"
            )
        lines.append("")

    lines.extend([
        "## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)",
        "",
        "| Cell | " + " | ".join(methods) + " | Best Frozen Base ($U_{\\mathrm{cov}}$) | SHetKG ($U_{\\mathrm{cov}}$) |",
        "| :--- | " + " | ".join(["---:"] * len(methods)) + " | ---: | ---: |",
    ])
    for prob, bud in cells:
        ct = cell_table[f"{prob}|B{bud}"]
        row_cells = []
        for m in methods:
            if m in ct["methods"]:
                st = ct["methods"][m]
                row_cells.append(f"{st['u_cov']:+.4f} (HV={st['hv_disp']:.3f}, CVR={st['cvr']:.2f})")
            else:
                row_cells.append("—")
        if ct["frozen_baselines"]:
            best_m, best_v = max(ct["frozen_baselines"].items(), key=lambda kv: kv[1]["u_cov"])
            best_str = f"{best_v['u_cov']:+.4f} (`{best_m}`)"
            sh = ct["frozen_baselines"].get("SHetKG")
            sh_str = f"{sh['u_cov']:+.4f} (HV={sh['hv']:.3f}, CVR={sh['cvr']:.2f})" if sh else "—"
        else:
            best_str, sh_str = "*(B=800 synth)*", "—"
        lines.append(f"| `{prob} B={bud}` | " + " | ".join(row_cells) + f" | {best_str} | {sh_str} |")
    return summary, "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    manifest, rows, cert = load_and_verify(ROOT / args.manifest, Path(args.results_dir))
    baselines = load_frozen_baselines()
    summary, md = summarize(manifest, rows, cert, baselines)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    phase = manifest["phase"]
    (out_dir / f"MERGE_CERTIFICATE_{phase.upper()}.json").write_text(json.dumps(cert, indent=2) + "\n", encoding="utf-8")
    (out_dir / f"{phase}_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out_dir / f"{phase}_report.md").write_text(md, encoding="utf-8")
    print(md)
    if not cert["complete"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
