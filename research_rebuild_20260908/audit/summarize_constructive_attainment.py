"""Present the completed analytical comparisons without changing their endpoints."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/constructive_attainment_diagnostic'
OUT = ROOT/'outputs/constructive_attainment_summary'
EVENTS = (None, '1/2', '4/5', '9/10', '1')
EVENT_LABELS = ('Nonempty', r'$\rho=0.5$', r'$\rho=0.8$', r'$\rho=0.9$', r'$\rho=1$')
COLORS = ('#287d73', '#e1e5e8', '#ca7945')


def decimal(value, upper=False, digits=6):
    scaled = F(value)*10**digits
    n = -(-scaled.numerator//scaled.denominator) if upper else scaled.numerator//scaled.denominator
    return f'{n//10**digits}.{n%10**digits:0{digits}d}'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    records = json.loads((SOURCE/'results.json').read_text(encoding='utf-8'))
    summary = json.loads((SOURCE/'summary.json').read_text(encoding='utf-8'))
    protocol = json.loads((SOURCE/'protocol.json').read_text(encoding='utf-8'))
    assert len(records) == summary['rows'] == 60
    assert summary['results_sha256'] == sha(SOURCE/'results.json')
    keyed = {(r['world'], r['budget'], r['rho']): r for r in records}
    assert len(keyed) == 60
    OUT.mkdir(exist_ok=True)
    rows = []
    for world in range(4):
        for n in (12, 24, 32):
            for rho in EVENTS:
                r = keyed[world, n, rho]
                lower, upper = F(r['safe_event_success_lower']), F(r['information_success_upper'])
                assert 0 <= lower <= upper <= 1
                lo, hi = decimal(lower), decimal(upper, True)
                assert F(lo) <= lower <= upper <= F(hi)
                rows.append({'world': world, 'source_parameter': r['source_parameter'], 'N': n,
                             'rho': rho, 'L_exact': str(lower), 'U_exact': str(upper),
                             'L_display_down': lo, 'U_display_up': hi,
                             'constructed_region': {'eta_lower': '0', 'eta_upper': str(lower), 'upper_inclusive': True},
                             'unresolved_region': {'eta_lower': str(lower), 'eta_upper': str(upper), 'lower_inclusive': False, 'upper_inclusive': True},
                             'excluded_region': {'eta_lower': str(upper), 'eta_upper': '1', 'lower_inclusive': False, 'upper_inclusive': True}})
    interpretation = {
        'definition': 'eta is the required probability of safe nonempty recommendation or safe geometric hypervolume attainment at a fixed source parameter.',
        'L': 'Lower endpoint for coverage AND attainment by the specified fixed-sample procedure; not its exact actual safe success probability.',
        'U': 'Previously derived Gaussian information upper bound for any algorithm uniformly safe over the original parameter domain with at most N distinct-design calls.',
        'regions': 'eta <= L is sufficient for the constructed rule; eta > U is excluded for the stated algorithm class; L < eta <= U remains unresolved.',
        'scope': 'Four parameter points only. The safety statement is uniform; these success calculations do not establish uniform high success over the parameter domain. Each N is a separate single-look procedure.',
        'arithmetic': 'Formal endpoints are exact rationals. Text displays L down and U up to six decimals. Binary floats are used solely to draw the figure.',
        'no_new_study': True,
        'new_simulation_calls': 0,
        'results_sha256': sha(SOURCE/'results.json'),
    }
    (OUT/'requirements_regions.json').write_text(json.dumps({'interpretation': interpretation, 'rows': rows}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    worlds = [f'$\\theta={float(F(t)):g},\\ v={float(F(v)):g}$' for t, v in protocol['source_worlds']]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})

    def panel(ax, world, n, numbers=False):
        for y, rho in enumerate(EVENTS):
            r = keyed[world, n, rho]
            l, u = float(F(r['safe_event_success_lower'])), float(F(r['information_success_upper']))
            ax.barh(y, l, color=COLORS[0], height=.58)
            ax.barh(y, u-l, left=l, color=COLORS[1], height=.58)
            ax.barh(y, 1-u, left=u, color=COLORS[2], height=.58)
            ax.plot((l, u), (y, y), linestyle='none', marker='|', color='#172b35', markersize=10, markeredgewidth=1)
            if numbers:
                ax.text(1.025, y, f"[{decimal(r['safe_event_success_lower'])}, {decimal(r['information_success_upper'], True)}]", va='center', fontsize=9, clip_on=False)
        ax.set_xlim(0, 1)
        ax.set_ylim(4.6, -.6)
        ax.set_yticks(range(5), EVENT_LABELS)
        ax.set_xticks((0, .25, .5, .75, 1), ('0', '0.25', '0.5', '0.75', '1'))
        ax.grid(axis='x', color='#ffffff', alpha=.75, linewidth=.8)
        ax.set_axisbelow(False)
        ax.tick_params(axis='both', length=0)
        ax.set_title(worlds[world]+f', $N={n}$', loc='left', fontsize=10.5, pad=9)
        for spine in ('left', 'bottom'):
            ax.spines[spine].set_visible(False)

    legend = [Patch(color=c, label=l) for c, l in zip(COLORS, ('Constructed: $\\eta\\leq L$', 'Unresolved: $L<\\eta\\leq U$', 'Excluded: $\\eta>U$'))]
    fig, axes = plt.subplots(4, 3, figsize=(13.2, 10), sharex=True)
    for world in range(4):
        for j, n in enumerate((12, 24, 32)):
            panel(axes[world, j], world, n)
    fig.suptitle('Bounds on attainable success probability', fontsize=16, x=.5, y=.99)
    fig.supxlabel('Required success probability $\\eta$', y=.055)
    fig.legend(handles=legend, loc='lower center', ncol=3, frameon=False, bbox_to_anchor=(.5, .005))
    fig.subplots_adjust(left=.075, right=.985, top=.94, bottom=.105, wspace=.38, hspace=.49)
    for ext in ('png', 'svg'):
        fig.savefig(OUT/f'attainability_all60.{ext}', dpi=220, facecolor='white')
    plt.close(fig)
    fig, axes = plt.subplots(4, 1, figsize=(8.2, 9.5), sharex=True)
    for world, ax in enumerate(axes):
        panel(ax, world, 32, numbers=True)
    axes[0].text(1.025, -.95, 'Lower and upper bounds', fontsize=9, clip_on=False)
    fig.suptitle('Attainability with 32 distinct-design observations', fontsize=14, x=.5, y=.99)
    fig.supxlabel('Required success probability $\\eta$', y=.052)
    fig.legend(handles=legend, loc='lower center', ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(.5, .005))
    fig.subplots_adjust(left=.14, right=.72, top=.93, bottom=.105, hspace=.55)
    for ext in ('png', 'svg'):
        fig.savefig(OUT/f'attainability_N32.{ext}', dpi=220, facecolor='white')
    plt.close(fig)

    report = ['# 构造下界与信息上界的联合判读', '',
              '这是已完成解析结果的整理，不是新实验。η表示要求达到的安全成功概率。η≤L时，现有固定终点程序已证明满足该要求；η>U时，原完整参数域上统一安全且最多N次不重复观测的任何算法都不能满足；L<η≤U仍未解决。', '',
              'L来自“参数覆盖且达标”事件，不是实际成功概率的精确值；U来自原高斯信息界，不是该积分上端。下表L向下、U向上保留6位小数。四点成功概率不能外推成全参数域统一高成功。各N是分开的单次观察终点。', '',
              '| θ | v | N | 要求 | L（向下） | U（向上） |', '|---|---|---:|---|---:|---:|']
    for r in rows:
        report.append(f"| {r['source_parameter'][0]} | {r['source_parameter'][1]} | {r['N']} | {r['rho'] or '非空'} | {r['L_display_down']} | {r['U_display_up']} |")
    (OUT/'REPORT.md').write_text('\n'.join(report)+'\n', encoding='utf-8')

    tex = [r'\subsection{Constructive lower bounds and information upper bounds}',
           'The following comparisons use the original 32-design Gaussian model, the full public parameter rectangle, and four fixed source parameters. At each sample size, the constructed procedure observes designs in increasing order of known relative variance, with design-index tie breaking. The recommendation error is at most $0.05$ throughout the public parameter rectangle, whereas the success probabilities below are evaluated only at the four stated parameters. Each sample size defines a separate procedure.',
           'The lower endpoint $L$ bounds the probability of parameter coverage and safe target attainment. The upper endpoint $U$ is the Gaussian information bound for all uniformly safe procedures using at most $N$ distinct-design observations. Hence a required success probability $\\eta\\leq L$ is attained by the construction, $\\eta>U$ is impossible for this class, and $L<\\eta\\leq U$ is unresolved. An upper endpoint for the coverage-and-attainment integral alone does not upper-bound actual safe success.',
           r'\begin{table}[htbp]\centering', r'\caption{Safe nonempty success: constructive lower and information upper bounds. Lower bounds are rounded down and upper bounds up to six decimals.}',
           r'\label{tab:constructivene}', r'\small\setlength{\tabcolsep}{5pt}', r'\begin{tabular}{ccccc}\hline',
           r'$\theta$ & $v$ & $N=12$ & $N=24$ & $N=32$\\\hline']
    def bounds(world, n, rho):
        r = keyed[world, n, rho]
        return '['+decimal(r['safe_event_success_lower'])+', '+decimal(r['information_success_upper'], True)+']'
    for world in range(4):
        t, v = protocol['source_worlds'][world]
        tex.append(' & '.join([f'{float(F(t)):g}', f'{float(F(v)):g}']+[bounds(world, n, None) for n in (12,24,32)])+r'\\')
    tex.extend([r'\hline\end{tabular}\end{table}',
                r'\begin{table}[htbp]\centering', r'\caption{Safe hypervolume attainment: all 48 comparisons. The target is $\rho H^*(\theta,v)$ with recommendation capacity three. Each entry gives $[L,U]$, rounded outwards.}',
                r'\label{tab:constructivequality}', r'\scriptsize\setlength{\tabcolsep}{3pt}', r'\begin{tabular}{ccc|cccc}\hline',
                r'$\theta$ & $v$ & $N$ & $\rho=0.5$ & $\rho=0.8$ & $\rho=0.9$ & $\rho=1$\\\hline'])
    for world in range(4):
        t, v = protocol['source_worlds'][world]
        for n in (12,24,32):
            tex.append(' & '.join([f'{float(F(t)):g}', f'{float(F(v)):g}', str(n)]+[bounds(world, n, rho) for rho in EVENTS[1:]])+r'\\')
        tex.append(r'\hline')
    tex.extend([r'\end{tabular}\end{table}',
                'These are deterministic analytical evaluations of the ideal Gaussian procedure. They use no sampled responses or additional simulation calls. The integration tolerance is $10^{-6}$, including the omitted-tail upper bound, with at most 4096 final subintervals per integral. All 60 displayed comparisons meet this tolerance. Coinciding geometric target boundaries reuse the same integral and do not create independent statistical evidence. Neither these pointwise results nor an unresolved interval establish performance under unknown objective means, model misspecification, or a different observation regime.'])
    assert summary['converged_rows'] == 60
    (ROOT/'manuscript/constructive_attainment_results_section.tex').write_text('\n\n'.join(tex)+'\n', encoding='utf-8')
    files = [p for p in OUT.iterdir() if p.is_file() and p.name != 'presentation_check.json']
    check = {'rows':60, 'quality_rows':48, 'nonempty_rows':12, 'all_display_endpoints_outward':True,
             'matplotlib_version':matplotlib.__version__, 'source_results_sha256':sha(SOURCE/'results.json'),
             'new_simulation_calls':0, 'files':{p.name:sha(p) for p in files},
             'results_tex_sha256':sha(ROOT/'manuscript/constructive_attainment_results_section.tex')}
    (OUT/'presentation_check.json').write_text(json.dumps(check, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'rows':60, 'all_display_endpoints_outward':True, 'output':str(OUT)}))


if __name__ == '__main__':
    main()
