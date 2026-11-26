"""Контрактные тесты. Никаких dataset reads."""
from pathlib import Path
import json
import hashlib
import copy
import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
import pandas as pd
from src.ml.classifiers import make_text_classifier
from src.ml.classification_metrics import classification_metrics
from src.ml.evaluation import score
from src.ml.profiles import tasks, select_scope, POLARIS, ENDAVA

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'docs/08-api-storage-ui/dual-profile'
PUB = yaml.safe_load((ROOT/'contracts/public-api-v2.openapi.yaml').read_text(encoding='utf-8'))
ML = yaml.safe_load((ROOT/'contracts/internal-ml-v2.openapi.yaml').read_text(encoding='utf-8'))

def validator(doc, name):
    return Draft202012Validator({'$ref':'#/components/schemas/'+name, 'components':doc['components']}, format_checker=FormatChecker())

def example(name):
    return json.loads((D/'examples'/name).read_text(encoding='utf-8'))

@pytest.mark.parametrize('name',['endava-type0-decision.json','endava-type1-decision.json'])
def test_decision_valid(name):
    assert validator(PUB,'DecisionInput').is_valid(example(name))

@pytest.mark.parametrize('changes',[{'urgency':None},{'category':'99'},{'department':'engineering'},{'ticket_type':'1'},{'expected_version':'00'},{'expected_version':'9223372036854775808'}])
def test_invalid_endava_decision(changes):
    data=example('endava-type0-decision.json');data.update(changes)
    assert not validator(PUB,'DecisionInput').is_valid(data)

def test_polaris_decision():
    d={'expected_version':'0','prediction_id':None,'department':'engineering','priority':'high'}
    assert validator(PUB,'DecisionInput').is_valid(d)
    assert not validator(PUB,'EndavaDecisionInput').is_valid(d)

@pytest.mark.parametrize('doc',[PUB,ML])
def test_inference_variants(doc):
    d=example('endava-prediction.json')
    v=validator(doc,'InferenceResult');assert v.is_valid(d)
    bad=copy.deepcopy(d);bad['urgency']['label']='1';assert not v.is_valid(bad)
    bad=copy.deepcopy(d);bad['ticket_type']='0';assert not v.is_valid(bad)
    bad=copy.deepcopy(d);bad['urgency']['status']='inference_failed';assert not v.is_valid(bad)
    bad=copy.deepcopy(d);bad['task_model_versions'].pop('urgency');assert not v.is_valid(bad)

def test_empty_inbox_discriminates():
    v=validator(PUB,'Inbox')
    assert v.is_valid({'profile_id':ENDAVA,'items':[],'next_cursor':None})
    assert not v.is_valid({'items':[],'next_cursor':None})

def test_profile_scope():
    p=tasks(ROOT);assert len(p)==5
    frame=pd.DataFrame({'ticket_type':['0','1','0'],'urgency':['1','3','2'],'category':['4','10','0']})
    scoped,evidence=select_scope(frame,p[ENDAVA,'urgency']);assert scoped.urgency.tolist()==['1','2'];assert evidence['scope_n']==2
    scoped,evidence=select_scope(frame,p[ENDAVA,'category']);assert scoped.category.tolist()==['4'];assert evidence['unsupported_n']==2

@pytest.mark.parametrize('weight',[None,'balanced'])
def test_classifier_parity(weight):
    x=['login problem','password login','invoice payment','payment invoice'];y=['a','a','b','b']
    old=make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=500,class_weight=weight,random_state=42));new=make_text_classifier(weight)
    old.fit(x,y);new.fit(x,y);assert old.predict(x).tolist()==new.predict(x).tolist();assert old.get_params()==new.get_params() or old[-1].get_params()==new[-1].get_params() and old[0].get_params()==new[0].get_params()

def test_metrics_parity():
    row=score('priority','text',['low','critical'],['low','low'],['low','critical'])
    assert row['fn']==1 and row['recall']==0
    assert row['macro']==classification_metrics(['low','critical'],['low','low'],['low','critical'])['macro']

def test_v1_frozen():
    expected=json.loads((D/'v1-digests.json').read_text(encoding='utf-8'))
    for name,digests in expected.items():
        data=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha256(data).hexdigest() in digests

@pytest.mark.parametrize('doc',[PUB,ML])
def test_schema_refs(doc):
    def walk(value):
        if isinstance(value,dict):
            if '$ref' in value:
                assert value['$ref'].startswith('#/components/schemas/')
                assert value['$ref'].rsplit('/',1)[1] in doc['components']['schemas']
            for child in value.values():walk(child)
        elif isinstance(value,list):
            for child in value:walk(child)
    walk(doc)
    for schema in doc['components']['schemas'].values():Draft202012Validator.check_schema(schema)


def test_mixed_detail_rejected():
    uid='00000000-0000-4000-8000-000000000001'
    created='2026-11-26T00:00:00Z'
    p=example('endava-prediction.json');p.update(id=uid,created_at=created)
    detail={'ticket':{'id':uid,'subject':'Demo','text':'Fixture','profile_id':ENDAVA,'created_at':created},'latest_operation':None,'latest_prediction':p,'current_decision':None,'decision_basis_prediction':None,'decision_version':'0'}
    v=validator(PUB,'TicketDetail');assert v.is_valid(detail)
    detail['ticket']['profile_id']=POLARIS;assert not v.is_valid(detail)


def test_prediction_schema_allows_domain_but_loader_checks_trained_labels():
    d=example('endava-prediction.json');d['category']='10'
    assert validator(PUB,'InferenceResult').is_valid(d)
    task=tasks(ROOT)[ENDAVA,'category'];assert '10' in task.domain_labels and '10' not in task.eligible_labels


def test_error_catalog_v2():
    catalog=json.loads((ROOT/'contracts/errors-v2.json').read_text(encoding='utf-8'))['errors']
    assert {x['code'] for x in catalog}==set(PUB['components']['schemas']['Problem']['properties']['code']['enum'])
    assert next(x for x in catalog if x['code']=='WORKSPACE_NOT_FOUND')['status']==404
