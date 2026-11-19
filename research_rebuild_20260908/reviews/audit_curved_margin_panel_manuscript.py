"""Independently check every new scientific display against saved exact results."""
from datetime import datetime, timezone
from fractions import Fraction as F
import json
from pathlib import Path
import re

from audit_curved_margin_panel import ROOT, BUDGETS, KAPPAS, RHOS, WORLDS, read, sha, write_new


def decimal(value,places,up=False):
    value=F(value)
    scale=10**places
    numerator=value.numerator*scale
    integer=-((-numerator)//value.denominator) if up else numerator//value.denominator
    answer=f'{integer//scale}.{integer%scale:0{places}d}'
    if up:
        assert value<=F(answer)<value+F(1,scale)
    else:
        assert F(answer)<=value<F(answer)+F(1,scale)
    return answer


def main():
    study=ROOT/'outputs/curved_margin_fixed_panel'
    shown=ROOT/'outputs/curved_margin_panel_summary'
    rows=read(study/'results.json')
    expected={(w,n,k,r) for w in range(4) for n in BUDGETS for k in KAPPAS for r in RHOS}
    keyed={(r['world'],r['budget'],F(r['kappa']),F(r['rho'])):r for r in rows}
    assert len(rows)==len(keyed)==240 and set(keyed)==expected
    positive=[r for r in rows if r['integral_evaluated']]
    negative=[r for r in rows if not r['integral_evaluated']]
    assert len(positive)==147 and len(negative)==93
    assert len({r['integral_id'] for r in positive})==126 and sum(r['integral_reused'] for r in rows)==21
    for r in positive:
        lo,hi=map(F,r['curve_event_probability_interval'])
        assert 0<lo<=hi<=1 and hi-lo<=F(1,10**6)
        assert r['converged'] and lo==F(r['safe_success_lower_exact'])
    for r in negative:
        assert r['quality_status']=='proven_not_satisfied'
        assert F(r['geometry']['H_margin_U'])<F(r['rho'])*F(r['geometry']['H_base_L'])
        assert r['integral_id'] is None and F(r['safe_success_lower_exact'])==0
    for q in read(study/'quantile_records.json'):
        assert q['completed_bisections']==40 and q['initial_bracket_proven']
        assert q['width_below_1e_12_proved'] and F(q['bracket_width_exact'])<F(1,10**12)
        assert q['usable_for_positive_event'] and q['r_status']=='proven_satisfied'
    display=read(shown/'all_conditions_presentation.json')
    display_map={(r['world'],r['budget'],F(r['kappa']),F(r['rho'])):r for r in display}
    assert len(display)==len(display_map)==240 and set(display_map)==expected
    for key,row in keyed.items():
        p=display_map[key]
        assert p['integral_id']==row['integral_id'] and F(p['safe_lower_exact'])==F(row['safe_success_lower_exact'])
        expected_display=decimal(row['safe_success_lower_exact'],8) if row['integral_evaluated'] else '--'
        assert p['display']==expected_display
    groups=read(shown/'group_summary.json')
    assert len(groups)==12
    for row,(w,n) in zip(groups,[(w,n) for w in range(4) for n in BUDGETS]):
        assert row['world']==w and row['budget']==n and row['rows']==20
        values=[F(r['safe_success_lower_exact']) for r in positive if r['world']==w and r['budget']==n]
        assert row['positive_rows']==len(values) and row['no_witness_rows']==20-len(values)
        assert F(row['positive_lower_min_exact'])==min(values) and F(row['positive_lower_max_exact'])==max(values)
        assert row['minimum_display']==decimal(min(values),8) and row['maximum_display']==decimal(max(values),8)
    main_path=ROOT/'manuscript/curved_margin_panel_scientific_section.tex'
    ec_path=ROOT/'manuscript/curved_margin_panel_ec_section.tex'
    text=main_path.read_text(encoding='utf-8')
    ec=ec_path.read_text(encoding='utf-8')
    main_table=re.findall(r'^\$\(([^,]+),([^\)]+)\)\$ & (\d+) & (\d+) & (\d+) & \$\[([\d.]+),([\d.]+)\]\$\\\\$',text,re.M)
    assert len(main_table)==12
    for found,group in zip(main_table,groups):
        theta,variance,n,p,m,lo,hi=found
        assert (F(theta),F(variance))==WORLDS[group['world']]
        assert int(n)==group['budget'] and int(p)==group['positive_rows'] and int(m)==group['no_witness_rows']
        assert (lo,hi)==(group['minimum_display'],group['maximum_display'])
    ec_count=0
    tables=ec.split('\\begin{table}')[1:]
    assert len(tables)==3
    for n,table in zip(BUDGETS,tables):
        assert f'All 80 curved-margin conditions at $N={n}$' in table
        lines=re.findall(r'^(\d) & ([\d.]+) & (.+?)\\\\$',table,re.M)
        assert len(lines)==16
        for (w_text,rho_text,values),(w,rho) in zip(lines,[(w,r) for w in range(4) for r in RHOS]):
            assert int(w_text)==w and F(rho_text)==rho
            cells=values.split(' & ')
            assert len(cells)==5
            for kappa,value in zip(KAPPAS,cells):
                assert value==display_map[w,n,kappa,rho]['display']
                ec_count+=1
    assert ec_count==240
    comparison=read(shown/'comparison_summary.json')
    ratios=[]
    for row in positive:
        curve_hi=F(row['curve_event_probability_interval'][1])
        full_lo=F(row['comparison']['old_full_event_probability_interval'][0])
        assert full_lo>0 and curve_hi<full_lo
        ratios.append(curve_hi/full_lo)
    maximum=max(ratios)
    assert maximum==F(comparison['max_curve_upper_divided_by_full_lower_exact'])
    assert comparison['max_ratio_upper_display']==decimal(maximum,9,True)=='0.491892293'
    assert maximum<=F('0.491892293')<F(1,2)
    assert comparison['positive_rows']==comparison['strictly_less_than_half_of_corresponding_full_event_rows']==147
    assert comparison['excluded_margin_quality_rows']==93
    assert comparison['all_curve_probabilities_lower_display']==decimal(min(F(r['curve_event_probability_interval'][0]) for r in positive),9)
    assert comparison['all_curve_probabilities_upper_display']==decimal(max(F(r['curve_event_probability_interval'][1]) for r in positive),9,True)
    assert comparison['positive_rows_by_kappa']=={str(k):sum(F(r['kappa'])==k for r in positive) for k in KAPPAS}
    assert '0.491892293<1/2' in text and '126 distinct event integrals' in text
    assert '21 repeated references' in text and '147 provide positive lower bounds and 93' in text
    assert 'range is that of the displayed conservative lower bounds' in text
    assert 'not independent performance trials' in text
    assert 'does not establish failure of the recommendation rule' in text
    assert 'does not denote an observed optimization failure' in ec
    banned=re.compile(r'\b(pipeline|approval|fingerprint|qualification stage|version gate|audit trail)\b',re.I)
    assert not banned.search(text+ec)
    main_core=ROOT/'manuscript/main_scientific_core.tex'
    ec_core=ROOT/'manuscript/electronic_companion_scientific_core.tex'
    assert '\\input{curved_margin_panel_scientific_section}' in main_core.read_text(encoding='utf-8')
    assert '\\input{curved_margin_panel_ec_section}' in ec_core.read_text(encoding='utf-8')
    sources=(main_path,ec_path,main_core,ec_core)
    return {'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in sources},
            'results_sha256':sha(study/'results.json'),
            'presentation_source_sha256':sha(ROOT/'audit/summarize_curved_margin_panel.py'),
            'audit_source_sha256':sha(Path(__file__)),
            'exact_display_checks':{'electronic_companion_cells':240,'main_group_rows':12,'positive_rows':147,
                                   'excluded_margin_quality_rows':93,'unique_integrals':126,'reused_rows':21},
            'maximum_curve_upper_over_full_lower_exact':str(maximum),
            'reliable_ratio_upper_display':'0.491892293','ratio_strictly_below_one_half':True,
            'decimal_directions':{'positive_lower_bounds':'floor to 8 places','group_range':'range of those displayed conservative lower bounds',
                                  'ratio_upper':'ceil to 9 places'},
            'scientific_scope':['Same four source parameters, nested budgets, fixed five margins and four quality requirements.',
                                'Every omitted integral corresponds to a proved failure of the margin-quality condition, not an observed algorithm failure.',
                                'The ratio compares sufficient-event probabilities only; it is not an actual optimization-success ratio.',
                                'No new responses or independent confirmation samples; repeated integral references are explicitly counted.',
                                'All 240 entries and the 93 negative conditions are retained.'],
            'visual_inspection_scope':'This audit checks source text and every numeric display; final PDF rendering and visual inspection are recorded separately by the root agent.',
            'new_integrals_computed':0,'new_simulation_calls':0}


if __name__=='__main__':
    output=ROOT/'reviews/curved_margin_panel_manuscript_check.json'
    if output.exists():
        raise FileExistsError(output)
    report=main()
    write_new(output,report)
    print(json.dumps({'status':report['status'],'exact_display_checks':report['exact_display_checks']},ensure_ascii=False))
