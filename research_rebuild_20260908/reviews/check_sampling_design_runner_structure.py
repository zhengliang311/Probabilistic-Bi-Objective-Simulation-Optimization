"""Read-only AST checks of the response-free runner's input/save ordering."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT/'research_v3/run_sampling_design_information.py'
tree = ast.parse(RUNNER.read_text(encoding='utf-8'))
functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
calls = lambda node: sorted((x for x in ast.walk(node) if isinstance(x,ast.Call)),key=lambda x:x.lineno)
name = lambda call: ast.unparse(call.func)
strings = lambda call: [x.value for x in call.args if isinstance(x,ast.Constant) and isinstance(x.value,str)]
extracts = [strings(call) for call in calls(functions['public_inputs']) if name(call)=='extract_public_field']
assert extracts == [['features'],['scales']]
imports = [ast.unparse(x) for x in tree.body if isinstance(x,(ast.Import,ast.ImportFrom))]
assert not any(any(word in line for word in ('numpy','sampler','random','regression_information','regression_lr_information')) for line in imports)
execute_calls = calls(functions['execute'])
at = lambda text: [x.lineno for x in execute_calls if name(x)==text]
step = at('seq.step')
assert len(step)==1
assert at('verify_prepared')[0] < step[0]
save_calls = [x for x in execute_calls if name(x)=='save']
def saved_line(filename):
    return next(x.lineno for x in save_calls if isinstance(x.args[0],ast.BinOp)
                and isinstance(x.args[0].right,ast.Constant) and x.args[0].right.value==filename)
assert saved_line('started.json') < saved_line('initial_state.json') < step[0]
assert step[0] < at('trace.write')[0] < at('trace.flush')[0]
increments = [x for x in ast.walk(functions['execute']) if isinstance(x,ast.AugAssign)
              and ast.unparse(x.target)=="counts['selection_records_saved']"]
assert len(increments)==1 and increments[0].lineno>at('trace.flush')[0]
assert saved_line('selected_order.json')>at('trace.flush')[0]
assert saved_line('results.json')<saved_line('summary.json')
assert len(at('guard'))>=6
forbidden = {'source_runs','observe','standard_normal','recommend','recommend_from_snapshot','evaluate','critical_values'}
assert not any(name(x).split('.')[-1] in forbidden for x in ast.walk(tree) if isinstance(x,ast.Call))
scope = {
    'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
    'source_hashes':{str(path.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in (RUNNER,ROOT/'research_v3/sampling_design_information.py',
                                  ROOT/'research_v3/tests/test_sampling_design_runner.py',
                                  ROOT/'research_v3/tests/test_sampling_design_information.py')},
    'allowed_decoded_model_fields':['features','scales'],
    'record_order_checked':['verify_prepared','started_saved','initial_state_saved','seq_step',
                            'trace_write','trace_flush','selection_records_saved_increment',
                            'selected_order_saved','results_saved','summary_saved'],
    'no_observation_fit_recommendation_evaluation_or_calibration_calls_found':True,
    'imports':imports,'raw_response_values_parsed':0,'sampler_calls':0,
    'scope':'static AST and full source review; not a dynamic failure-injection test or physical durability proof',
    'dynamic_tests_reported_by_root':{'core':30,'runner':16,'combined_elapsed_seconds':0.99},
    'audit_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
}
output=ROOT/'reviews/sampling_design_runner_independent_check.json'
with output.open('x',encoding='utf-8') as handle:
    json.dump(scope,handle,ensure_ascii=False,indent=2)
print(json.dumps({'status':'passed','output':str(output)}))
