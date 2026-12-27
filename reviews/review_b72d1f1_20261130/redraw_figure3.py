"""Redraw only Figure 3 from saved summaries and server-verified trace denominators."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
ALL_SYN_PROBLEMS = list(range(10))
COVERAGE = {}

def _read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        data = list(csv.DictReader(stream))
    for row in data:
        problem = row['problem'] if path.name == 'phase4_trace_summary.csv' else 'ED-Staff-24' if path.name == 'ed24_trace_summary.csv' else 'Microgrid-BESS-24'
        key = (problem, int(row['budget']), int(row['evals']), row['stage'])
        evidence = COVERAGE[key]
        if int(row['n_seeds']) != evidence['n_seeds']:
            raise ValueError('Summary/raw trace denominator mismatch: ' + str(key))
        row['gd_n'] = evidence['gd_valid']
        row['igd_n'] = evidence['igd_valid']
    return data

def _save(fig, out_dir, stem):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ('pdf', 'png'):
        fig.savefig(out_dir / (stem + '.' + ext))
    plt.close(fig)

def write_evidence_tables(audit, audit_dir, out_dir):
    with (audit_dir / 'sensitivity_summary.csv').open() as stream:
        summary = list(csv.DictReader(stream))
    with (audit_dir / 'sensitivity_wilcoxon_holm.csv').open() as stream:
        tests = list(csv.DictReader(stream))
    external = {'BoTorch-qLogNEHVI', 'SAASBO-cMOO', 'MORBO-c', 'hetGP-cParEGO', 'SK-MOO-MOCBA', 'Tan-GPR-KG-Fixed'}
    def wlt(rows):
        wins = sum(float(r['holm_p']) < .05 and float(r['hv_diff_mean']) > 0 for r in rows)
        losses = sum(float(r['holm_p']) < .05 and float(r['hv_diff_mean']) < 0 for r in rows)
        return f'{wins}/{losses}/{len(rows)-wins-losses}'
    lookup = {(r['sample'],r['problem'],r['budget'],r['method']):r for r in summary}
    compact = []
    for problem in sorted({r['problem'] for r in summary}):
        eng = problem in {'ED-Staff-24','Microgrid-BESS-24'}
        scale = 1 if eng else 100
        before = lookup[('original20',problem,'800','S-HetMOO')]
        after = lookup[('exclude_pilot5',problem,'800','S-HetMOO')]
        pairs = [r for r in tests if r['sample']=='exclude_pilot5' and r['problem']==problem and r['budget']=='800' and r['anchor']=='S-HetMOO']
        hom = next(r for r in pairs if r['vs_method']=='Pooled-S-MOO')
        row = {'problem':problem, 'endpoint':'strict OOS HV' if eng else 'feasible HV (%)',
            'n_original':int(before['n']), 'n_sensitivity':int(after['n']),
            'hv20':scale*float(before['hv_mean']), 'hv15':scale*float(after['hv_mean']),
            'cvr15_pct':100*float(after['cvr_mean']), 'hom_diff15':scale*float(hom['hv_diff_mean']),
            'hom_holm15':float(hom['holm_p']), 'external_w_l_ns15':wlt([r for r in pairs if r['vs_method'] in external]),
            'no_feasible_return15':int(after['no_feasible_return_n'])}
        compact.append(row)
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir/'sensitivity_n800_compact.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(compact[0]));writer.writeheader();writer.writerows(compact)
    table = [r'\begin{tabular}{lrrrrrrr}',r'\toprule',r'Problem & HV (20) & HV (15) & CVR (15,\%) & $\Delta_{\mathrm{Hom}}$ & $p_{\mathrm{Holm}}$ & Ext. W/L/NS & No feas. \\',r'\midrule']
    for r in compact:
        table.append(f"{r['problem']} & {r['hv20']:.4f} & {r['hv15']:.4f} & {r['cvr15_pct']:.2f} & {r['hom_diff15']:+.4f} & {r['hom_holm15']:.4g} & {r['external_w_l_ns15']} & {r['no_feasible_return15']}/15 " + r'\\')
    table += [r'\bottomrule',r'\end{tabular}']
    (out_dir/'ec_sensitivity_pilot_exclusion.tex').write_text('\n'.join(table)+'\n')
    cost = [r'\begin{tabular}{lrrrrr}',r'\toprule',r'Problem & $N$ & Terminal OOS/run & Trace OOS/run & Duplicate final/run & Total research/run \\',r'\midrule']
    for r in audit['groups']:
        n=r['n_runs']
        cost.append(f"{r['problem']} & {r['budget']} & {r['terminal_oos_calls']/n:.0f} & {r['additional_trace_oos_calls']/n:.0f} & {r['duplicated_final_trace_oos_calls']/n:.0f} & {r['actual_calls_with_trace']/n:.0f} " + r'\\')
    cost += [r'\bottomrule',r'\end{tabular}']
    (out_dir/'ec_trace_validation_cost.tex').write_text('\n'.join(cost)+'\n')
    status = lambda r: 'W' if float(r['holm_p'])<.05 and float(r['hv_diff_mean'])>0 else 'L' if float(r['holm_p'])<.05 and float(r['hv_diff_mean'])<0 else 'NS'
    testmap={(r['sample'],r['problem'],r['budget'],r['anchor'],r['vs_method']):r for r in tests}
    changes=[]
    for r in tests:
        if r['sample']!='exclude_pilot5':continue
        old=testmap[('original20',r['problem'],r['budget'],r['anchor'],r['vs_method'])]
        if status(old)!=status(r):changes.append({'problem':r['problem'],'budget':r['budget'],'anchor':r['anchor'],'vs_method':r['vs_method'],'20':status(old),'15':status(r),'diff15':float(r['hv_diff_mean']),'holm15':float(r['holm_p'])})
    result={'zero_new_simulations':True,'sample_scope':'Drop the first five canonical seeds used in the current pilot; sensitivity only, not independent confirmation','n800_rows':compact,'changed_significance_statuses':changes}
    (out_dir/'SENSITIVITY_HIGHLIGHTS.json').write_text(json.dumps(result,indent=2)+'\n')

def annotate_trace_table(source, out_dir):
    problem_names = ['Het-RZDT1','Het-RZDT2','Het-RZDT5-Smooth','HD-Sparse-20','HD-Sparse-50','HD-Nonlin-20','HD-Spectral-30','HD-Spectral-30-Permuted','HD-Skewed-20','Homo-Null-20']
    named = {f'P{i+1}':p for i,p in enumerate(problem_names)}
    named.update({r'\texttt{'+p+'}':p for p in ['ED-Staff-24','Microgrid-BESS-24']})
    text = source.read_text(encoding='utf-8')
    text = text.replace('{lrlrrrrr}', '{lrlrrrrrr}').replace('{lrlrrr}', '{lrlrrrr}')
    text = text.replace('Stage &', 'Stage & $n$ &')
    text = text.replace('20 paired macroreplications; zero-leakage read-only snapshots', 'sample count $n$ shown at each checkpoint')
    text = text.replace('20 paired macroreplications; $1{,}000$ independent OOS scenarios per checkpoint front', 'sample count $n$ shown; $1{,}000$ OOS scenarios per recommended plan, independent of search')
    new = []
    for line in text.splitlines():
        parts = line.split(' & ')
        if parts[0] in named:
            evidence = COVERAGE[(named[parts[0]],800,int(parts[1]),parts[2])]
            if parts[0]=='P2' and parts[1]=='110':
                parts[4] += r'$^{[19]}$'
                parts[5] += r'$^{[19]}$'
            parts.insert(3,str(evidence['n_seeds']))
            line=' & '.join(parts)
        new.append(line)
    new.append(r'\noindent\scriptsize GD and IGD condition on a nonempty feasible return set. The superscript $[19]$ indicates 19 valid observations among 20 macroreplications. Counts below 20 at the Stage-3 midpoint arise when some runs have returned to exploration. OOS samples use common random numbers across checkpoints within each run; they are independent of the optimization stream.')
    (out_dir/'ec_trace.tex').write_text('\n'.join(new)+'\n',encoding='utf-8')
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.2,
    "axes.titlesize": 9.6,
    "axes.labelsize": 9.1,
    "legend.fontsize": 7.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.22,
    "grid.linestyle": "--",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})



def make_fig3_iterative_trajectories(results_root: Path, out_dir: Path):
    p4_trace_path = results_root / "results_phase4_20seeds" / "phase4_trace_summary.csv"
    ed_trace_path = results_root / "results_ed24_v23_20seeds" / "ed24_trace_summary.csv"
    mg_trace_path = results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_trace_summary.csv"

    p4_rows = _read_csv(p4_trace_path) if p4_trace_path.is_file() else []
    ed_rows = _read_csv(ed_trace_path) if ed_trace_path.is_file() else []
    mg_rows = _read_csv(mg_trace_path) if mg_trace_path.is_file() else []
    if not p4_rows:
        raise ValueError(f"Missing synthetic iterative trace CSV: {p4_trace_path}")

    focus_probs = [
        ("HD-Nonlin-20", "#004488", "o", "-"),
        ("HD-Sparse-50", "#009E73", "s", "--"),
        ("HD-Spectral-30", "#D55E00", "^", "-."),
        ("HD-Skewed-20", "#882255", "D", ":"),
        ("Homo-Null-20", "#666666", "v", "--"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.8))

    # Panels (a), (b), (c): Synthetic HV, GD, IGD trajectories at N=800
    for prob, col, mk, ls in focus_probs:
        sub = sorted(
            [r for r in p4_rows if r["problem"] == prob and r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        if not sub:
            continue
        xs = np.array([int(r["evals"]) for r in sub], dtype=float)
        n_s = np.array([max(int(r["n_seeds"]), 1) for r in sub], dtype=float)

        hv = 100.0 * np.array([float(r["hv_ratio_mean"]) for r in sub])
        hv_se = 100.0 * np.array([float(r["hv_ratio_std"]) for r in sub]) / np.sqrt(n_s)
        complete = n_s == 20
        axes[0, 0].errorbar(xs, np.where(complete, hv, np.nan), yerr=hv_se, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)
        for idx in np.flatnonzero(~complete):
            axes[0, 0].errorbar([xs[idx]], [hv[idx]], yerr=[hv_se[idx]], color=col, marker=mk, markerfacecolor='white', linestyle='none', capsize=1.6, markersize=4.0)

        gd_sub = [(int(r["evals"]), float(r["gd_mean"]), float(r["gd_std"]) / np.sqrt(max(int(r["gd_n"]), 1))) for r in sub if r.get("gd_mean") not in (None, "")]
        if gd_sub:
            gxs, gys, gse = zip(*gd_sub)
            full = np.array([next(int(r['n_seeds']) for r in sub if int(r['evals']) == x) == 20 for x in gxs])
            axes[0, 1].errorbar(gxs, np.where(full, gys, np.nan), yerr=gse, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)
            for idx in np.flatnonzero(~full):
                axes[0, 1].errorbar([gxs[idx]], [gys[idx]], yerr=[gse[idx]], color=col, marker=mk, markerfacecolor='white', linestyle='none', capsize=1.6, markersize=4.0)

        igd_sub = [(int(r["evals"]), float(r["igd_mean"]), float(r["igd_std"]) / np.sqrt(max(int(r["igd_n"]), 1))) for r in sub if r.get("igd_mean") not in (None, "")]
        if igd_sub:
            ixs, iys, ise = zip(*igd_sub)
            full = np.array([next(int(r['n_seeds']) for r in sub if int(r['evals']) == x) == 20 for x in ixs])
            axes[0, 2].errorbar(ixs, np.where(full, iys, np.nan), yerr=ise, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)
            for idx in np.flatnonzero(~full):
                axes[0, 2].errorbar([ixs[idx]], [iys[idx]], yerr=[ise[idx]], color=col, marker=mk, markerfacecolor='white', linestyle='none', capsize=1.6, markersize=4.0)

    for ax in axes[0]:
        ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax.set_xlim(90, 820)
        ax.set_xlabel("Optimization evaluations $t$")
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[0, 0].set_title("(a) Synthetic Feasible HV ($N=800$)", fontweight="bold")
    axes[0, 1].set_ylabel("Generational Distance (GD)")
    axes[0, 1].set_title("(b) Synthetic GD Trajectory ($N=800$)", fontweight="bold")
    axes[0, 2].set_ylabel("Inverted Gen. Distance (IGD)")
    axes[0, 2].set_title("(c) Synthetic IGD Trajectory ($N=800$)", fontweight="bold")
    axes[0, 0].text(.97, .12, '$t=760$: Nonlin/Skewed $n=17$\nSparse-50 $n=14$; others $n=20$', transform=axes[0,0].transAxes, ha='right', fontsize=6.7, bbox={'facecolor':'white','alpha':.85,'edgecolor':'none'})

    # Panel (d): 10-Problem Mean Synthetic HV + CVR across evaluation checkpoints
    by_ev = {}
    for r in p4_rows:
        if r["method"] == "S-HetMOO" and int(r["budget"]) == 800:
            by_ev.setdefault(int(r["evals"]), []).append(r)
    evs_all = sorted(e for e, lst in by_ev.items() if len(lst) == len(ALL_SYN_PROBLEMS))
    if evs_all:
        hv_agg = [100.0 * np.mean([float(r["hv_ratio_mean"]) for r in by_ev[e]]) for e in evs_all]
        cvr_agg = [100.0 * np.mean([float(r["cvr_mean"]) for r in by_ev[e]]) for e in evs_all]
        ax_d = axes[1, 0]
        complete = np.array([all(int(r['n_seeds']) == 20 for r in by_ev[e]) for e in evs_all])
        l1 = ax_d.plot(evs_all, np.where(complete, hv_agg, np.nan), color="#004488", marker="o", linewidth=2.0, markersize=4.5, label="Mean HV (%)")
        for idx in np.flatnonzero(~complete):
            ax_d.plot([evs_all[idx]], [hv_agg[idx]], color='#004488', marker='o', markerfacecolor='white', linestyle='none')
            ax_d.annotate('$n=14$--$20$', (evs_all[idx],hv_agg[idx]), xytext=(-44,-17), textcoords='offset points', fontsize=6.8)
        ax_d.set_ylabel("10-Prob. Mean HV (%)", color="#004488")
        ax_d.tick_params(axis="y", labelcolor="#004488")
        ax_d2 = ax_d.twinx()
        ax_d2.spines["top"].set_visible(False)
        ax_d2.grid(False)
        l2 = ax_d2.plot(evs_all, np.where(complete, cvr_agg, np.nan), color="#D55E00", marker="s", linestyle="--", linewidth=1.7, markersize=4.2, label="Mean CVR (%)")
        for idx in np.flatnonzero(~complete):
            ax_d2.plot([evs_all[idx]], [cvr_agg[idx]], color='#D55E00', marker='s', markerfacecolor='white', linestyle='none')
        ax_d2.set_ylabel("10-Prob. Mean CVR (%)", color="#D55E00")
        ax_d2.tick_params(axis="y", labelcolor="#D55E00")
        ax_d.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax_d.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax_d.set_xlabel("Optimization evaluations $t$")
        ax_d.set_title("(d) 10-Prob. Mean HV vs. CVR", fontweight="bold")
        ax_d.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="center right", frameon=True, framealpha=0.9, fontsize=7.3)

    # Panels (e), (f): Operational ED-Staff-24 and Microgrid-BESS-24 OOS HV & CVR trajectories
    for ax, rows_eng, title_str, leg_loc in (
        (axes[1, 1], ed_rows, "(e) ED-Staff-24 OOS Trajectory", "lower center"),
        (axes[1, 2], mg_rows, "(f) Microgrid-BESS-24 OOS Trajectory", "upper center"),
    ):
        sub = sorted(
            [r for r in rows_eng if r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        if sub:
            xs = [int(r["evals"]) for r in sub]
            hv = [float(r["oos_hv_strict_mean"]) for r in sub]
            hv_se = [float(r["oos_hv_strict_std"]) / np.sqrt(max(int(r["n_seeds"]), 1)) for r in sub]
            cvr = [100.0 * float(r["oos_cvr_strict_mean"]) for r in sub]
            complete = np.array([int(r["n_seeds"]) == 20 for r in sub])
            l1 = ax.errorbar(xs, np.where(complete, hv, np.nan), yerr=hv_se, color="#004488", marker="o", linewidth=2.0, markersize=4.3, capsize=1.8, label="OOS HV")
            for idx, row in enumerate(sub):
                if not complete[idx]:
                    ax.errorbar([xs[idx]], [hv[idx]], yerr=[hv_se[idx]], color="#004488", marker="o", markerfacecolor='white', linestyle="none", capsize=1.8, markersize=4.3)
                    ax.annotate("n=" + row["n_seeds"], (xs[idx], hv[idx]), xytext=(-20, 10), textcoords="offset points", fontsize=7, color="#004488")
            ax.set_ylabel("Strict OOS HV", color="#004488")
            ax.tick_params(axis="y", labelcolor="#004488")
            ax2 = ax.twinx()
            ax2.spines["top"].set_visible(False)
            ax2.grid(False)
            l2 = ax2.plot(xs, np.where(complete, cvr, np.nan), color="#D55E00", marker="^", linestyle="--", linewidth=1.7, markersize=4.3, label="OOS CVR (%)")
            for idx, row in enumerate(sub):
                if not complete[idx]:
                    ax2.plot([xs[idx]], [cvr[idx]], color="#D55E00", marker="^", markerfacecolor='white', linestyle="none", markersize=4.3)
            ax2.set_ylabel("OOS CVR (%)", color="#D55E00")
            ax2.tick_params(axis="y", labelcolor="#D55E00")
            ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
            ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
            ax.set_xlabel("Optimization evaluations $t$")
            ax.set_title(title_str, fontweight="bold")
            handles_e = [l1, l2[0]]
            ax.legend(handles_e, ["Strict OOS HV", "OOS CVR (%)"], loc=leg_loc, frameon=True, framealpha=0.92, fontsize=7.2)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles.extend([
        Line2D([0], [0], color="#777777", linestyle=":", linewidth=1.1, label="Stage 1→2 ($t=110$)"),
        Line2D([0], [0], color="#BB0000", linestyle=":", linewidth=1.1, label="Stage 2→3 ($t=720$)"),
    ])
    labels.extend(["Stage 1→2 ($t=110$)", "Stage 2→3 ($t=720$)"])
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=8.0, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90], w_pad=2.1)
    _save(fig, out_dir, "fig3_iterative_trajectories")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--results-root', required=True, type=Path)
    parser.add_argument('--audit', required=True, type=Path)
    parser.add_argument('--out-dir', required=True, type=Path)
    parser.add_argument('--original-trace-table', required=True, type=Path)
    args=parser.parse_args()
    audit=json.loads(args.audit.read_text())
    COVERAGE.update({(r['problem'], r['budget'], r['evals'], r['stage']):r for r in audit['trace_coverage']})
    make_fig3_iterative_trajectories(args.results_root, args.out_dir)
    write_evidence_tables(audit, args.audit.parent, args.out_dir)
    annotate_trace_table(args.original_trace_table, args.out_dir)
    print('FIGURE3_ONLY_COMPLETE; no simulation; GD/IGD valid denominators; partial cohorts unconnected')

if __name__=='__main__':
    main()
