import pandas as pd
import pytest
from scripts.audit_endava_quality import relation, neighbors, load, norm


def test_relation_non_tree():
    f=pd.DataFrame({'a':['1','1','2'],'b':['4','5','4']})
    r=relation(f,'a','b')
    assert r['ambiguous_parent_codes']==1
    assert r['rows_outside_modal_child']==1


def test_normalization():
    assert norm(pd.Series([' A  B ', 'a b'])).tolist()==['a b','a b']


def test_neighbor_disagreement():
    tr=pd.DataFrame({'subject':['',''],'text':['password access','billing invoice'], 'category':['1','2'],'ticket_type':['0','0'],'urgency':['1','2'],'impact':['3','3']})
    va=tr.iloc[:1].copy();va['category']='2'
    r=neighbors(tr,va,'word')
    assert r['thresholds']['0.99']['n']==1
    assert r['thresholds']['0.99']['label_disagreement']['category']==1


def test_loader_refuses_wrong_hash(tmp_path):
    p=tmp_path/'data/external/endava-real/prepared';p.mkdir(parents=True)
    (p/'train.csv').write_text('wrong',encoding='utf-8')
    with pytest.raises(ValueError,match='fingerprint'): load(tmp_path)
