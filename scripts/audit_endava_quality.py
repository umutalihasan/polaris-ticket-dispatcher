"""Endava 5R. Только train и validation. Отчет без текстов и персональных данных."""
import argparse
import hashlib
import io
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from threadpoolctl import threadpool_limits

BASE = Path('data/external/endava-real/prepared')
HASHES = {'train':'4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9',
          'validation':'b3d2dd6241444effbc1fd2ea062829ad4296a74a9ca9646f6dd84c0e3645b054'}
SIZES = {'train':33995,'validation':9704}
FIELDS = ['id','subject','text','ticket_type','category','sub_category1','sub_category2','business_service','urgency','impact']
LABELS = dict(ticket_type={'0','1'}, category=set(map(str,range(13))),
              sub_category1=set(map(str,range(59))), sub_category2=set(map(str,range(115))),
              business_service=set(map(str,range(103))), urgency=set(map(str,range(4))), impact=set(map(str,range(5))))

def norm(s):
    return s.str.lower().str.replace(r'\s+', ' ', regex=True).str.strip()

def load(root):
    frames={}
    for name,h in HASHES.items():
        p=root/BASE/(name+'.csv')
        if p.resolve()!=p.absolute() or not p.is_file(): raise ValueError('Unexpected development path')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=h: raise ValueError('Development fingerprint mismatch: '+name)
        f=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
        if f.columns.tolist()!=FIELDS or len(f)!=SIZES[name]: raise ValueError('Invalid development schema')
        frames[name]=f
    return frames

def counts(s): return {str(k):int(v) for k,v in s.value_counts().sort_index().items()}
def q(s): return {str(k):float(s.quantile(k)) for k in [0,.25,.5,.75,.95,.99,1]}
def joined(f): return (f.subject+' '+f.text).str.strip()

def relation(f,a,b):
    tab=pd.crosstab(f[a],f[b]); n=len(f)
    return dict(parent=a,child=b,parent_codes=len(tab),child_codes=len(tab.columns),
                ambiguous_parent_codes=int((tab.gt(0).sum(axis=1)>1).sum()),
                rows_outside_modal_child=int(n-tab.max(axis=1).sum()),
                modal_child_share=float(tab.max(axis=1).sum()/n))

# Only counts. Patterns are indicators, not a certification of anonymity.
PATTERNS={
 'email_like':r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b',
 'url_like':r'(?i)\b(?:https?://|www\.)\S+',
 'ipv4_like':r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
 'phone_like':r'(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)',
 'credential_marker':r'(?i)\b(?:password|passwd|api key|secret|token)\s*[:=]\s*\S+',
 'digit':r'\d', 'non_ascii':r'[^\x00-\x7f]', 'control':r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]',
 'email_header_marker':r'(?i)(?:^|\n)\s*(?:from|to|cc|subject|sent)\s*:',
}

def profile(f):
    j=joined(f); body=norm(f.text); words=f.text.str.findall(r'\b\w+\b').str.len(); lengths=f.text.str.len()
    return dict(n=len(f),missing={c:int(f[c].str.strip().eq('').sum()) for c in FIELDS},
      id_duplicates=int(f.id.duplicated().sum()),invalid_id_format=int((~f.id.str.fullmatch(r'ENDAVA-\d{6}')).sum()),
      exact_row_duplicates=int(f.duplicated().sum()),body_duplicates=int(body.duplicated().sum()),join_duplicates=int(norm(j).duplicated().sum()),
      labels={c:counts(f[c]) for c in LABELS},outside_code_range={c:int((~f[c].isin(v)).sum()) for c,v in LABELS.items()},
      lengths={c:q(f[c].str.len()) for c in ['subject','text']},word_count=q(words),
      flags={'body_lt_10_chars':int(lengths.lt(10).sum()),'body_lt_3_words':int(words.lt(3).sum()),'subject_gt_128':int(f.subject.str.len().gt(128).sum()),'body_gt_2048':int(lengths.gt(2048).sum()),'either_runtime_limit':int((f.subject.str.len().gt(128)|lengths.gt(2048)).sum())},
      privacy_indicators={k:{c:int(f[c].str.contains(p,regex=True).sum()) for c in ['subject','text']} for k,p in PATTERNS.items()},
      type_urgency=pd.crosstab(f.ticket_type,f.urgency).to_dict(orient='index'),type_impact=pd.crosstab(f.ticket_type,f.impact).to_dict(orient='index'),
      type_urgency_violation=int(((f.ticket_type=='1')!=(f.urgency=='3')).sum()),type_impact_violation=int(((f.ticket_type=='1')!=(f.impact=='4')).sum()))

