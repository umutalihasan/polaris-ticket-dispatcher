import pandas as pd
import pytest
from src.ml.cv_protocol import build_plan,validate_plan,load_split,group_ids
from src.ml.profiles import POLARIS,ENDAVA,tasks
from src.ml.baseline96 import ROOT,LABELS


def make_frames():
    p=pd.DataFrame([dict(id=f'p{i}',subject='support',text=f'unique {i}',department=LABELS['department'][i%5],priority=LABELS['priority'][i%4]) for i in range(120)])
    e=pd.DataFrame([dict(id=f'e{i}',subject='support',text=f'case {i}',category=LABELS['category'][i%10],ticket_type=str(i%2),urgency=str(3 if i%2 else (i//2)%3)) for i in range(180)])
    return p,e


@pytest.mark.parametrize('profile,index',[(POLARIS,0),(ENDAVA,1)])
def test_fold_plan(profile,index):
    f=make_frames()[index]; reg=tasks(ROOT)
    p,info=build_plan(f,profile,reg,lexical=False); q,_=build_plan(f,profile,reg,lexical=False)
    pd.testing.assert_frame_equal(p,q); assert info['n']==len(f)
    bad=p.copy(); bad.loc[0,'fold']=8
    with pytest.raises(ValueError): validate_plan(f,profile,reg,bad)


def test_canonical_group():
    f=pd.DataFrame([dict(subject='A',text='text  here'),dict(subject='B',text=' TEXT HERE '),dict(subject='C',text='other')])
    g=group_ids(f,POLARIS); assert g[0]==g[1]!=g[2]


@pytest.mark.parametrize('name',['validation','holdout','test','cleaned'])
def test_denied_before_open(tmp_path,name):
    with pytest.raises(ValueError,match='not authorized'): load_split(tmp_path,POLARIS,name)


def test_missing_support():
    f=make_frames()[0]; f.loc[:,'priority']='low'
    with pytest.raises(ValueError,match='missing class'): build_plan(f,POLARIS,tasks(ROOT))
