"""Static design checks; no ML training, database connections or dataset reads."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/08-api-storage-ui'
CON = ROOT / 'contracts'

def j(path):
    return json.loads(path.read_text(encoding='utf-8'))

PUB, ML = [yaml.safe_load((CON / name).read_text(encoding='utf-8')) for name in ('public-api.openapi.yaml', 'internal-ml.openapi.yaml')]
POLICY = j(CON / 'validation-policy.json')
TAX = j(CON / 'taxonomy.json')
ERR = {e['code']: e for e in j(CON / 'errors.json')['errors']}


def val(api, schema, value):
    root = {'components': api['components'], **schema}
    Draft202012Validator(root, format_checker=FormatChecker()).validate(value)


def is_valid(api, name, value):
    return Draft202012Validator({'components': api['components'], '$ref': '#/components/schemas/' + name}, format_checker=FormatChecker()).is_valid(value)


@pytest.mark.parametrize('api', [PUB, ML], ids=['public', 'internal'])
def test_schema_structure_and_refs(api):
    # JSON Schema meta-validation + internal ref resolution; not full OAS validation.
    schemas = api['components']['schemas']
    for s in schemas.values():
        Draft202012Validator.check_schema(s)
    def walk(node):
        if isinstance(node, dict):
            if '$ref' in node:
                pointer = node['$ref']
                assert pointer.startswith('#/')
                target = api
                for key in pointer[2:].split('/'):
                    target = target[key.replace('~1', '/').replace('~0', '~')]
            for v in node.values(): walk(v)
        elif isinstance(node, list):
            for v in node: walk(v)
    walk(api)
    operation_ids = []
    for path, methods in api['paths'].items():
        for verb, op in methods.items():
            assert verb in {'get', 'post', 'put', 'patch', 'delete', 'options', 'head'}
            operation_ids.append(op['operationId'])
            actual = {p['name'] for p in op.get('parameters', []) if p['in'] == 'path' and p.get('required') is True}
            assert actual == set(re.findall(r'\{([^}]+)\}', path))
            assert op['responses']
    assert len(operation_ids) == len(set(operation_ids))


@pytest.mark.parametrize('api', [PUB, ML], ids=['public', 'internal'])
def test_full_openapi_spec_when_available(api):
    validator = pytest.importorskip('openapi_spec_validator', reason='Install requirements-contract.txt for full OAS verification')
    validator.validate(api)


@pytest.mark.parametrize('api', [PUB, ML], ids=['public', 'internal'])
def test_embedded_examples(api):
    count = 0
    for methods in api['paths'].values():
        for op in methods.values():
            for part in [op.get('requestBody', {}), *op['responses'].values()]:
                for media in part.get('content', {}).values():
                    if 'example' in media:
                        val(api, media['schema'], media['example'])
                        count += 1
    assert count


EXAMPLES = {
    'create-request': 'CreateTicket', 'create-response':'TicketCreated', 'decision-request':'DecisionInput',
    'decision-response':'DecisionReceipt', 'detail-response':'TicketDetail', 'manual-decision-request':'DecisionInput',
    'predict-response':'PredictionReceipt', 'model-timeout':'Problem', 'not-found':'Problem',
    'unknown-outcome':'Problem', 'validation-error':'Problem', 'version-conflict':'Problem',
    'inference-request':'CreateTicket', 'inference-response':'InferenceResult',
}

@pytest.mark.parametrize('name,schema', list(EXAMPLES.items()))
def test_standalone_example(name, schema):
    api = ML if name.startswith('inference-') else PUB
    value = j(DOC / 'examples' / (name+'.json'))
    val(api, {'$ref':'#/components/schemas/'+schema}, value)


def test_cross_example_semantics():
    def e(name):return j(DOC/'examples'/f'{name}.json')
    detail=e('detail-response'); pred=e('predict-response'); saved=e('decision-response')
    assert detail['ticket']['id']==e('create-response')['ticket_id']
    assert {k:detail['ticket'][k] for k in ('subject','text')}==e('create-request')==e('inference-request')
    assert detail['latest_prediction']==pred['prediction']==detail['decision_basis_prediction']
    assert detail['latest_operation']['id']==pred['operation_id']
    assert detail['current_decision']==saved['decision']
    assert detail['current_decision']['prediction_id']==pred['prediction']['id']==e('decision-request')['prediction_id']
    assert detail['decision_version']==saved['decision_version']==saved['decision']['revision']==e('manual-decision-request')['expected_version']
    assert {k:pred['prediction'][k] for k in e('inference-response')}==e('inference-response')
    assert pred['prediction']['priority'] != saved['decision']['priority']


@pytest.mark.parametrize('value', ['', ' ', '\t\n', '\x1c', '\ufeff','\u0085','\u2003','\u00a0','a\x00','a\x00\n',None,1])
def test_invalid_text(value):
    for api in [PUB,ML]:
        assert not is_valid(api,'CreateTicket',{'subject':'valid','text':value})
        assert not is_valid(api,'CreateTicket',{'subject':value,'text':'valid'})


@pytest.mark.parametrize('value',['a','a\n','\ufeff a','😀','\n\t俄文'])
def test_valid_text(value):
    for api in [PUB,ML]:assert is_valid(api,'CreateTicket',{'subject':value,'text':value})


@pytest.mark.parametrize('value,ok',[('0',True),('1',True),('9223372036854775807',True),('9223372036854775808',False),('00',False),('1\n',False),('1\r',False),('-1',False),('1.0',False),('1e1',False),(1,False),('١',False)])
def test_revision_boundaries(value,ok):
    data=j(DOC/'examples/decision-request.json');data['expected_version']=value
    assert is_valid(PUB,'DecisionInput',data)==ok


def test_positive_decision_revision_and_detail_presence():
    receipt=j(DOC/'examples/decision-response.json'); receipt['decision']['revision']='0'
    assert not is_valid(PUB,'DecisionReceipt',receipt)
    receipt=j(DOC/'examples/decision-response.json'); receipt['decision_version']='0'
    assert not is_valid(PUB,'DecisionReceipt',receipt)
    detail=j(DOC/'examples/detail-response.json');detail['decision_version']='0'
    assert not is_valid(PUB,'TicketDetail',detail)
    detail=j(DOC/'examples/detail-response.json');detail['decision_basis_prediction']=None
    assert not is_valid(PUB,'TicketDetail',detail)


def test_taxonomy_and_error_catalogue():
    for api in [PUB,ML]:
        schemas=api['components']['schemas']
        for name in ['InferenceResult']+(['Prediction','Decision','DecisionInput'] if api is PUB else []):
            for k in ('department','priority'):
                assert set(schemas[name]['properties'][k]['enum'])==set(TAX[k])
    assert set(PUB['components']['schemas']['Problem']['properties']['code']['enum'])==set(ERR)
    sql=(DOC/'database/schema.sql').read_text(encoding='utf-8')
    for k in ('department','priority'):
        for group in re.findall(fr"CHECK\({k} IN \(([^)]+)\)\)",sql):
            assert set(re.findall("'([^']+)'",group))==set(TAX[k])
        assert len(re.findall(fr"CHECK\({k} IN \(",sql))==2
    assert 'http_status BETWEEN 400 AND 599' in sql
    assert 'DEFERRABLE INITIALLY DEFERRED' in sql
    assert "WHERE status='running'" in sql


def test_command_shape():
    base={'key':'019b0000-0000-7000-8000-000000000009','kind':'create','status':'running','original_http_status':None,'result':None}
    assert is_valid(PUB,'Command',base)
    receipt=j(DOC/'examples/create-response.json')
    success={**base,'status':'succeeded','original_http_status':201,'result':receipt}
    assert is_valid(PUB,'Command',success)
    for bad in [{**base,'result':receipt},{**success,'result':None},{**success,'kind':'predict'},{**success,'original_http_status':200},{**success,'status':'failed'}]:
        assert not is_valid(PUB,'Command',bad)
    failed={**base,'status':'failed','kind':'save_decision','original_http_status':409,'result':j(DOC/'examples/version-conflict.json')}
    assert is_valid(PUB,'Command',failed)
    assert not is_valid(PUB,'Command',{**failed,'original_http_status':503})
    assert not is_valid(PUB,'Command',{**failed,'result':j(DOC/'examples/unknown-outcome.json')})


def test_problem_semantics():
    p=j(DOC/'examples/version-conflict.json')
    for bad in [{**p,'status':503},{**p,'recovery_action':'reconcile'},{**p,'effect_status':'unknown'}]:assert not is_valid(PUB,'Problem',bad)
    p.pop('current_version');assert not is_valid(PUB,'Problem',p)
    p=j(DOC/'examples/model-timeout.json');p.pop('command_status');assert not is_valid(PUB,'Problem',p)
    assert not is_valid(ML,'Problem',j(DOC/'examples/model-timeout.json'))
    p['effect_status']='unknown';assert is_valid(ML,'Problem',p)


def test_security_headers():
    for path,methods in PUB['paths'].items():
        for method,op in methods.items():
            for response in op['responses'].values():assert response['headers']['Cache-Control']['schema']['const']=='no-store'
            if method in ('post','put') and path.startswith('/tickets'):
                assert {p['name'] for p in op.get('parameters',[]) if p['in']=='header' and p['required']}=={'Idempotency-Key','X-Recovery-Epoch','X-CSRF-Token'}


def test_inventory():
    assert [int(p.stem.split('-')[1]) for p in sorted((DOC/'adr').glob('ADR-*.md'))]==list(range(14,82))
    for filename,prefix,count in [('adr-index.md','ADR-',81),('review/corrections.md','CR-',23),('review/fitness-functions.md','CF-',25)]:
        data=(DOC/filename).read_text(encoding='utf-8')
        assert set(re.findall(r'(?m)^\| '+prefix+r'(\d+) \|',data))=={f'{i:02}' for i in range(1,count+1)}
    files=sorted((DOC/'assets').glob('*.svg'))
    assert [int(p.name.split('-')[0]) for p in files]==list(range(1,43))
    for file in files:
        node=ET.parse(file).getroot()
        assert node.tag=='{http://www.w3.org/2000/svg}svg'
        assert node.find('{http://www.w3.org/2000/svg}title') is not None

# 8.10.1 - accepted limits; no CSV access in pytest.
@pytest.mark.parametrize('field,limit',[('subject',128),('text',2048)])
@pytest.mark.parametrize('char',['a','😀','я'])
@pytest.mark.parametrize('delta',[-1,0,1])
def test_input_length_codepoints(field,limit,char,delta):
    value={'subject':'valid','text':'valid'};value[field]=char*(limit+delta)
    for api in [PUB,ML]:
        assert is_valid(api,'CreateTicket',value)==(delta<=0)
    assert is_valid(PUB,'Ticket',{**value,'id':'019b0000-0000-7000-8000-000000000001','created_at':'2026-11-26T10:24:00Z'})==(delta<=0)


def test_approved_limits_cross_layer():
    assert [POLICY[k] for k in ('max_subject_chars','max_text_chars','max_request_bytes')]==[128,2048,32768]
    for api in (PUB,ML):
        for methods in api['paths'].values():
            for op in methods.values():
                if 'requestBody' in op:
                    assert op['x-max-request-bytes']==32768
                    assert '413' in op['responses']
    sql=(DOC/'database/schema.sql').read_text(encoding='utf-8')
    assert 'char_length(subject) BETWEEN 1 AND 128' in sql
    assert 'char_length(text) BETWEEN 1 AND 2048' in sql
    js=(DOC/'prototypes/operator-workspace/app.js').read_text(encoding='utf-8')
    assert 'limits={subject:128,text:2048}' in js and 'Array.from(value)' in js
    assert '>32768' in js


def test_body_budget_worst_case():
    payload={'subject':'😀'*128,'text':'😀'*2048}
    escaped=json.dumps(payload,ensure_ascii=True,separators=(',',':')).encode('utf-8')
    assert len(escaped)<=32768
    assert len(escaped+b' '*(32768-len(escaped)))==32768
    assert len(escaped+b' '*(32769-len(escaped)))==32769
    # These check byte-budget arithmetic, not server admission.


def test_413_problem_does_not_claim_durable_failure():
    p=j(DOC/'examples/request-body-too-large.json')
    assert ERR[p['code']]['status']==413
    for api in [PUB,ML]:
        assert is_valid(api,'Problem',p)
        assert not is_valid(api,'Problem',{**p,'command_status':'failed'})
        assert not is_valid(api,'Problem',{**p,'effect_status':'not_applied'})
        assert not is_valid(api,'Problem',{**p,'status':422})


def test_train_example_provenance_and_simulated_scores():
    evidence=j(DOC/'review/data-evidence-8.10.1.json')
    source=evidence['train_example']
    assert source['source_id']=='TCK-000054' and source['csv_data_row']==40
    assert evidence['split_counts']=={'train':16153,'validation':4000}
    assert evidence['holdout_used'] is False
    assert j(DOC/'examples/create-request.json')=={k:source[k] for k in ['subject','text']}
    pred=j(DOC/'examples/predict-response.json')['prediction']
    assert pred['priority']==source['priority']=='medium'
    assert pred['department']==source['department']=='engineering'
    assert pred['department_confidence'] is None and pred['priority_confidence'] is None
    assert j(DOC/'examples/decision-request.json')['priority']=='high'
    assert source['source_id'] not in json.dumps(j(DOC/'examples/detail-response.json'))
    for f in sorted((DOC/'assets').glob('3[2-7]-*.svg')):
        text=f.read_text(encoding='utf-8')
        assert source['subject'] in text and '78%' not in text and '92%' not in text
