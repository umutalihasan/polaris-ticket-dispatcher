"""6R: только зафиксированные development-выборки, без экспорта текстов."""
import argparse, io, json, platform, warnings
from itertools import permutations
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import HashingVectorizer, TfidfVectorizer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits
from scripts.audit_endava_quality import load, HASHES, joined, q, norm

LABELS=['1','11','12','3','4','5','6','7','8','9']
TARGETS=['category','ticket_type','urgency','impact','sub_category1','sub_category2','business_service']
SEED=42
THRESHOLD=.90

def entropy(counts):
    a=np.asarray(counts,dtype=float); a=a[a>0]; p=a/a.sum() if len(a) else a
    return float(-(p*np.log2(p)).sum())

def dependency(d,a,b):
    arr=pd.crosstab(d[a],d[b]).to_numpy(); h=entropy(arr.sum(axis=0)); cond=sum(r.sum()*entropy(r) for r in arr)/arr.sum()
    return dict(source=a,target=b,entropy=h,conditional_entropy=float(cond),information_gain=float((h-cond)/h) if h else None,modal_share=float(arr.max(axis=1).sum()/arr.sum()))

def distribution(t,v,col):
    tab=pd.concat([t[col].value_counts(),v[col].value_counts()],axis=1).fillna(0).astype(int).sort_index(); a,b=tab.iloc[:,0]/len(t),tab.iloc[:,1]/len(v)
    return dict(total_variation=float(abs(a-b).sum()/2),validation_only={str(k):int(tab.loc[k].iloc[1]) for k in tab.index[(a==0)&(b>0)]},train_only={str(k):int(tab.loc[k].iloc[0]) for k in tab.index[(a>0)&(b==0)]},rows=[dict(code=str(k),train=int(r.iloc[0]),validation=int(r.iloc[1])) for k,r in tab.iterrows()])

def metrics(y,p,labels=LABELS):
    y=np.asarray(y); p=np.asarray(p); n=len(y)
    if not n: return dict(n=0,accuracy=None,macro=None,weighted=None,present_labels=[])
    present=sorted(set(y)); pr,re,f,s=precision_recall_fscore_support(y,p,labels=labels,zero_division=0)
    return dict(n=n,correct=int((y==p).sum()),accuracy=float((y==p).mean()),macro=float(f1_score(y,p,labels=labels,average='macro',zero_division=0)),macro_present=float(f1_score(y,p,labels=present,average='macro',zero_division=0)),weighted=float(f1_score(y,p,labels=labels,average='weighted',zero_division=0)),present_labels=present,per_class=[dict(code=l,support=int(s[i]),precision=float(pr[i]),recall=float(re[i]),f1=float(f[i])) for i,l in enumerate(labels)])

def train_model(x,y,v,z):
    model=make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=500,class_weight='balanced',random_state=42))
    start=perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning); model.fit(x,y)
    fit=perf_counter()-start; start=perf_counter(); pred=model.predict(v); elapsed=perf_counter()-start
    matrix=model[0].transform(v); buf=io.BytesIO(); joblib.dump(model,buf,compress=3)
    result=metrics(z,pred); result.update(fit_seconds=fit,batch_seconds=elapsed,vocabulary=len(model[0].vocabulary_),zero_vectors=int((matrix.getnnz(axis=1)==0).sum()),csr_bytes=int(matrix.data.nbytes+matrix.indices.nbytes+matrix.indptr.nbytes),compressed_bundle_bytes=buf.tell(),iterations=model[-1].n_iter_.tolist(),convergence_warning=any(issubclass(w.category,ConvergenceWarning) for w in caught))
    return model,pred,result

def lexical_groups(text,threshold=THRESHOLD,block=64):
    # Stateless binary hashed unigrams/bigrams, cosine. All pairs in outer train.
    a=HashingVectorizer(n_features=2**18,ngram_range=(1,2),binary=True,alternate_sign=False,norm='l2',dtype=np.float32).transform(text).tocsr(); at=a.T.tocsr(); n=a.shape[0]; parent=np.arange(n); sizes=np.ones(n,dtype=int); edges=0
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    start=perf_counter()
    for k in range(0,n,block):
        s=(a[k:k+block]@at).tocoo(); mask=(s.data>=threshold)&(s.col>s.row+k)
        for i,j in zip(s.row[mask]+k,s.col[mask],strict=True):
            edges+=1; x,y=find(i),find(j)
            if x==y: continue
            if sizes[x]<sizes[y]: x,y=y,x
            parent[y]=x; sizes[x]+=sizes[y]
    groups=np.array([find(i) for i in range(n)]); _,gsize=np.unique(groups,return_counts=True)
    return groups,dict(threshold=threshold,hash_features=2**18,ngram_range=[1,2],edges=edges,groups=len(gsize),non_singleton_groups=int((gsize>1).sum()),rows_in_non_singletons=int(gsize[gsize>1].sum()),max_group=int(gsize.max()),zero_vectors=int((a.getnnz(axis=1)==0).sum()),seconds=perf_counter()-start)

