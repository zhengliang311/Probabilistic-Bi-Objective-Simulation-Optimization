"""Prepare scientific tables from the 48 existing exact derived intervals."""
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]


def display(value, upper=False):
    value = F(value)
    scaled = value * 10**9
    n = -(-scaled.numerator // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    result = f'{n//10**9}.{n%10**9:09d}'
    assert value <= F(result) < value+F(1,10**9) if upper else value-F(1,10**9) < F(result) <= value
    return result


def run():
    out = ROOT/'outputs/full_success_enclosure_summary'
    if out.exists():
        raise FileExistsError('Use the preserved scientific summary; do not overwrite it.')
    src = ROOT/'outputs/full_success_enclosure_derivation/results.json'
    rows = json.loads(src.read_text(encoding='utf-8'))
    by_key = {(r['world'],r['budget'],F(r['rho'])): r for r in rows}
    identities = [(w,n,rho) for w in range(4) for n in (12,24,32) for rho in (F(1,2),F(4,5),F(9,10),F(1))]
    assert len(by_key) == len(rows) == 48 and set(identities) == set(by_key)
    for row in rows:
        lo, hi = map(F,row['actual_safe_quality_success_interval'])
        assert row['display_9digits'] == {'lower':display(lo),'upper':display(hi,True)}
        assert hi == F(row['coverage_event_interval'][1])+F(1,20) < F(row['information_upper_exact'])
        assert hi-lo <= F(50001,1000000)
    main = [r'\subsection{Success intervals for the fixed Gaussian example}',
        r'Applying \eqref{eq:fullsuccessenclosure} to all four source parameters, three sample sizes, and four positive relative targets gives 48 intervals. Each is obtained by exact endpoint arithmetic on the previously evaluated coverage integral and matching information bound. All 48 upper endpoints equal $I_U+1/20$ and are strictly smaller than the corresponding information bounds. Every interval has width at most $0.050001000$, including the original integration uncertainty. No new simulation observations or probability integrals are needed for this calculation.',
        r'Table~\ref{tab:fullsuccessmain} illustrates the distinction at $N=32$ and $\rho=0.8$. At $(\theta,v)=(0.2,1.4)$, the specified procedure has safe-quality success probability at most $0.050304547$, although the upper bound for the broader class of uniformly safe algorithms is larger. At $(-0.05,0.6)$, its probability lies between $0.643030050$ and $0.693031051$. These conclusions characterize the unchanged procedure under the ideal Gaussian model. They do not establish attainable probabilities for other algorithms or improved statistical performance. The electronic companion retains all 48 comparisons.',
        r'\begin{table}[htbp]',r'\centering',
        r'\caption{Safe attainment of $80\%$ of optimal hypervolume with 32 distinct-design observations. Lower endpoints are rounded down and upper endpoints up to nine decimal places.}',
        r'\label{tab:fullsuccessmain}',r'\begin{tabular}{rrrr}',r'\hline',
        r'$(\theta,v)$ & $L$ & $U_{\rm rule}$ & $U_{\rm KL}$\\',r'\hline']
    params = [r'$(-0.05,0.6)$',r'$(-0.05,1.4)$',r'$(0.2,0.6)$',r'$(0.2,1.4)$']
    main_rows=[]
    for w in range(4):
        row = by_key[w,32,F(4,5)]
        d = row['display_9digits']
        upper_kl = display(row['information_upper_exact'],True)
        main.append(f"{params[w]} & {d['lower']} & {d['upper']} & {upper_kl}"+r'\\')
        main_rows.append({'world':w,'budget':32,'rho':'4/5',**d,'information_upper':upper_kl})
    main += [r'\hline',r'\end{tabular}',r'\end{table}']
    # Four interval columns, two lines per interval, keep all 48 entries legible.
    ec = [r'\subsection{All derived success intervals}',
        r'Table~\ref{tab:fullsuccessec} reports every interval $[I_L,\min(1,I_U+1/20,U_{\rm KL})]$ for the fixed procedure. The source optima are exactly $9649/19600$, $547/1225$, $989/2450$, and $3469/19600$, respectively, so both bounds refer to the same positive target $\rho H^*$. The sample order, public parameter domain, capacity three, chance requirement $0.9$, and fixed-sample error $1/20$ are identical in the two input analyses. The 12 nonempty-only calculations address a different event and are not included in this table.',
        r'The upper endpoint is $I_U+1/20$ in every entry. The lower endpoint is the original full coverage-and-attainment lower bound. These are deterministic probability bounds for ideal independent Gaussian responses, obtained without additional CDF evaluations, integration, or observations. They are neither empirical success-rate estimates nor simultaneous guarantees for choosing a sample size after seeing responses. Computing the complete recommendation law could refine these intervals and the other outcome probabilities; that calculation is not reported here.',
        r'\begin{table}[htbp]',r'\centering',r'\footnotesize',
        r'\caption{All 48 intervals for actual safe-quality success. Each entry lists the lower endpoint above the upper endpoint; endpoints are rounded outwards to nine decimal places. Parameters $1$--$4$ are $(-0.05,0.6)$, $(-0.05,1.4)$, $(0.2,0.6)$, and $(0.2,1.4)$, respectively.}',
        r'\label{tab:fullsuccessec}',r'\renewcommand{\arraystretch}{1.2}',r'\begin{tabular}{rrcccc}',r'\hline',
        r'Parameter & $N$ & $\rho=0.5$ & $\rho=0.8$ & $\rho=0.9$ & $\rho=1$\\',r'\hline']
    for w in range(4):
        for n in (12,24,32):
            cells=[]
            for rho in (F(1,2),F(4,5),F(9,10),F(1)):
                d=by_key[w,n,rho]['display_9digits']
                cells.append(r'\shortstack{$['+d['lower']+r',$\\$'+d['upper']+r']$}')
            ec.append(f'{w+1} & {n} & '+' & '.join(cells)+r'\\')
        if w<3: ec.append(r'\hline')
    ec += [r'\hline',r'\end{tabular}',r'\end{table}']
    out.mkdir()
    sources={
        'manuscript/full_success_enclosure_results_scientific_section.tex':'\n'.join(main)+'\n',
        'manuscript/full_success_enclosure_results_ec_section.tex':'\n'.join(ec)+'\n'}
    for p,text in sources.items():
        with (ROOT/p).open('x',encoding='utf-8') as f: f.write(text)
    evidence={'rows':48,'all_display_directions_verified':True,
        'main_table_rows':main_rows,'complete_ec_rows':[{k:r[k] for k in ('world','budget','rho','display_9digits')} for r in rows],
        'results_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scientific_source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
        'new_CDF_evaluations':0,'new_integrals':0,'new_simulation_calls':0}
    (out/'presentation_check.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'rows':48,'main_table_rows':4,'all_display_directions_verified':True}))


if __name__ == '__main__':
    run()
