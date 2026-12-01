"""Run Part 2, preserve evidence, and prove bad QA rows are detected.

Usage inside the dbt container: python scripts/verify_part2.py
All subprocess arguments are passed as a list; no shell quoting is required.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts'
ARTIFACTS.mkdir(exist_ok=True)

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def save(name, value):
    (ARTIFACTS / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + '\n', encoding='utf-8')

def run(label, arguments, expected=(0,)):
    print(f'[{label}] {" ".join(arguments)}', flush=True)
    with (ARTIFACTS / f'part2-{label}.log').open('w', encoding='utf-8') as output:
        result = subprocess.run(arguments, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, text=True)
    if result.returncode not in expected:
        log = (ARTIFACTS / f'part2-{label}.log').read_text(encoding='utf-8')
        print(log[-8000:], file=sys.stderr)
        raise RuntimeError(f'{label} exited {result.returncode}; expected {expected}')
    return {'command':arguments, 'exit_code':result.returncode, 'log':f'artifacts/part2-{label}.log'}

report = {'checked_at_utc':datetime.now(timezone.utc).isoformat(), 'status':'running'}
try:
    report['build'] = run('build', ['dbt','build'])
    build = read_json(ROOT / 'target/run_results.json')
    save('part2-build-results.json', build)
    manifest = read_json(ROOT / 'target/manifest.json')
    models = {key:node for key,node in manifest['nodes'].items()
              if node['resource_type']=='model' and node['package_name']=='dbt_sqlserver_project'}
    tests = {key:node for key,node in manifest['nodes'].items()
             if node['resource_type']=='test' and node['package_name']=='dbt_sqlserver_project' and node['config']['enabled']}
    assert len(models) == 13, f'Expected 13 production models, found {len(models)}'
    assert all(row['status'] in ('pass','success') for row in build['results']), 'Build contains failed or skipped nodes'
    results = {row['unique_id']:row for row in build['results']}
    assert set(models).issubset(results), 'Build did not execute every production model'
    assert set(tests).issubset(results), 'Build did not execute every production test'

    primary_keys = {
        'brnz_customers':'customer_id','brnz_persons':'person_id','brnz_products':'product_id',
        'brnz_product_subcategories':'subcategory_id','brnz_product_categories':'category_id',
        'brnz_sales_orders':'sales_order_id','brnz_sales_order_details':'order_detail_id',
        'slvr_customers':'customer_id','slvr_products':'product_id','slvr_sales_orders':'order_detail_id',
        'gld_customer_metrics':'customer_id','gld_product_performance':'product_id','gld_sales_summary':'order_date',
    }
    coverage = {}
    for model_id, model in models.items():
        attached = [test for test in tests.values() if test.get('attached_node') == model_id]
        key = primary_keys[model['name']]
        key_tests = {test.get('test_metadata',{}).get('name') for test in attached
                     if test.get('column_name') == key}
        assert {'not_null','unique'} <= key_tests, f"Missing PK tests: {model['name']}.{key}"
        coverage[model['name']] = {'primary_key':key, 'primary_key_tests':sorted(key_tests),
                                 'attached_test_count':len(attached)}
    names = Counter(node.get('test_metadata',{}).get('name','singular') for node in tests.values())
    expected_custom = {'numeric_range','date_range','date_not_before','not_blank'}
    assert expected_custom <= names.keys(), 'Not every custom generic test has a production invocation'
    report['coverage'] = {'model_count':len(models), 'test_count':len(tests),
                          'test_types':dict(sorted(names.items())), 'models':coverage}

    groups = {}
    for name in ('not_null','unique','relationships','accepted_values','numeric_range','date_range','date_not_before','not_blank'):
        item = run(name, ['dbt','test','--select',f'test_name:{name}'])
        group_results = read_json(ROOT / 'target/run_results.json')['results']
        assert group_results and all(row['status']=='pass' for row in group_results), f'Group {name} did not pass'
        item.update(test_count=len(group_results), passed=len(group_results))
        groups[name] = item
    item = run('business-rules', ['dbt','test','--select','test_type:singular'])
    singular_results = read_json(ROOT / 'target/run_results.json')['results']
    assert len(singular_results) >= 6 and all(row['status']=='pass' for row in singular_results)
    item.update(test_count=len(singular_results), passed=len(singular_results))
    groups['business_rules'] = item
    report['requirement_commands'] = groups

    report['freshness_command'] = run('freshness', ['dbt','source','freshness'], expected=(1,))
    fresh = read_json(ROOT / 'target/sources.json')
    save('part2-sources.json', fresh)
    assert len(manifest['sources']) == len(fresh['results']) == 7, 'Freshness must cover all seven sources'
    freshness = []
    for result in fresh['results']:
        node = manifest['sources'][result['unique_id']]
        assert result['status']=='error' and result.get('max_loaded_at'), 'Expected stale data, not a query/runtime error'
        assert node['loaded_at_field']=='ModifiedDate'
        assert node['freshness']['warn_after']=={'count':24,'period':'hour'}
        assert node['freshness']['error_after']=={'count':48,'period':'hour'}
        assert node['meta']['expected_latency_hours']==24
        freshness.append({'source':result['unique_id'], 'status':result['status'],
                          'max_loaded_at':result['max_loaded_at'],
                          'age_seconds':result['max_loaded_at_time_ago_in_s'],
                          'warn_after_hours':24, 'error_after_hours':48})
    report['freshness'] = {'source_count':7, 'stale_count':7,
                           'interpretation':'Historical snapshot is stale. This is not a freshness PASS.', 'sources':freshness}

    lab_args = ['--vars',json.dumps({'enable_part2_test_lab':True}), '--target-path','target/part2-lab']
    report['negative_lab_setup'] = run('negative-lab-setup', ['dbt','run','--select','qa_part2_invalid_rows'] + lab_args)
    report['negative_lab_command'] = run('negative-lab', ['dbt','test','--select','qa_part2_invalid_rows','--store-failures'] + lab_args, expected=(1,))
    lab_results = read_json(ROOT / 'target/part2-lab/run_results.json')
    lab_manifest = read_json(ROOT / 'target/part2-lab/manifest.json')
    save('part2-negative-lab-results.json', lab_results)
    failures = []
    for result in lab_results['results']:
        node = lab_manifest['nodes'][result['unique_id']]
        assert result['status']=='fail' and result['failures']==1, f'Unexpected QA result: {result}'
        failures.append({'test':node['name'], 'type':node['test_metadata']['name'],
                         'column':node.get('column_name'), 'failures':result['failures'],
                         'failure_relation':node.get('relation_name')})
    assert len(failures)==9, f'Expected nine deliberately failing test invocations, got {len(failures)}'
    report['negative_lab'] = {'status':'expected failures observed', 'failed_tests':9,
                              'note':'The unique test returns one duplicate-key group, representing two rows.', 'tests':failures}

    report['docs'] = run('docs', ['dbt','docs','generate'])
    report['part1_regression'] = run('part1-regression', [sys.executable,'scripts/verify_part1.py'])
    part1 = read_json(ARTIFACTS / 'part1_validation.json')
    assert part1['status']=='pass'
    report['part1_summary'] = {'documented_columns':sum(part1['documented_columns'].values()),
                               'model_count':part1['model_count'], 'source_metrics':part1['source_metrics']}
    # Make the current evidence readable by inspection commands before final status.
    save('part2_validation.json', report)
    report['requirement_inspections'] = {}
    requirement_ids = [f'P1-B{i}' for i in range(1,5)] + [f'P1-S{i}' for i in range(1,5)] + [f'P1-G{i}' for i in range(1,5)]
    requirement_ids += [f'P2-S{i}' for i in range(1,5)] + [f'P2-C{i}' for i in range(1,4)] + [f'P2-F{i}' for i in range(1,4)]
    for requirement in requirement_ids:
        report['requirement_inspections'][requirement] = run('inspect-'+requirement, [sys.executable,'scripts/inspect_requirement.py',requirement])
    report['status'] = 'pass'
    report['meaning'] = 'Production model/data tests pass; QA errors are detected; all real sources are correctly reported stale.'
except Exception as error:
    report['status'] = 'failed'
    report['error'] = str(error)
    save('part2_validation.json', report)
    raise
save('part2_validation.json', report)
print(json.dumps({'status':report['status'], 'coverage':report['coverage']['test_types'],
                  'production_tests':report['coverage']['test_count'], 'negative_lab_failures':9,
                  'stale_sources':7, 'report':'artifacts/part2_validation.json'}, indent=2))
