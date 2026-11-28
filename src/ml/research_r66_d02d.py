"""D02D: фиксированные проекции J02; только геометрия существующих cache."""
from copy import deepcopy
from collections import Counter
import numpy as np
from src.ml.research_r66_d02a import COHORTS,require
from src.ml.research_r66_d02b import (LABELS,KS,normalize_block,neighbor_geometry,
    paired_geometry,summarize)

VIEWS=('J02','SUBJECT','BODY')
ENCODERS=('E0','E1')

def view_block(values,view):
    require(view in VIEWS,'D02D unknown view')
    require(np.ndim(values)==2 and np.shape(values)[1]==768,'D02D J02 requires 768 dimensions')
    full,_=normalize_block(values)
    part=full if view=='J02' else full[:,0:384] if view=='SUBJECT' else full[:,384:768]
    out=np.array(part,dtype=np.float64,copy=True)
    norms=np.linalg.norm(out,axis=1); valid=norms>0
    out[valid]/=norms[valid,None]; out[~valid]=0
    return out,valid

def validity_masks(array,indices,block,health):
    require(indices and len(indices)==len(set(indices)),'D02D invalid cache indices')
    result={v:np.empty(len(indices),dtype=bool) for v in VIEWS}
    raw_norms={v:[] for v in VIEWS}
    for at in range(0,len(indices),block):
        health(); stop=min(at+block,len(indices))
        values=np.array(array[indices[at:stop]],dtype=np.float64,copy=True)
        normalize_block(values)  # Validate original full J02 norms; halves are NOT unit length yet.
        for v in VIEWS:
            part=values if v=='J02' else values[:,:384] if v=='SUBJECT' else values[:,384:]
            norms=np.linalg.norm(part,axis=1); result[v][at:stop]=norms>0
            raw_norms[v].extend(norms.tolist())
    summaries={v:dict(min=float(min(x)),max=float(max(x)),mean=float(np.mean(x)),
        median=float(np.median(x)),zero_rows=int((~result[v]).sum())) for v,x in raw_norms.items()}
    return result,summaries

def normalized_view_rows(array,indices,view,block,health):
    require(indices and len(indices)==len(set(indices)),'D02D invalid normalized row selection')
    out=np.empty((len(indices),768 if view=='J02' else 384),dtype=np.float64)
    valid=np.empty(len(indices),dtype=bool)
    for at in range(0,len(indices),block):
        health(); stop=min(at+block,len(indices))
        out[at:stop],valid[at:stop]=view_block(array[indices[at:stop]],view)
    health(); return out,valid

def intersection_mask(masks):
    require(set(masks)==set(ENCODERS),'D02D encoder mask identity')
    arrays=[]
    for e in ENCODERS:
        require(set(masks[e])==set(VIEWS),'D02D view mask identity')
        arrays.extend(np.asarray(masks[e][v]) for v in VIEWS)
    require(arrays and all(a.dtype==bool and a.ndim==1 and a.shape==arrays[0].shape for a in arrays),
        'D02D malformed validity mask')
    result=np.logical_and.reduce(arrays)
    require(bool(result.any()),'D02D no common nonzero six-view pool; no silent scope change')
    return result

def query_identity(rows,iv,fold,truth,native,groups):
    expected=[i for i in iv if truth[i] in LABELS]
    require([r['id'] for r in rows]==expected,'D02D query order/coverage differs from all rare inner rows')
    for r in rows:
        i=r['id']
        require(r['fold']==fold and r['native_fold']==native[i] and native[i]!=fold
            and r['native_label']==truth[i] and r['group']==groups[i] and r['cohort'] in COHORTS,
            'D02D query native identity/cohort mismatch')
        for e in ENCODERS:
            require(r[e]['status'] in ('valid','zero_query_vector'),'D02D cached geometry status')
    return rows

def pair_summary(rows,left,right,reference,candidate):
    """Reuse D02B aggregation, then give comparison axes their actual names."""
    require(reference!=candidate,'D02D ambiguous comparison axes')
    adapted=[dict(group=r['group'],E0=left(r),E1=right(r),paired=paired_geometry(left(r),right(r))) for r in rows]
    result=deepcopy(summarize(adapted)); reps=result['representations']
    result['representations']={reference:reps['E0'],candidate:reps['E1']}
    pair=result['paired']
    pair['margin_delta_candidate_minus_reference']=pair.pop('margin_delta_E1_minus_E0')
    for v in pair['top_k'].values():
        v['candidate_only_hit']=v.pop('E1_only_hit'); v['reference_only_hit']=v.pop('E0_only_hit')
    result.update(reference=reference,candidate=candidate)
    return result

def axes(rows):
    return dict(
        encoder_effect_by_view={v:pair_summary(rows,lambda r,v=v:r['views'][v]['E0'],
            lambda r,v=v:r['views'][v]['E1'],'E0','E1') for v in VIEWS},
        field_effect_by_encoder={e:{v:pair_summary(rows,lambda r,e=e:r['views']['J02'][e],
            lambda r,v=v,e=e:r['views'][v][e],'J02',v) for v in ('SUBJECT','BODY')} for e in ENCODERS},
        pool_restriction_effect={e:pair_summary(rows,lambda r,e=e:r['historical_J02'][e],
            lambda r,e=e:r['views']['J02'][e],'historical_natural_J02_pool','six_view_common_pool') for e in ENCODERS})

def grouped_axes(rows,cohorts=True):
    return {label:dict(all=axes([r for r in rows if r['native_label']==label]),
        **({'cohorts':{c:axes([r for r in rows if r['native_label']==label and r['cohort']==c])
            for c in COHORTS}} if cohorts else {})) for label in LABELS}

def pool_coverage(ids,truth,groups,masks,common,norms):
    kept=[i for i,v in zip(ids,common) if v]
    gl={}
    for i in kept: gl.setdefault(groups[i],set()).add(truth[i])
    require(len(gl)>=10,'D02D common pool has fewer than ten groups')
    natural=masks['E0']['J02']&masks['E1']['J02']
    require(np.all(~common|natural),'D02D common pool must be subset of natural J02 pool')
    return dict(original_inner_train_rows=len(ids),natural_J02_pool_rows=int(natural.sum()),
        common_pool_rows=len(kept),common_pool_groups=len(gl),
        common_pool_id_order_preserved=True,
        pool_changed_from_D02B=not np.array_equal(natural,common),
        mixed_native_label_groups=sum(len(v)>1 for v in gl.values()),
        common_pool_rows_by_native_label=dict(Counter(truth[i] for i in kept)),
        excluded_rows_by_native_label=dict(Counter(truth[i] for i,v in zip(ids,common) if not v)),
        zero_rows={e:{v:dict(total=int((~masks[e][v]).sum()),
            by_native_label=dict(Counter(truth[i] for i,ok in zip(ids,masks[e][v]) if not ok)))
            for v in VIEWS} for e in ENCODERS},raw_vector_norms=norms)
