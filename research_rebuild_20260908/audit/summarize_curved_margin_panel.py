"""Present every fixed curved-margin condition with directed decimal rounding."""
from pathlib import Path
from fractions import Fraction as F
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'outputs/curved_margin_fixed_panel'
OUT=ROOT/'outputs/curved_margin_panel_summary'
KAPPAS=('1/200','1/100','1/50','3/100','1/20')
RHOS=('1/2','4/5','9/10','1')
WORLDS=(('-0.05','0.6'),('-0.05','1.4'),('0.2','0.6'),('0.2','1.4'))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def down(value,places=8):
    value=F(value);scale=10**places
    integer=value.numerator*scale//value.denominator
    result=f'{integer//scale}.{integer%scale:0{places}d}'
    assert F(result)<=value<F(result)+F(1,scale)
    return result


def up(value,places=9):
    value=F(value);scale=10**places
    integer=-((-value.numerator*scale)//value.denominator)
    result=f'{integer//scale}.{integer%scale:0{places}d}'
    assert value<=F(result)<value+F(1,scale)
    return result


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run():
    if OUT.exists():
        raise FileExistsError('Use the already saved presentation or a separately reviewed revision')
    rows=read(STUDY/'results.json')
    assert len(rows)==240
    independent=read(ROOT/'reviews/curved_margin_panel_numeric_audit.json')
    assert independent['status']=='passed' and independent['results_sha256']==digest(STUDY/'results.json')
    quantiles=read(STUDY/'quantile_records.json')
    assert len(quantiles)==5
    for q in quantiles:
        assert q['completed_bisections']==40 and q['width_below_1e_12_proved']
        assert q['usable_for_positive_event'] and F(q['bracket_width_exact'])<F(1,10**12)
    evaluated=[r for r in rows if r['integral_evaluated']]
    for row in rows:
        assert row['r_status']=='proven_satisfied' and row['r_usable_for_positive_event']
        if row['integral_evaluated']:
            assert row['quality_status']=='proven_satisfied' and row['converged']
            lo,hi=map(F,row['curve_event_probability_interval'])
            assert 0<lo<=hi and hi-lo<=F(1,10**6)
            assert F(row['safe_success_lower_exact'])==lo
        else:
            assert row['quality_status']=='proven_not_satisfied'
            assert row['integral_id'] is None and F(row['safe_success_lower_exact'])==0
    maximum_ratio=max(F(r['curve_event_probability_interval'][1])/F(r['comparison']['old_full_event_probability_interval'][0]) for r in evaluated)
    assert maximum_ratio<F(1,2)
    comparison={'positive_rows':len(evaluated),'excluded_margin_quality_rows':240-len(evaluated),
                'strictly_less_than_half_of_corresponding_full_event_rows':len(evaluated),
                'max_curve_upper_divided_by_full_lower_exact':str(maximum_ratio),
                'max_ratio_upper_display':up(maximum_ratio),
                'all_curve_probabilities_lower_display':down(min(F(r['curve_event_probability_interval'][0]) for r in evaluated),9),
                'all_curve_probabilities_upper_display':up(max(F(r['curve_event_probability_interval'][1]) for r in evaluated)),
                'positive_rows_by_kappa':{k:sum(r['kappa']==k for r in evaluated) for k in KAPPAS},
                'scope':'Compares sufficient-event probabilities; does not upper-bound actual algorithm success.'}
    keyed={(r['world'],r['budget'],r['kappa'],r['rho']):r for r in rows}
    expected=[(w,n,k,r) for w in range(4) for n in (12,24,32) for k in KAPPAS for r in RHOS]
    assert list(keyed)==expected
    summary=[];presentation=[]
    for w in range(4):
        for n in (12,24,32):
            group=[keyed[w,n,k,r] for k in KAPPAS for r in RHOS]
            values=[F(r['safe_success_lower_exact']) for r in group if r['integral_id'] is not None]
            assert values and all(x>0 for x in values)
            summary.append({'world':w,'budget':n,'rows':20,'positive_rows':len(values),
                            'no_witness_rows':20-len(values),'positive_lower_min_exact':str(min(values)),
                            'positive_lower_max_exact':str(max(values)),
                            'minimum_display':down(min(values)),'maximum_display':down(max(values))})
            for rho in RHOS:
                for kappa in KAPPAS:
                    row=keyed[w,n,kappa,rho]
                    positive=row['integral_id'] is not None
                    lower=F(row['safe_success_lower_exact'])
                    assert positive == (lower>0)
                    presentation.append({'world':w,'budget':n,'rho':rho,'kappa':kappa,
                                         'integral_id':row['integral_id'],
                                         'safe_lower_exact':str(lower),
                                         'display':down(lower) if positive else '--',
                                         'meaning':'positive sufficient-event lower bound' if positive else 'no proven positive margin-quality witness; safe lower bound zero'})
    OUT.mkdir()
    save(OUT/'all_conditions_presentation.json',presentation)
    save(OUT/'group_summary.json',summary)
    save(OUT/'comparison_summary.json',comparison)
    main=[r'\subsection{Fixed finite-design evaluation of the margin condition}',
          r'\label{sec:curvedmarginresults}',
          r'We evaluated the curved condition on the same 32-design Gaussian model and original parameter domain, using the four analysis parameters from the preceding comparison. The sample sizes are $N\in\{12,24,32\}$, the probability margins are $\kappa\in\{0.005,0.01,0.02,0.03,0.05\}$, and the relative hypervolume targets are $\rho\in\{0.5,0.8,0.9,1\}$. All 240 combinations are retained. The sampling order minimizes public relative variance first, with design indices resolving ties; no additional simulation observations are generated.',
          r'For each margin, 40 rational bisections of the common interval $[z_+,2]$ give a conservative normal quantile, using CDF enclosures computed with 80 decimal digits. All five resulting brackets have width below $10^{-12}$. Every public scale threshold is considered to determine a qualifying combination. The resulting event integrals use absolute enclosure width at most $10^{-6}$, including any tail contribution. Table~\ref{tab:curvedgroups} reports the complete collection through counts and ranges; the electronic companion lists every condition.',
          r'\begin{table}[htbp]\centering\small',
          r'\caption{Curved margin conditions for each analysis parameter and budget. Each row contains all 20 combinations of probability margin and relative quality. The range is that of the displayed conservative lower bounds, without selecting a preferred margin. Decimal lower bounds are rounded down.}\label{tab:curvedgroups}',
          r'\begin{tabular}{ccrrc}\hline',
          r'$(\theta,v)$ & $N$ & Positive & No witness & Range of positive lower bounds\\\hline']
    for row in summary:
        w=row['world'];theta,v=WORLDS[w]
        main.append(f'$({theta},{v})$ & {row["budget"]} & {row["positive_rows"]} & {row["no_witness_rows"]} & $[{row["minimum_display"]},{row["maximum_display"]}]$'+r'\\')
    main += [r'\hline\end{tabular}\end{table}',
             f'Of the 240 conditions, {len(evaluated)} provide positive lower bounds and {240-len(evaluated)} exclude the required margin-quality witness. The positive conditions use 126 distinct event integrals, with 21 repeated references to identical events. Every evaluated curved-event upper endpoint is below the corresponding full coverage-and-attainment lower endpoint. More strongly, the largest ratio of these endpoints is at most ${comparison["max_ratio_upper_display"]}<1/2$. Thus each of the 147 curved-event probabilities is strictly less than half of its corresponding full-event probability. This quantifies the conservatism of imposing a common probability margin and minimum scale on a qualifying combination.',
             r'An absent witness excludes the stated margin-quality condition; it does not establish failure of the recommendation rule. These analytical conditions share source parameters, nested design sets, and sometimes the same event integral, so they are not independent performance trials. The recommendation algorithm remains unchanged. The previously evaluated full coverage-and-attainment event contains each qualified curved event, while the Gaussian information bound continues to limit the applicable algorithm class. Thus enlargement relative to a qualifying rectangle must be distinguished from improvement over the full-event lower bound or improvement in actual optimization performance.']
    ec=[r'\section{Complete curved-margin results}',r'\label{ec:curvedmarginresults}',
        r'All tables use the original public domain, capacity three, chance probability $0.9$, and reference point $(1,1)$. The analysis parameters indexed by $w=0,1,2,3$ are respectively $(-0.05,0.6)$, $(-0.05,1.4)$, $(0.2,0.6)$, and $(0.2,1.4)$. Entries are lower bounds on safe attainment of the indicated relative hypervolume, rounded down to eight decimal places. A dash means that no positive margin-quality witness exists; the corresponding conservative success lower bound is zero and no event integral is evaluated. It does not denote an observed optimization failure. The margins define sufficient conditions for the same $0.9$ chance constraint.']
    displayed={(p['world'],p['budget'],p['kappa'],p['rho']):p['display'] for p in presentation}
    for n in (12,24,32):
        ec += [r'\begin{table}[htbp]\centering\footnotesize',
               f'\\caption{{All 80 curved-margin conditions at $N={n}$. The five columns correspond to the fixed probability margins.}}',
               r'\begin{tabular}{crrrrrr}\hline',
               r'$w$ & $\rho$ & $0.005$ & $0.01$ & $0.02$ & $0.03$ & $0.05$\\\hline']
        for w in range(4):
            for rho in RHOS:
                vals=[displayed[w,n,k,rho] for k in KAPPAS]
                rho_display={'1/2':'0.5','4/5':'0.8','9/10':'0.9','1':'1'}[rho]
                ec.append(f'{w} & {rho_display} & '+' & '.join(vals)+r'\\')
            if w<3:ec.append(r'\hline')
        ec += [r'\hline\end{tabular}\end{table}']
    ec += [r'\clearpage']
    main_path=ROOT/'manuscript/curved_margin_panel_scientific_section.tex'
    ec_path=ROOT/'manuscript/curved_margin_panel_ec_section.tex'
    for path,lines in ((main_path,main),(ec_path,ec)):
        if path.exists():
            raise FileExistsError(path)
        path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    save(OUT/'presentation_check.json',{'status':'PASS','conditions':240,'group_summaries':12,
         'directed_decimal_places':8,'new_integrals_computed':0,'new_simulation_calls':0,
         'source_results_sha256':digest(STUDY/'results.json'),
         'all_condition_displays_exactly_checked':True,
         'scientific_source_sha256':{p.relative_to(ROOT).as_posix():digest(p) for p in (main_path,ec_path)}})
    print(json.dumps({'condition_entries':240,'group_summaries':12,'new_integrals_computed':0}))


if __name__=='__main__':
    run()