def sensitivity(t):
    x=joined(t).reset_index(drop=True); y=t.category.to_numpy(); groups,info=lexical_groups(x)
    info['mixed_label_groups']=int((pd.DataFrame({'group':groups,'label':y}).groupby('group').label.nunique()>1).sum())
    folds=[('random',StratifiedKFold(5,shuffle=True,random_state=SEED).split(x,y)),('grouped',StratifiedGroupKFold(5,shuffle=True,random_state=SEED).split(x,y,groups))]; results={}
    for name,iterator in folds:
        a,b=next(iterator); shared=set(groups[a])&set(groups[b]); cross=int(np.isin(groups[b],list(shared)).sum())
        if name=='grouped' and shared: raise AssertionError('Group leakage')
        row=dict(inner_train_n=len(a),inner_validation_n=len(b),shared_groups=len(shared),validation_rows_in_shared_groups=cross,train_counts={str(k):int(v) for k,v in pd.Series(y[a]).value_counts().items()},validation_counts={str(k):int(v) for k,v in pd.Series(y[b]).value_counts().items()})
        if set(y[a])!=set(LABELS): row.update(status='missing_training_class')
        else:
            _,_,m=train_model(x.iloc[a],y[a],x.iloc[b],y[b]); row.update(status='completed',metrics=m)
        results[name]=row
    return dict(group_construction=info,folds=results,limitations='One fixed fold per policy; differing class mix; hash collisions and lexical transitivity possible. Not event split or causal estimate.')

def weights(t):
    c=t.category.value_counts(); n=len(t); k=len(c); result={}
    for power in [0,.25,.5,.75,1]:
        w=(n/(k*c))**power; w=w/(w*c).sum()*n; result[str(power)]={str(l):float(v) for l,v in w.sort_index().items()}
    return result

def feature_summary(model):
    rows=[]
    for label,row in zip(model[-1].classes_,model[-1].coef_,strict=True):
        pos=np.sort(row[row>0])[::-1]; top=pos[:20]; rows.append(dict(code=str(label),positive_features=len(pos),negative_features=int((row<0).sum()),top20_positive_weights=top.tolist(),top20_positive_mass_share=float(top.sum()/pos.sum()) if len(pos) else None,l2_norm=float(np.linalg.norm(row))))
    return rows

def run(root):
    start=perf_counter(); frames=load(root); tr,va=frames['train'],frames['validation']
    if set(tr.id)&set(va.id) or set(norm(tr.text))&set(norm(va.text)) or set(norm(joined(tr)))&set(norm(joined(va))): raise ValueError('Split overlap')
    t=tr[tr.category.isin(LABELS)].reset_index(drop=True); v=va[va.category.isin(LABELS)].reset_index(drop=True); d=pd.concat([tr,va],ignore_index=True)
    result=dict(dataset_id='endava-real-v1',scope='train and validation only',hashes=HASHES,environment=dict(python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,pandas=pd.__version__,joblib=joblib.__version__),final_test_read=False,polaris_data_read=False,category_labels=LABELS)
    result['EDA01']={name:{'n':len(f),'lengths':{c:q(f[c].str.len()) for c in ['subject','text']},'empty_subject':int(f.subject.str.strip().eq('').sum()),'category_body_length':{str(k):q(g.text.str.len()) for k,g in f.groupby('category')}} for name,f in frames.items()}
    result['EDA02']={name:pd.crosstab(d[a],d[b]).to_dict(orient='index') for name,a,b in [('category_type','category','ticket_type'),('category_urgency','category','urgency'),('type_impact','ticket_type','impact'),('urgency_impact','urgency','impact')]}
    result['EDA03']={'development':[dependency(d,a,b) for a,b in permutations(['category','ticket_type','urgency','impact'],2)],'type0':[dependency(d[d.ticket_type=='0'],a,b) for a,b in permutations(['category','urgency','impact'],2)]}
    result['EDA04']={c:distribution(tr,va,c) for c in TARGETS}; result['EDA10']={c:r['validation_only'] for c,r in result['EDA04'].items()}; result['EDA09']=weights(t)
    with threadpool_limits(limits=1):
        result['EDA05']={}; result['EDA12']={}
        for name,a,b in [('subject',t.subject,v.subject),('body',t.text,v.text),('combined',joined(t),joined(v))]:
            model,pred,m=train_model(a,t.category,b,v.category); result['EDA05'][name]=m
            result['EDA12'][name]={k:m[k] for k in ['fit_seconds','batch_seconds','vocabulary','zero_vectors','csr_bytes','compressed_bundle_bytes','iterations','convergence_warning']}
            if name=='combined':
                result['EDA11']=feature_summary(model); analyzer=model[0].build_analyzer(); vocab=set(model[0].vocabulary_); tokens=[analyzer(text) for text in b]
                result['EDA01']['token_coverage']={'vocabulary':len(vocab),'validation_tokens':sum(map(len,tokens)),'validation_oov_tokens':sum(sum(tok not in vocab for tok in row) for row in tokens)}
                n=v.text.str.len(); masks={'empty_subject':v.subject.str.strip().eq(''),'nonempty_subject':v.subject.str.strip().ne(''),'body_0_49':n.lt(50),'body_50_149':n.between(50,149),'body_150_499':n.between(150,499),'body_500_2048':n.between(500,2048),'body_over_2048':n.gt(2048)}
                result['EDA08']={k:metrics(v.category.to_numpy()[mask],pred[mask]) for k,mask in masks.items()}
        s=sensitivity(t); result['EDA06']=s['group_construction']; result['EDA07']={k:v for k,v in s.items() if k!='group_construction'}
    result['EDA12']['development_csv_bytes']={n:(root/'data/external/endava-real/prepared'/f'{n}.csv').stat().st_size for n in ['train','validation']}; result['EDA12']['total_seconds']=perf_counter()-start
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--output',type=Path);a=p.parse_args()
    if a.output and a.output.exists(): raise FileExistsError(a.output)
    r=run(a.repo.resolve()); out=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f: f.write(out)
    print(out,end='')
if __name__=='__main__': main()