def neighbors(train,valid,analyzer,full_char=False):
    total=len(valid)
    if analyzer=='char' and not full_char and total>512:
        valid=valid.sample(n=512,random_state=42).sort_index()
    opts={} if analyzer=='word' else dict(analyzer='char_wb',ngram_range=(3,5),min_df=2,max_features=60000)
    v=TfidfVectorizer(dtype=np.float32,**opts); a=v.fit_transform(joined(train)); b=v.transform(joined(valid)); at=a.T.tocsr()
    sims=[]; idx=[]
    for start in range(0,b.shape[0],64):
        s=(b[start:start+64]@at).tocsr()
        # Zero rows have no neighbor; use -1, never treat as label match.
        for i in range(s.shape[0]):
            row=s.getrow(i)
            if row.nnz:
                k=int(row.data.argmax()); sims.append(float(np.clip(row.data[k],0,1))); idx.append(int(row.indices[k]))
            else: sims.append(0.); idx.append(-1)
    sim=np.asarray(sims); ix=np.asarray(idx); present=ix>=0
    out={'analyzer':analyzer,'validation_n':len(valid),'validation_population':total,'sample_seed':42 if len(valid)<total else None,'vocabulary':len(v.vocabulary_), 'quantiles':q(pd.Series(sim)), 'zero_vectors':int((~present).sum()),'thresholds':{}}
    for t in [.8,.9,.95,.99]:
        mask=present&(sim>=t); sel=ix[mask]; rows=valid.iloc[np.flatnonzero(mask)]
        out['thresholds'][str(t)]={'n':int(mask.sum()),'label_disagreement':{k:int((rows[k].to_numpy()!=train.iloc[sel][k].to_numpy()).sum()) for k in ['category','ticket_type','urgency','impact']}}
    return out

def main(root,near=True,full_char=False):
    f=load(root); tr,va=f['train'],f['validation']; d=pd.concat([tr,va],ignore_index=True)
    pairs=[('sub_category1','category'),('sub_category2','sub_category1'),('sub_category2','category'),('business_service','category'),('category','ticket_type'),('ticket_type','urgency'),('ticket_type','impact'),('urgency','impact')]
    # Target conflict proxies among identical normalized subjects; not adjudicated noise.
    subject=norm(d.subject); nonempty=d.loc[subject.ne('')].assign(_subject=subject[subject.ne('')]); groups=nonempty.groupby('_subject')
    size=groups.size(); shared=size[size>1]
    conflicts={}
    for target in ['category','ticket_type','urgency','impact']:
        amb=groups[target].nunique().gt(1); conflicts[target]={'groups':int(amb.sum()),'rows':int(size[amb].sum())}
    masked=lambda s: norm(s).str.replace(r'\b\d+\b','<num>',regex=True)
    result=dict(dataset_id='endava-real-v1',scope='train and validation only',dev_split_hashes=HASHES,environment={'python':platform.python_version(),'sklearn':sklearn.__version__,'pandas':pd.__version__,'numpy':np.__version__},development_n=len(d),
      profiles={k:profile(x) for k,x in f.items()},overlap={k:int(len(set(a)&set(b))) for k,a,b in [('id',tr.id,va.id),('body',norm(tr.text),norm(va.text)),('joined',norm(joined(tr)),norm(joined(va)))]},
      relations=[relation(d,a,b) for a,b in pairs],
      repeated_subject={'groups':len(shared),'rows':int(shared.sum()),'conflicts':conflicts},
      masked_validation_matches={k:int(b.isin(set(a)).sum()) for k,a,b in [('body',masked(tr.text),masked(va.text)),('joined',masked(joined(tr)),masked(joined(va)))]},
      near_duplicates=[],limitations=['Nearest match disagreement is not confirmed label noise','No event or time IDs','Privacy regex cannot detect names or confidential context','No original codebook or verified upstream byte identity'],final_test_read=False,polaris_data_read=False)
    if near:
        with threadpool_limits(limits=1):
            for analyzer in ['word','char']: result['near_duplicates'].append(neighbors(tr,va,analyzer,full_char))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--output',type=Path);p.add_argument('--skip-near',action='store_true');p.add_argument('--full-char',action='store_true');a=p.parse_args()
    r=main(a.repo.resolve(),not a.skip_near,a.full_char); raw=json.dumps(r,ensure_ascii=False,indent=2)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f: f.write(raw)
    print(raw,end='')
