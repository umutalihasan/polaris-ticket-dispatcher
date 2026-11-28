"""D02B: геометрия frozen cache; никакого estimator/encoder/fit."""
from collections import Counter
import math
import numpy as np
from src.ml.research_r66_d02a import FLAGS,COUNTERS,COHORTS,require,distribution

KS=(1,5,10)
LABELS=('1','3','12')
DIRECTION_TOLERANCE=1e-4

def normalize_block(values):
    a=np.array(values,dtype=np.float64,copy=True)
    require(a.ndim==2 and np.isfinite(a).all(),'D02B nonfinite/malformed cache block')
    norms=np.linalg.norm(a,axis=1)
    require(np.all((norms==0)|np.isclose(norms,1,rtol=0,atol=2e-5)),'D02B cache row norm contract')
    valid=norms>0; a[valid]/=norms[valid,None]; a[~valid]=0
    return a,valid

def normalized_rows(array,indices,block,health):
    require(len(indices)>0 and len(set(indices))==len(indices),'D02B duplicate/empty cache index scope')
    out=np.empty((len(indices),array.shape[1]),dtype=np.float64); valid=np.empty(len(indices),dtype=bool)
    for at in range(0,len(indices),block):
        health(); stop=min(len(indices),at+block)
        out[at:stop],valid[at:stop]=normalize_block(array[indices[at:stop]])
    health(); return out,valid

def common_pool(a,av,b,bv):
    require(a.shape==b.shape and av.shape==bv.shape==(len(a),),'D02B E0/E1 pool shape mismatch')
    mask=av&bv
    require(bool(mask.any()),'D02B no common nonzero inner-train rows')
    if bool(mask.all()): return a,b,mask
    return a[mask].copy(),b[mask].copy(),mask

def neighbor_geometry(pool,query,ids,groups,labels,truth,query_group):
    require(pool.ndim==2 and len(pool)==len(ids)==len(groups)==len(labels)
        and len(set(ids))==len(ids) and pool.shape[1]==len(query),'D02B retrieval dimensions')
    require(query_group not in set(groups),'D02B query group entered neighbor pool')
    require(np.isfinite(query).all() and np.isfinite(pool).all(),'D02B nonfinite normalized geometry')
    norm=float(np.linalg.norm(query))
    if norm==0:
        return dict(status='zero_query_vector',nearest_same_cosine=None,nearest_other_cosine=None,
            same_minus_other_margin=None,nearest_same_representative_group_rank=None,
            positive_negative_same_group=False,nearest_same=None,nearest_other=None,top=[],top_k={str(k):dict(hit=False,purity=0.0,
                available=0,true_label_possible_in_mixed_groups=False) for k in KS})
    require(abs(norm-1)<1e-10,'D02B query normalization')
    scores=np.clip(pool@query,-1.,1.)
    tie=np.empty(len(ids),dtype=np.int64)
    for rank,j in enumerate(sorted(range(len(ids)),key=lambda j:ids[j])): tie[j]=rank
    order=np.lexsort((tie,-scores))
    group_labels={}
    for g,label in zip(groups,labels): group_labels.setdefault(g,set()).add(label)
    representatives=[]; seen=set(); positive=negative=None
    for j0 in order:
        j=int(j0)
        if positive is None and labels[j]==truth: positive=j
        if negative is None and labels[j]!=truth: negative=j
        if groups[j] not in seen:
            representatives.append(j); seen.add(groups[j])
    rank=next((n for n,j in enumerate(representatives,1) if labels[j]==truth),None)
    def neighbor_record(j):
        return dict(id=ids[j],group=groups[j],native_label=labels[j],cosine=float(scores[j]),
            group_native_labels=sorted(group_labels[groups[j]]),mixed_native_labels=len(group_labels[groups[j]])>1)
    top=[neighbor_record(j) for j in representatives[:10]]
    positive_cos=float(scores[positive]) if positive is not None else None
    negative_cos=float(scores[negative]) if negative is not None else None
    return dict(status='valid',nearest_same_cosine=positive_cos,nearest_other_cosine=negative_cos,
        same_minus_other_margin=positive_cos-negative_cos if positive is not None and negative is not None else None,
        nearest_same_representative_group_rank=rank,
        nearest_same=neighbor_record(positive) if positive is not None else None,
        nearest_other=neighbor_record(negative) if negative is not None else None,
        positive_negative_same_group=positive is not None and negative is not None and groups[positive]==groups[negative],
        top=top,top_k={str(k):dict(hit=any(v['native_label']==truth for v in top[:k]),
            purity=sum(v['native_label']==truth for v in top[:k])/len(top[:k]) if top[:k] else 0.,
            available=len(top[:k]),true_label_possible_in_mixed_groups=any(truth in v['group_native_labels'] for v in top[:k]))
            for k in KS})

