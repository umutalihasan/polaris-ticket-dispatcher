import pandas as pd
import pytest
from src.ml.endava_data import COLUMNS, guard, split, validate_frame, EXPECTED
from src.ml.endava_experiment import scope,run,audit


def fixture():
    rows=[]
    for i in range(120):
        c=str(i%2); typ=str(i%2); urgency=str((i//2)%3) if typ=='0' else '3'
        rows.append([f'E{i}', '', f'{"apple" if c=="0" else "banana"} distinct item {i}',typ,c,'0','0','0',urgency,'4' if typ=='1' else '3'])
    rows.append(['rare','','rare category issue','0','9','0','0','0','0','3'])
    return pd.DataFrame(rows,columns=COLUMNS)


def test_split_reproducible_and_rare_policy():
    d=fixture(); a,eligible=split(d,EXPECTED); b,_=split(d,EXPECTED)
    assert eligible==['0','1']
    assert sum(len(f) for f in a.values())==len(d)
    assert 'rare' in a['train'].id.values
    for k in a: assert a[k].id.tolist()==b[k].id.tolist()
    assert '9' not in set(a['validation'].category)|set(a['test'].category)


def test_duplicate_guard():
    a=fixture().iloc[:2].copy(); b=fixture().iloc[2:4].copy(); b.loc[b.index[0],'text']=a.iloc[0].text.upper()+'  '
    with pytest.raises(ValueError,match='intersection'): guard({'train':a,'validation':b})


def test_schema_and_blank():
    a=fixture(); a.loc[0,'text']='  '
    with pytest.raises(ValueError): validate_frame(a)


def test_scope_and_metrics():
    f,e=split(fixture(),EXPECTED); tr,va=f['train'],f['validation']
    a,b,l=scope(tr,va,'urgency',e)
    assert set(a.ticket_type)==set(b.ticket_type)=={'0'} and l==['0','1','2']
    m,d,p,errors=run(tr,va,e)
    assert len(m)==5 and set(p.target)=={'category','ticket_type','urgency'}
    assert not p.duplicated(['target','method','id']).any()
    assert set(p.loc[p.target=='category','actual'])==set(e)
    assert all(r['tp'] is None for r in m)
    for k,v in d.items(): assert sum(sum(row) for row in v['confusion_matrix'])==next(r['n'] for r in m if r['target']+'_'+r['method']==k)
    a=audit(tr,va,e,p)
    assert a['replay_match'] and a['validation_only_tokens_in_vocabulary']==0


def test_unknown_target():
    with pytest.raises(ValueError): scope(fixture(),fixture(),'priority',['0','1'])
