"""Independent saved-result/report audit; no inference, raw data, or RNG.

Do not run until the complete 576-result study, its full independent audit,
and the report have all been saved. Imports no producer or formatter module.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
VIEWS=(('existing_fixed_order',960),('greedy_information_order',960),('full_domain',3125))
RHOS=('1/2','4/5','9/10','1')
CP_KEY='pointwise_95_clopper_pearson_interval'
LABELS={'existing_fixed_order':'原固定序列960','greedy_information_order':'信息贪心序列960','full_domain':'全域3125'}
ENGLISH={'existing_fixed_order':'Fixed order, N=960','greedy_information_order':'Information-based order, N=960',
         'full_domain':'Full domain, N=3125'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('All files must remain in the research directory')
    return path


def bound(directory,relative):
    directory=local(directory);path=local(directory/relative)
    if not path.is_relative_to(directory):
        raise ValueError('Artifact path escaped its declared directory')
    return path


def close(actual,expected,*,abs_tol=3e-13,rel_tol=2e-11):
    assert math.isfinite(float(actual)) and math.isfinite(float(expected))
    assert math.isclose(float(actual),float(expected),abs_tol=abs_tol,rel_tol=rel_tol),(actual,expected)


def number(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def exact_p(b,c):
    assert type(b) is int and type(c) is int and b>=0 and c>=0
    n=b+c
    if n==0 or 2*min(b,c)==n:
        return F(1)
    k=min(b,c)
    return F(sum(math.comb(n,j) for j in range(n+1) if j<=k or j>=n-k),2**n)


def exact_holm(values):
    ordered=sorted(range(len(values)),key=lambda i:(values[i],i))
    return [min(F(1),max((len(values)-j)*values[ordered[j]]
                         for j in range(ordered.index(i)+1))) for i in range(len(values))]


@lru_cache(None)
def binomial_endpoint(k,side,tail=F(1,40)):
    """Independent CP endpoint by binomial-tail bisection, not scipy beta.ppf.

    90-digit numeric cross-check; not a second directed-rounding certificate.
    """
    assert type(k) is int and 0<=k<=64 and side in ('lower','upper')
    if side=='lower' and k==0:return mp.mpf(0)
    if side=='upper' and k==64:return mp.mpf(1)
    with mp.workdps(90):
        target=number(tail);left=mp.mpf(0);right=mp.mpf(1)
        indices=range(k,65) if side=='lower' else range(k+1)
        coefficients=[(j,math.comb(64,j)) for j in indices]
        for _ in range(155):
            p=(left+right)/2
            probability=mp.fsum(coef*p**j*(1-p)**(64-j) for j,coef in coefficients)
            if (probability<target)==(side=='lower'):left=p
            else:right=p
        return +(left+right)/2


def check_binomial(record,count):
    assert record['count']==count and record['replications']==64
    close(record['proportion'],F(count,64),abs_tol=1e-16,rel_tol=0)
    interval=record[CP_KEY]
    assert len(interval)==2 and 0<=interval[0]<=interval[1]<=1
    for side,value in zip(('lower','upper'),interval):
        close(value,binomial_endpoint(count,side),abs_tol=2e-14,rel_tol=0)


def check_moments(record,values):
    values=tuple(F(v) for v in values)
    assert len(values)==64
    mean=sum(values,F(0))/64
    variance=sum(((x-mean)**2 for x in values),F(0))/63
    with mp.workdps(90):sd=mp.sqrt(number(variance));se=sd/8
    expected={'mean':mean,'sample_standard_deviation':sd,
              'pointwise_monte_carlo_standard_error':se,'minimum':min(values),'maximum':max(values)}
    for key,value in expected.items():close(record[key],value)


def index_results(rows):
    expected={(w,r,m,n) for w in range(3) for r in range(64) for m,n in VIEWS}
    index={};references={}
    for row in rows:
        key=row['world_index'],row['replication'],row['method'],row['budget']
        assert all(type(row[x]) is int for x in ('world_index','replication','budget'))
        assert key in expected and key not in index
        assert all(type(row[x]) is bool for x in ('empty','unsafe','empty_parameter_intersection','numerical_abstention'))
        assert type(row['accepted_count']) is int and 0<=row['accepted_count']<=3125
        hv,loss,ratio=(F(row[x]) for x in ('feasible_hypervolume_exact','feasible_hypervolume_loss_exact','relative_hypervolume_exact'))
        assert hv>=0 and loss>=0 and hv+loss>0 and ratio==hv/(hv+loss)
        assert not row['empty'] or (not row['unsafe'] and hv==0)
        assert not (row['empty_parameter_intersection'] or row['numerical_abstention']) or (
            row['empty'] and row['accepted_count']==0)
        assert set(row['safe_quality_success'])==set(RHOS)
        for rho in RHOS:
            assert type(row['safe_quality_success'][rho]) is bool
            assert row['safe_quality_success'][rho]==(not row['empty'] and not row['unsafe'] and ratio>=F(rho))
        if key[0] in references:assert references[key[0]]==hv+loss
        references[key[0]]=hv+loss
        index[key]=row
    assert len(rows)==len(index)==576 and set(index)==expected
    assert references=={0:F(5367,10000),1:F(16749,40000),2:F(11041,32000)}
    return index


def check_summary(summary,rows):
    index=index_results(rows)
    cells={(c['world_index'],c['method'],c['budget']):c for c in summary['cells']}
    assert len(cells)==len(summary['cells'])==9
    assert set(cells)=={(w,m,n) for w in range(3) for m,n in VIEWS}
    cp_entries=0
    for (w,m,n),cell in cells.items():
        selected=[index[w,r,m,n] for r in range(64)]
        assert cell['replications']==64
        for flag in ('empty','unsafe'):
            check_binomial(cell[flag],sum(x[flag] for x in selected));cp_entries+=1
        unsafe=sum(x['unsafe'] for x in selected)
        close(cell['unsafe']['pointwise_one_sided_95_upper'],
              binomial_endpoint(unsafe,'upper',F(1,20)),abs_tol=2e-14,rel_tol=0)
        assert set(cell['success'])==set(RHOS)
        for rho in RHOS:
            check_binomial(cell['success'][rho],sum(x['safe_quality_success'][rho] for x in selected));cp_entries+=1
        assert cell['safe_nonempty_count']==sum(not x['empty'] and not x['unsafe'] for x in selected)
        for flag in ('empty_parameter_intersection','numerical_abstention'):
            assert cell[flag+'_count']==sum(x[flag] for x in selected)
        assert cell['ambiguous_numeric_designs_abstained']==sum(x['ambiguous_numeric_designs_abstained'] for x in selected)
        for field in ('feasible_hypervolume','relative_hypervolume','feasible_hypervolume_loss'):
            values=[F(x[field+'_exact']) for x in selected]
            assert F(cell['mean_'+field+'_exact'])==sum(values,F(0))/64
            close(cell['mean_'+field],sum(values,F(0))/64)
            check_moments(cell[field+'_statistics'],values)
        close(cell['mean_accepted_count'],F(sum(x['accepted_count'] for x in selected),64))
        close(cell['mean_inference_seconds'],math.fsum(x['inference_seconds'] for x in selected)/64)
        for field in ('nonconverged_design_count','missing_finite_lower_count','reliable_point_evaluations','complete_risk_grid_design_count'):
            assert cell[field+'_total']==sum(x[field] for x in selected)
    pairs={(p['world_index'],p['prefix_method'],p['rho']):p for p in summary['budget_pairs']}
    assert len(pairs)==len(summary['budget_pairs'])==24
    assert set(pairs)=={(w,m,rho) for w in range(3) for m,_ in VIEWS[:2] for rho in RHOS}
    for (w,m,rho),pair in pairs.items():
        a=[index[w,r,m,960] for r in range(64)];b=[index[w,r,'full_domain',3125] for r in range(64)]
        counts=Counter((x['safe_quality_success'][rho],y['safe_quality_success'][rho]) for x,y in zip(a,b))
        assert [pair[k] for k in ('full_only_success','prefix_only_success','both_success','both_failure')]==[
            counts[False,True],counts[True,False],counts[True,True],counts[False,False]]
        delta=F(counts[False,True]-counts[True,False],64)
        assert F(pair['paired_difference_exact'])==delta
        close(pair['paired_difference'],delta)
        assert pair['replications']==64 and pair['prefix_budget']==960 and pair['full_budget']==3125
        assert pair['comparison_role']==('primary' if rho=='9/10' else 'prespecified_secondary_no_new_hypothesis_test')
        for field in ('feasible_hypervolume','relative_hypervolume'):
            diffs=[F(y[field+'_exact'])-F(x[field+'_exact']) for x,y in zip(a,b)]
            assert F(pair['paired_'+field+'_difference_exact'])==sum(diffs,F(0))/64
            check_moments(pair['paired_'+field+'_difference_statistics'],diffs)
            assert [pair[field+'_'+x+'_count'] for x in ('worsened','equal','improved')]==[
                sum(x<0 for x in diffs),sum(x==0 for x in diffs),sum(x>0 for x in diffs)]
    keys=[(w,m) for w in range(3) for m,_ in VIEWS[:2]]
    values=[exact_p(pairs[w,m,'9/10']['full_only_success'],pairs[w,m,'9/10']['prefix_only_success']) for w,m in keys]
    adjusted=exact_holm(values)
    tests={(t['world_index'],t['prefix_method']):t for t in summary['primary_tests']}
    assert len(tests)==len(summary['primary_tests'])==6 and set(tests)==set(keys)
    sorted_indices=sorted(range(6),key=lambda i:(values[i],i))
    for i,key in enumerate(keys):
        test=tests[key];pair=pairs[*key,'9/10']
        for field in ('rho','prefix_budget','full_budget','full_only_success','prefix_only_success'):
            assert test[field]==pair[field]
        assert F(test['p_exact'])==values[i] and F(test['adjusted_p_exact'])==adjusted[i]
        assert type(test['reject']) is bool and test['reject']==(adjusted[i]<=F(1,20))
        assert test['sorted_rank']==sorted_indices.index(i)+1
    assert summary['primary_analysis']=={'rho':'9/10','test':'two-sided exact conditional McNemar',
        'family_size':6,'multiplicity':'Holm','family_error_exact':'1/20',
        'secondary_rhos':['1/2','4/5','1'],'zero_discordance_p_exact':'1'}
    return {'cells':9,'two_sided_pointwise_CP_intervals':cp_entries,'one_sided_unsafe_endpoints':9,
            'paired_quality_conditions':24,'exact_primary_tests_and_Holm':6,
            'primary_p_exact':[str(p) for p in values],'adjusted_p_exact':[str(p) for p in adjusted]}


def record_numbers(source,rows,report):
    """Aggregate saved arrays and stream-check the saved exceptional rows."""
    groups={(w,m,n):Counter() for w in range(3) for m,n in VIEWS}
    hashes={};maximum_gap=None;maximum_saved=None;records=[];absent=[];unsafe=[]
    totals=Counter();anomaly_count=0
    anomaly_handle=(report/'nonconverged_designs.jsonl').open(encoding='utf-8')
    for row in sorted(rows,key=lambda r:(r['world_index'],r['replication'],r['budget'],r['method'])):
        shard=bound(source,row['world_directory'])
        path=bound(shard,row['recommendation_path'])
        digest=sha(path);assert digest==row['recommendation_sha256']
        relative=path.relative_to(source).as_posix()
        assert relative not in hashes;hashes[relative]=digest
        rec=read(path)
        identity={k:row[k] for k in ('world_index','replication','method','budget')}
        for key in ('world_index','replication','method','budget'):
            assert rec[key]==row[key]
        u,l=rec['upper_risk_grid'],rec['lower_risk_grid']
        assert len(u)==len(l)==row['complete_risk_grid_design_count']
        assert len(u) in (0,3125)
        quantum=F(rec['risk_quantum_exact']);assert quantum==F(1,10**12)
        assert F(rec['optimization_tolerance_exact'])==F(1,10**8)
        assert rec['max_evaluations_per_design']==12
        for field in ('per_design_gap_grid','optimization_converged','evaluations_per_design','tangent_counts_per_design'):
            assert len(rec[field])==len(u)
        accepted=set(rec['accepted_keys']);recommended=set(rec['recommended_keys'])
        assert accepted=={key for key,value in enumerate(u) if value<=0} and recommended<=accepted
        assert len(accepted)==row['accepted_count']
        assert rec['numerical_abstention']==row['numerical_abstention']
        assert rec['empty_parameter_intersection']==row['empty_parameter_intersection']
        counts=Counter(actual_grid_entries=len(u),absent_grid_entries=3125-len(u),
            reliable_point_evaluations=sum(rec['evaluations_per_design']),tangent_count=sum(rec['tangent_counts_per_design']),
            whole_record_numerical_abstentions=int(rec['numerical_abstention']),
            empty_parameter_intersections=int(rec['empty_parameter_intersection']))
        if not u:
            assert rec['numerical_abstention'] or rec['empty_parameter_intersection']
            absent.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
                                   'status':rec['status'],'absent_grid_entries':3125})
        if row['unsafe']:
            unsafe.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
                'recommended_keys':rec['recommended_keys'],'nonconverged_design_count':rec['nonconverged_design_count'],
                'missing_finite_lower_count':rec['missing_finite_lower_count']})
        for key,(upper,lower,gap,done,evaluated,tangents) in enumerate(zip(u,l,rec['per_design_gap_grid'],
                rec['optimization_converged'],rec['evaluations_per_design'],rec['tangent_counts_per_design'])):
            assert type(upper) is int and type(done) is bool
            assert type(evaluated) is int and 1<=evaluated<=12
            assert type(tangents) is int and 0<=tangents<=evaluated
            if lower is None:
                assert gap is None and not done
                counts['missing_finite_lower_entries']+=1;sign='missing_lower'
            else:
                assert type(lower) is int and lower<=upper and gap==upper-lower
                width=F(gap)*quantum
                maximum_gap=width if maximum_gap is None else max(width,maximum_gap)
                counts['finite_lower_entries']+=1
                sign='upper_nonpositive' if upper<=0 else ('lower_positive' if lower>0 else 'crosses_zero')
                if done:assert width<=F(1,10**8)+2*quantum
            counts['all_'+sign]+=1
            if not done:
                counts['nonconverged_designs']+=1;counts['nonconverged_'+sign]+=1
                counts['nonconverged_accepted']+=int(key in accepted)
                counts['nonconverged_recommended']+=int(key in recommended)
                anomaly=identity|{'design_key':key,'recommendation_path':relative,'recommendation_sha256':digest,
                    'lower_grid':lower,'upper_grid':upper,'risk_quantum_exact':str(quantum),
                    'lower_exact':None if lower is None else str(lower*quantum),'upper_exact':str(upper*quantum),
                    'quantized_gap_exact':None if lower is None else str((upper-lower)*quantum),
                    'sign_status':sign,'accepted':key in accepted,'recommended':key in recommended,
                    'point_evaluations':evaluated,'tangent_count':tangents}
                line=anomaly_handle.readline();assert line.endswith('\n') and json.loads(line)==anomaly
                anomaly_count+=1
        assert counts['nonconverged_designs']==rec['nonconverged_design_count']==row['nonconverged_design_count']
        assert counts['missing_finite_lower_entries']==rec['missing_finite_lower_count']==row['missing_finite_lower_count']
        assert sum(rec['evaluations_per_design'])==row['reliable_point_evaluations']
        if rec['max_unrounded_gap_exact'] is not None:
            value=F(rec['max_unrounded_gap_exact']);assert value>=0
            maximum_saved=value if maximum_saved is None else max(value,maximum_saved)
        totals.update(counts);groups[row['world_index'],row['method'],row['budget']].update(counts)
        records.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
            'status':rec['status'],'counts':dict(counts),'inference_seconds':rec['inference_seconds'],
            'maximum_saved_unrounded_gap_exact':rec['max_unrounded_gap_exact']})
    assert anomaly_handle.readline()=='';anomaly_handle.close()
    assert len(hashes)==len(records)==576
    expected={'maximum_possible_risk_entries':1800000,'recommendations_checked':576,'counts':dict(totals),
        'maximum_finite_quantized_gap_exact':None if maximum_gap is None else str(maximum_gap),
        'maximum_reported_unrounded_gap_exact':None if maximum_saved is None else str(maximum_saved),
        'absent_grid_records':absent,'unsafe_recommendations':unsafe,'nonconverged_rows_saved':anomaly_count,
        'cells':[{'world_index':w,'method':m,'budget':n,'counts':dict(groups[w,m,n])} for w in range(3) for m,n in VIEWS],
        'records':records}
    presented=read(report/'numerical_status.json')
    assert set(presented)==set(expected)|{'scope'}
    for field,value in expected.items():assert presented[field]==value,field
    assert read(report/'recommendation_hashes.json')==hashes
    return {'recommendation_records_read':576,'saved_array_aggregate':expected,
            'source_recommendation_hashes':hashes,'anomaly_rows_stream_checked':anomaly_count}


def check_costs(source,summary,rows):
    expected={'new_scalar_responses':600000,'new_statistics_updates':968640,'view_response_reads':968640,
        'unique_method_key_reads':968640,'repeated_budget_view_reads':0,'new_recommendations':576,
        'new_independent_confirmation_samples':0}
    for key,value in expected.items():assert summary[key]==value
    worlds=[];seen=set()
    for w in range(3):
        world=read(source/'worlds'/f'world{w}'/'summary.json');worlds.append(world)
        assert world['world_index']==w and world['replications_completed']==64
        assert world['new_scalar_responses']==200000 and world['new_recommendations']==192
        assert len(world['pair_counts'])==64
        for pair in world['pair_counts']:
            key=pair['world_index'],pair['replication'];assert key not in seen and key[0]==w
            seen.add(key)
            for field,value in {'scalar_calls_attempted':3125,'scalar_draws_completed':3125,
                'new_scalar_responses':3125,'prefix_views_created':3,'view_response_reads':5045,
                'unique_method_key_reads':5045,'repeated_budget_view_reads':0,
                'distinct_cached_keys_returned':3125,'new_statistics_updates':5045,'new_recommendations':3}.items():
                assert pair[field]==value
            assert pair['failed'] is False and pair['failed_key'] is None
    assert seen=={(w,r) for w in range(3) for r in range(64)}
    assert summary['world_body_seconds']==[w['body_seconds'] for w in worlds]
    span=F(max(w['finished_timestamp_ns'] for w in worlds)-min(w['started_timestamp_ns'] for w in worlds),10**9)
    close(summary['observed_execution_span_seconds'],span)
    close(summary['inference_seconds_sum'],math.fsum(r['inference_seconds'] for r in rows))
    return expected|{'paired_noise_identities':192,'world_view_count':9,'view_members_per_identity':5045,
        'execution_span_from_timestamps_exact':str(span)}


def decimal_outward(value,digits,side):
    value=F(value);scale=10**digits
    units=value.numerator*scale//value.denominator if side=='lower' else -(-value.numerator*scale//value.denominator)
    sign='-' if units<0 else '';units=abs(units)
    return f'{sign}{units//scale}.{units%scale:0{digits}d}'


def nearest(value,digits=6):
    value=F(value);scale=10**digits
    unsigned=(2*abs(value.numerator)*scale+value.denominator)//(2*value.denominator)
    sign='-' if value<0 and unsigned else ''
    return f'{sign}{unsigned//scale}.{unsigned%scale:0{digits}d}'


def cp_display(record):
    lo,hi=record[CP_KEY]
    return '['+decimal_outward(lo,6,'lower')+', '+decimal_outward(hi,6,'upper')+']'


def check_presentation(source,report,summary,numeric,audit_path):
    completion=read(report/'completion.json');provenance=read(report/'provenance.json')
    assert completion['status']==provenance['status']=='complete_read_only_presentation'
    assert not (report/'failure.json').exists()
    for name,digest in completion['files'].items():assert sha(bound(report,name))==digest,name
    expected_files={'REPORT.md','checked_summary.json','figure_data.json','numerical_status.json',
        'recommendation_hashes.json','nonconverged_designs.jsonl','safe_quality_by_view.png','safe_quality_by_view.svg',
        'summary_source.py','independent_audit.json','provenance.json'}
    assert set(completion['files'])==expected_files
    assert provenance['source_directory']==source.relative_to(ROOT).as_posix()
    for name,digest in provenance['source_hashes'].items():assert sha(bound(source,name))==digest,name
    assert set(provenance['source_hashes'])=={'complete.json','ready.json','protocol.json','results.json','summary.json','calibration.json'}
    assert provenance['independent_audit_sha256']==sha(audit_path)==sha(report/'independent_audit.json')
    assert bound(ROOT,provenance['independent_audit_path'])==audit_path
    formatter=ROOT/'audit/summarize_full_domain_budget.py'
    assert provenance['summary_source_sha256']==sha(formatter)==sha(report/'summary_source.py')
    assert provenance['recommendation_hash_manifest_sha256']==sha(report/'recommendation_hashes.json')
    assert provenance['recommendations_read']==576
    for field in ('raw_response_values_read','new_simulator_calls','new_calibration_evaluations','new_inference_calls','new_recommendations'):
        assert provenance[field]==0
    for field in ('new_simulator_calls','new_inference_calls'):assert completion[field]==0
    assert completion['results_sha256']==sha(source/'results.json')
    assert completion['summary_sha256']==sha(source/'summary.json')
    assert read(report/'checked_summary.json')==summary
    figures=read(report/'figure_data.json')
    assert figures['figure_stem']=='safe_quality_by_view' and figures['world_indices']==[0,1,2]
    assert figures['rho_order']==list(RHOS)
    assert figures['views']==[{'method':m,'budget':n,'label':ENGLISH[m]} for m,n in VIEWS]
    cells={(c['world_index'],c['method'],c['budget']):c for c in summary['cells']}
    series={(x['world_index'],x['method'],x['budget']):x for x in figures['series']}
    assert len(series)==len(figures['series'])==9 and set(series)==set(cells)
    plot_values=[]
    for key,cell in cells.items():
        assert series[key]=={'world_index':key[0],'method':key[1],'budget':key[2],
            'success':[{'rho':rho,**cell['success'][rho]} for rho in RHOS]}
        for rho in RHOS:
            entry=cell['success'][rho];y=F(entry['count'],64)
            lo,hi=entry[CP_KEY];assert F(lo)<=y<=F(hi)
            plot_values.append({'world_index':key[0],'method':key[1],'budget':key[2],'rho':rho,
                'proportion_exact':str(y),'proportion_binary64_hex':float(y).hex(),
                'saved_CP_endpoint_binary64_hex':[lo.hex(),hi.hex()],
                'lower_error_binary64_hex':(float(y)-lo).hex(),'upper_error_binary64_hex':(hi-float(y)).hex()})
    assert len(plot_values)==36
    text=(report/'REPORT.md').read_text(encoding='utf-8')
    expected_rows=[]
    for t in summary['primary_tests']:
        direction='全域显著提高' if t['reject'] and t['full_only_success']>t['prefix_only_success'] else (
            '全域显著降低' if t['reject'] else '未拒绝相等')
        expected_rows.append(f"| {t['world_index']+1} | {LABELS[t['prefix_method']]} | {t['full_only_success']} | "
            f"{t['prefix_only_success']} | {decimal_outward(t['p_exact'],6,'upper')} | "
            f"{decimal_outward(t['adjusted_p_exact'],6,'upper')} | {direction} |")
    for cell in summary['cells']:
        for rho in RHOS:
            v=cell['success'][rho]
            expected_rows.append(f"| {cell['world_index']+1} | {LABELS[cell['method']]} | {float(F(rho)):g} | "
                f"{v['count']} | {nearest(F(v['count'],64))} | {cp_display(v)} |")
    for cell in summary['cells']:
        stats=cell['relative_hypervolume_statistics']
        expected_rows.append(f"| {cell['world_index']+1} | {LABELS[cell['method']]} | "
            f"{cell['unsafe']['count']} {cp_display(cell['unsafe'])} | {cell['empty']['count']} {cp_display(cell['empty'])} | "
            f"{nearest(cell['mean_feasible_hypervolume_exact'])} | {nearest(cell['mean_relative_hypervolume_exact'])} | "
            f"{nearest(stats['sample_standard_deviation'])} | {nearest(stats['pointwise_monte_carlo_standard_error'])} | "
            f"{nearest(cell['mean_feasible_hypervolume_loss_exact'])} |")
    for pair in summary['budget_pairs']:
        expected_rows.append(f"| {pair['world_index']+1} | {LABELS[pair['prefix_method']]} | {float(F(pair['rho'])):g} | "
            f"{pair['both_success']} | {pair['full_only_success']} | {pair['prefix_only_success']} | {pair['both_failure']} | "
            f"{nearest(pair['paired_difference_exact'])} | {nearest(pair['paired_relative_hypervolume_difference_exact'])} | "
            f"{pair['feasible_hypervolume_worsened_count']}/{pair['feasible_hypervolume_equal_count']}/{pair['feasible_hypervolume_improved_count']} |")
    numeric_fields=('empty_parameter_intersection_count','numerical_abstention_count','ambiguous_numeric_designs_abstained',
        'nonconverged_design_count_total','missing_finite_lower_count_total','complete_risk_grid_design_count_total',
        'reliable_point_evaluations_total')
    for cell in summary['cells']:
        expected_rows.append(f"| {cell['world_index']+1} | {LABELS[cell['method']]} | "+
            ' | '.join(str(cell[x]) for x in numeric_fields)+' |')
    actual_rows=[line for line in text.splitlines() if re.match(r'^\| [123] \|',line)]
    assert len(actual_rows)==len(expected_rows)==84 and Counter(actual_rows)==Counter(expected_rows)
    improved=sum(t['reject'] and t['full_only_success']>t['prefix_only_success'] for t in summary['primary_tests'])
    worsened=sum(t['reject'] and t['full_only_success']<t['prefix_only_success'] for t in summary['primary_tests'])
    for phrase in (f'全域预算有{improved}项经Holm校正显著提高',f'有{worsened}项显著降低',
        f'另{6-improved-worsened}项未拒绝相等','未拒绝相等不等于证明等效','区间不同时覆盖整张表',
        '没有把缺失项补为零','风险格间距含向上/向下量化影响','不构成额外抽样','没有独立终端复验',
        '不是三种视图同时安全','不能将数学示例中的0.95当作未经给定的应用要求'):
        assert phrase in text,phrase
    counts=numeric['saved_array_aggregate']['counts']
    phrases=[f"实际保存{counts.get('actual_grid_entries',0)}个",f"整记录缺失{counts.get('absent_grid_entries',0)}个",
        f"有限下界{counts.get('finite_lower_entries',0)}个",f"缺有限下界{counts.get('missing_finite_lower_entries',0)}个",
        f"未达优化精度共{counts.get('nonconverged_designs',0)}个方向",
        f"有限正下界{counts.get('nonconverged_lower_positive',0)}个",f"非正上界{counts.get('nonconverged_upper_nonpositive',0)}个",
        f"跨零{counts.get('nonconverged_crosses_zero',0)}个",f"缺下界{counts.get('nonconverged_missing_lower',0)}个",
        f"其中被接受{counts.get('nonconverged_accepted',0)}个",f"进入终端推荐{counts.get('nonconverged_recommended',0)}个",
        '新增标量响应600000，新增推荐576','统计更新及视图读取分别为968640和968640',
        '不同方法-键读取968640，重复预算视图读取0',
        '三个情形执行主体秒数：'+', '.join(f'{x:.3f}' for x in summary['world_body_seconds']),
        f"最早开始至最后结束跨度{summary['observed_execution_span_seconds']:.3f}秒",
        f"逐推荐推断时间之和{summary['inference_seconds_sum']:.3f}秒"]
    for phrase in phrases:assert phrase in text,phrase
    return {'report_numeric_table_rows_checked':84,'primary_rows':6,'quality_CP_rows':36,'safety_HV_rows':9,
        'paired_rows':24,'numerical_resource_rows':9,'plot_panels':3,'plot_series':9,'plot_points':36,
        'plot_endpoint_sources':plot_values,'report_file_hashes':completion['files'],
        'provenance_sha256':sha(report/'provenance.json'),'report_completion_sha256':sha(report/'completion.json'),
        'rounding_scope':'p upward six decimals; CP outward relative to saved binary64 endpoints; other values nearest six decimals with half ties away from zero.',
        'plot_scope':'Counts, CP endpoints, their binary64 display coordinates and bound figure files checked; pixel/layout review is separate.'}


def check(source,report,audit_path):
    start=time.monotonic()
    audit=read(audit_path);completion=read(source/'complete.json')
    assert audit['status']=='passed' and audit['audit_mode']=='full' and audit['audit_unresolved_count']==0
    assert completion['status']=='completed' and audit['completion_sha256']==sha(source/'complete.json')
    for stem in ('results','summary'):
        assert audit[stem+'_sha256']==completion[stem+'_sha256']==sha(source/(stem+'.json'))
    assert audit['recommendations_checked']==576 and audit['raw_response_values_parsed']==600000
    rows=read(source/'results.json');summary=read(source/'summary.json')
    assert summary['status']=='completed'
    counts=check_summary(summary,rows)
    numeric=record_numbers(source,rows,report)
    costs=check_costs(source,summary,rows)
    presentation=check_presentation(source,report,summary,numeric,audit_path)
    return {'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_directory':source.relative_to(ROOT).as_posix(),'report_directory':report.relative_to(ROOT).as_posix(),
        'audit_sha256':sha(audit_path),'check_source_sha256':sha(Path(__file__)),
        'results_sha256':sha(source/'results.json'),'summary_sha256':sha(source/'summary.json'),
        'statistical_checks':counts,'numerical_saved_record_checks':numeric,'cost_checks':costs,
        'presentation_checks':presentation,'raw_response_values_parsed':0,'new_rng_calls':0,
        'new_calibrations':0,'new_inference_calls':0,'new_support_points':0,'new_recommendations':0,
        'scope':'Saved-result arithmetic, independent binomial-tail endpoint diagnostics, and report/plot-source checks only; no pixel-layout review or new inference.',
        'elapsed_seconds':time.monotonic()-start}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/full_domain_budget_performance')
    parser.add_argument('--report',type=Path,default=ROOT/'outputs/full_domain_budget_summary')
    parser.add_argument('--audit',type=Path,default=ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    parser.add_argument('--output',type=Path,default=ROOT/'reviews/full_domain_budget_report_check.json')
    args=parser.parse_args();paths={k:local(getattr(args,k)) for k in ('source','report','audit','output')}
    if paths['output'].exists():raise FileExistsError(paths['output'])
    try:
        result=check(paths['source'],paths['report'],paths['audit'])
    except BaseException as exc:
        result={'status':'failed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'exception_type':type(exc).__name__,'exception':str(exc),'check_source_sha256':sha(Path(__file__)),
            'raw_response_values_parsed':0,'new_rng_calls':0,'new_inference_calls':0}
        with paths['output'].open('x',encoding='utf-8') as handle:json.dump(result,handle,ensure_ascii=False,indent=2)
        raise
    with paths['output'].open('x',encoding='utf-8') as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2,allow_nan=False);handle.write('\n')
    print(json.dumps({'status':result['status'],'output':str(paths['output']),
                      'elapsed_seconds':result['elapsed_seconds']},ensure_ascii=False))


if __name__=='__main__':main()