def paired_geometry(a,b):
    x={v['group'] for v in a['top']}; y={v['group'] for v in b['top']}
    ma=a['same_minus_other_margin']; mb=b['same_minus_other_margin']
    both=a['status']==b['status']=='valid'
    return dict(both_queries_valid=both,margin_delta_E1_minus_E0=mb-ma if ma is not None and mb is not None else None,
        top10_group_jaccard=len(x&y)/len(x|y) if both and x|y else None,
        top1_group_changed=(a['top'][0]['group']!=b['top'][0]['group']) if both and a['top'] and b['top'] else None,
        hit_change={str(k):int(b['top_k'][str(k)]['hit'])-int(a['top_k'][str(k)]['hit']) for k in KS})

def summarize(rows):
    query_groups=sorted({r['group'] for r in rows})
    result=dict(query_occurrences=len(rows),unique_query_groups=len(query_groups),representations={},paired={})
    for representation in ('E0','E1'):
        items=[r[representation] for r in rows]; valid=[v for v in items if v['status']=='valid']
        margins=[v['same_minus_other_margin'] for v in valid if v['same_minus_other_margin'] is not None]
        result['representations'][representation]=dict(valid_queries=len(valid),zero_query_vectors=len(items)-len(valid),
            same_minus_other_margin=distribution(margins),
            nearest_same_cosine=distribution([v['nearest_same_cosine'] for v in valid if v['nearest_same_cosine'] is not None]),
            nearest_other_cosine=distribution([v['nearest_other_cosine'] for v in valid if v['nearest_other_cosine'] is not None]),
            representative_group_rank=distribution([v['nearest_same_representative_group_rank'] for v in valid
                if v['nearest_same_representative_group_rank'] is not None]),
            no_true_label_representative_groups=sum(v['nearest_same_representative_group_rank'] is None for v in valid),
            positive_negative_same_group=sum(v['positive_negative_same_group'] for v in valid),
            mixed_groups_in_top10=sum(sum(t['mixed_native_labels'] for t in v['top']) for v in valid),
            top1_native_labels=dict(Counter(v['top'][0]['native_label'] for v in valid if v['top'])),
            top_k={str(k):dict(hit_count=sum(v['top_k'][str(k)]['hit'] for v in items),
                hit_rate_all_queries=sum(v['top_k'][str(k)]['hit'] for v in items)/len(items) if items else None,
                hit_rate_valid_queries=sum(v['top_k'][str(k)]['hit'] for v in valid)/len(valid) if valid else None,
                group_balanced_hit_rate=math.fsum(
                    sum(r[representation]['top_k'][str(k)]['hit'] for r in rows if r['group']==g)
                    /sum(r['group']==g for r in rows) for g in query_groups)/len(query_groups) if query_groups else None,
                mean_purity_all_queries=math.fsum(v['top_k'][str(k)]['purity'] for v in items)/len(items) if items else None,
                native_label_possible_in_topk_groups=sum(v['top_k'][str(k)]['true_label_possible_in_mixed_groups'] for v in items))
                for k in KS})
    deltas=[r['paired']['margin_delta_E1_minus_E0'] for r in rows if r['paired']['margin_delta_E1_minus_E0'] is not None]
    result['paired']=dict(margin_delta_E1_minus_E0=distribution(deltas),
        direction_tolerance=DIRECTION_TOLERANCE,
        improved_margin=sum(v>DIRECTION_TOLERANCE for v in deltas),worsened_margin=sum(v< -DIRECTION_TOLERANCE for v in deltas),
        tied_margin=sum(abs(v)<=DIRECTION_TOLERANCE for v in deltas),
        top10_group_jaccard=distribution([r['paired']['top10_group_jaccard'] for r in rows if r['paired']['top10_group_jaccard'] is not None]),
        top1_group_changed=sum(r['paired']['top1_group_changed'] is True for r in rows),
        top_k={str(k):dict(E1_only_hit=sum(r['paired']['hit_change'][str(k)]==1 for r in rows),
            E0_only_hit=sum(r['paired']['hit_change'][str(k)]== -1 for r in rows)) for k in KS})
    return result

def grouped_summary(rows):
    return {label:dict(all=summarize([r for r in rows if r['native_label']==label]),
        cohorts={cohort:summarize([r for r in rows if r['native_label']==label and r['cohort']==cohort]) for cohort in COHORTS})
        for label in LABELS}
