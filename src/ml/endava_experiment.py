"""Отдельные цели Endava, общие фабрики моделей Polaris."""
import warnings
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from src.ml.training import fit_frequency
from src.ml.classifiers import make_text_classifier
from src.ml.evaluation import score
from src.ml.endava_data import texts


def scope(train,valid,target,eligible):
    if target=='category':
        return train[train.category.isin(eligible)],valid[valid.category.isin(eligible)],list(eligible)
    if target=='urgency':
        return train[train.ticket_type=='0'],valid[valid.ticket_type=='0'],['0','1','2']
    if target=='ticket_type': return train,valid,['0','1']
    raise ValueError('Unknown target')


def run(train,valid,eligible):
    metrics=[]; details={}; predictions=[]; errors=[]
    for target,methods in [('category',['freq','text','balanced']),('ticket_type',['freq']),('urgency',['freq'])]:
        tr,va,labels=scope(train,valid,target,eligible); xtr,xva=texts(tr),texts(va)
        if set(tr[target])!=set(labels) or set(va[target])!=set(labels): raise ValueError('Unexpected target support')
        for method in methods:
            key=target+'_'+method; start=perf_counter(); extra={}
            if method=='freq':
                model,constant=fit_frequency(xtr,tr[target]); extra['constant']=constant
            else:
                model=make_text_classifier('balanced' if method=='balanced' else None)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always',ConvergenceWarning); model.fit(xtr,tr[target])
                extra.update(convergence_warning=any(issubclass(w.category,ConvergenceWarning) for w in caught),n_iter=model[-1].n_iter_.tolist())
            fit=perf_counter()-start; start=perf_counter()
            p=model.predict(xva.to_frame() if method=='freq' else xva); elapsed=perf_counter()-start
            y=va[target].to_numpy(); mat=confusion_matrix(y,p,labels=labels)
            pr,re,f1,s=precision_recall_fscore_support(y,p,labels=labels,zero_division=0)
            per=[dict(label=l,precision=float(pr[i]),recall=float(re[i]),f1=float(f1[i]),support=int(s[i]),tp=int(mat[i,i]),fn=int(s[i]-mat[i,i]),fp=int(mat[:,i].sum()-mat[i,i])) for i,l in enumerate(labels)]
            row=score(target,method,y,p,labels); row.update(accuracy=float(np.mean(y==p)),train_n=len(tr)); metrics.append(row)
            if method!='freq':
                z=model[0].transform(xva); extra.update(vocabulary_size=len(model[0].vocabulary_),validation_zero_vectors=int((z.getnnz(axis=1)==0).sum()),validation_nnz=int(z.nnz))
            details[key]=dict(labels=labels,per_class=per,confusion_matrix=mat.tolist(),fit_seconds=fit,validation_predict_seconds=elapsed,**extra)
            out=pd.DataFrame(dict(id=va.id.to_numpy(),target=target,method=method,actual=y,predicted=p)); predictions.append(out)
            if method!='freq': errors.append(out[out.actual!=out.predicted])
    return metrics,details,pd.concat(predictions,ignore_index=True),pd.concat(errors,ignore_index=True)


def audit(train,valid,eligible,stored):
    tr,va,labels=scope(train,valid,'category',eligible); xtr,xva=texts(tr),texts(va)
    model=make_text_classifier('balanced'); model.fit(xtr,tr.category); pred=model.predict(xva)
    old=stored[(stored.target=='category')&(stored.method=='balanced')]
    if old.id.tolist()!=va.id.tolist() or old.actual.tolist()!=va.category.tolist() or old.predicted.tolist()!=pred.tolist():
        raise ValueError('Replay mismatch')
    vec=model[0]; analyzer=vec.build_analyzer(); train_tokens=set().union(*(set(analyzer(t)) for t in xtr)); val_tokens=set().union(*(set(analyzer(t)) for t in xva)); unseen=val_tokens-train_tokens
    if set(vec.vocabulary_)!=train_tokens: raise ValueError('Vocabulary mismatch')
    negative=[]
    for seed in (42,2026):
        perm=np.random.default_rng(seed).permutation(tr.category.to_numpy()); m=make_text_classifier('balanced'); m.fit(xtr,perm); negative.append(dict(seed=seed,**score('category','shuffled',va.category,m.predict(xva),labels)))
    a=vec.transform(xtr); b=vec.transform(xva); nearest=[]; match=[]
    for i in range(0,b.shape[0],128):
        sim=(b[i:i+128]@a.T).tocsr(); nearest.extend(np.asarray(sim.max(axis=1).toarray()).ravel().tolist()); match.extend(np.asarray(sim.argmax(axis=1)).ravel().tolist())
    n=np.asarray(nearest); correct=pred==va.category.to_numpy(); y=va.category.to_numpy()
    groups={}
    for threshold in (.8,.9,.95,.99):
        mask=n>=threshold; groups[str(threshold)]=dict(n=int(mask.sum()),accuracy=float(correct[mask].mean()) if mask.any() else None)
    low=n<.8
    return dict(replay_match=True,vocabulary_train_only=True,validation_only_tokens=len(unseen),validation_only_tokens_in_vocabulary=len(unseen&set(vec.vocabulary_)),negative_control=negative,
                word_similarity_quantiles={str(q):float(np.quantile(n,q)) for q in (0,.25,.5,.75,.9,.95,.99,1)},nearest_same_label_rate=float(np.mean(tr.category.to_numpy()[match]==y)),thresholds=groups,
                below_0_8=dict(n=int(low.sum()),accuracy=float(correct[low].mean()) if low.any() else None,macro_fixed_labels=float(score('category','subset',y[low],pred[low],labels)['macro']) if low.any() else None),
                limitations='Lexical similarity only; not proof of event or template independence')
