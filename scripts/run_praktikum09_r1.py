"""Endava R1: aggregate-only diagnostics on verified historical OOF evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unicodedata
import numpy as np
import pandas as pd

POLICY = 'endava-r1-diagnostics-v1'
ANCHORS = {'EC':'EC-F04-W03-R02-M00-N00','EU':'EU-F05-W03-R00-M00-N00'}
GATE = 'ET-F03-W04-R00-M01-N00'
LABELS = {'EC':['1','3','4','5','6','7','8','9','11','12'], 'EU':['0','1','2']}
TARGET = {'EC':'category','EU':'urgency'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(s):
    return s.map(lambda x: ' '.join(unicodedata.normalize('NFC', x).lower().split()))


def counts(mask, error):
    n = int(mask.sum()); e = int((mask & error).sum())
    return dict(n=n, errors=e, error_rate=e/n if n else None)


def strata(values, error):
    return {str(v):counts(values.eq(v),error) for v in sorted(values.unique())}


def conflict(key, y, error):
    d = pd.DataFrame({'key':key,'y':y,'error':error})
    # Ignore blank text in exact-text groups; distinguish missingness separately.
    d = d.loc[d.key.ne('')]
    g = d.groupby('key',sort=False).y.agg(['size','nunique'])
    multi=g.index[g['size']>1]; mixed=g.index[g['nunique']>1]
    totals=d.groupby(['key','y'],sort=False).size().groupby(level=0).max()
    return dict(nonblank_n=len(d),group_count=len(g),duplicate_groups=len(multi),
                duplicate_rows=int(d.key.isin(multi).sum()),conflict_groups=len(mixed),
                conflict_rows=int(d.key.isin(mixed).sum()),
                empirical_majority_disagreements=int(len(d)-totals.sum()),
                conflict_error=counts(d.key.isin(mixed),d.error),
                nonconflict_error=counts(~d.key.isin(mixed),d.error))


def confusion_pairs(y,p,labels):
    matrix=pd.crosstab(y,p).reindex(index=labels,columns=labels,fill_value=0)
    pairs=[dict(a=a,b=b,a_to_b=int(matrix.loc[a,b]),b_to_a=int(matrix.loc[b,a]),total=int(matrix.loc[a,b]+matrix.loc[b,a]))
           for i,a in enumerate(labels) for b in labels[i+1:]]
    return dict(labels=labels,matrix=matrix.to_numpy().tolist(),pairs=sorted(pairs,key=lambda v:(-v['total'],v['a'],v['b'])))


def length_bin(s):
    n=s.str.strip().str.len()
    return pd.cut(n,[-1,0,20,100,500,2000,float('inf')],labels=['0','1-20','21-100','101-500','501-2000','2001+']).astype(str)


def ambiguity(d, labels, y):
    require(set(d.score_semantics)=={'raw_probability'},'Expected raw probability anchor')
    a=d[['score_'+x for x in labels]].astype(float).to_numpy()
    require(np.isfinite(a).all() and (a>=0).all() and (a<=1).all() and np.allclose(a.sum(1),1,atol=1e-7,rtol=0),'Invalid scores')
    require(set(d.predicted)<=set(labels),'Unexpected predicted label')
    pos=d.predicted.map({v:i for i,v in enumerate(labels)}).to_numpy()
    require(np.array_equal(a[np.arange(len(a)),pos],a.max(1)),'Probability argmax mismatch')
    ordered=np.sort(a,axis=1); top=ordered[:,-1]; margin=top-ordered[:,-2]
    error=d.predicted.ne(y)
    def bins(values,edges):
        v=pd.Series(pd.cut(values,edges,include_lowest=True).astype(str),index=d.index)
        return strata(v,error)
    return dict(semantics='raw_probability_not_calibrated',top_score_bins=bins(top,[0,.4,.6,.8,.9,1]),
                top_two_margin_bins=bins(margin,[0,.05,.1,.2,.4,.6,1]),
                mean_top_correct=float(top[~error].mean()) if (~error).any() else None,
                mean_top_wrong=float(top[error].mean()) if error.any() else None)


def overlap(y, anchor, challenger):
    a=anchor.eq(y); b=challenger.eq(y)
    return dict(both_correct=int((a&b).sum()),anchor_only_correct=int((a&~b).sum()),
                challenger_only_correct=int((~a&b).sum()),both_wrong=int((~a&~b).sum()),
                prediction_disagreement=int(anchor.ne(challenger).sum()))


def task_report(frame, plan, task, records, predictions, scores):
    target=TARGET[task]; labels=LABELS[task]
    mask=frame[target].isin(labels)
    if task=='EU': mask &= frame.ticket_type.eq('0')
    f=frame.loc[mask]; y=f[target]; anchor=predictions[ANCHORS[task]].loc[f.index]; error=anchor.ne(y)
    sub=canonical(f.subject); body=canonical(f.text)
    # Tuple-like separator cannot collide with the original text: encode field lengths.
    joined=sub.str.len().astype(str)+':'+sub+body
    missing=pd.Series(np.select([sub.eq('')&body.eq(''),sub.eq(''),body.eq('')],['both_blank','subject_blank','body_blank'],default='both_present'),index=f.index)
    comparisons=[]
    for r in records:
        p=predictions[r['id']].loc[f.index]
        comparisons.append(dict(id=r['id'],spec=r['spec'],macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],**overlap(y,anchor,p)))
    # Controlled feature-only comparison: same W00/R00/M00/N00.
    feature=[r for r in comparisons if all(r['spec'][k]==v for k,v in {'weight':'W00','reg':'R00','model':'M00','norm':'N00'}.items())]
    return dict(anchor=ANCHORS[task],scope_n=len(f),errors=int(error.sum()),
                scope_excluded_n=len(frame)-len(f),confusion=confusion_pairs(y,anchor,labels),
                exact_subject_body=conflict(joined.mask(sub.eq('')&body.eq(''),''),y,error),
                exact_joined=conflict((sub+' '+body).str.strip(),y,error),
                exact_body=conflict(body,y,error),frozen_group=conflict(plan.loc[f.index,'group'].astype(str),y,error),
                by_missingness=strata(missing,error),by_subject_length=strata(length_bin(f.subject),error),
                by_body_length=strata(length_bin(f.text),error),by_fold=strata(plan.loc[f.index,'fold'],error),
                by_category=strata(f.category,error),by_ticket_type=strata(f.ticket_type,error),
                ambiguity=ambiguity(scores.loc[f.index],labels,y),
                representation_reference=feature,all_candidate_overlap=comparisons,
                all_candidates_wrong=int(pd.DataFrame({r['id']:predictions[r['id']].loc[f.index].ne(y) for r in records}).all(axis=1).sum()))


def self_test():
    # Synthetic-only tests, no repository or model access.
    y=pd.Series(['0','1','1','2']); a=pd.Series(['0','0','1','1']); b=pd.Series(['1','1','1','2']); e=a.ne(y)
    assert overlap(y,a,b)==dict(both_correct=1,anchor_only_correct=1,challenger_only_correct=2,both_wrong=0,prediction_disagreement=3)
    c=conflict(pd.Series(['same','same','other','']),y,e)
    assert c['conflict_groups']==1 and c['conflict_rows']==2 and c['empirical_majority_disagreements']==1 and c['nonblank_n']==3
    c=confusion_pairs(y,a,['0','1','2']); assert c['pairs'][0]['total']==1 and sum(x['total'] for x in c['pairs'])==2
    assert canonical(pd.Series(['  A\t B ','E\u0301'])).tolist()==['a b','é']
    assert counts(pd.Series([False]*4),e)==dict(n=0,errors=0,error_rate=None)
    d=pd.DataFrame({'predicted':a,'score_semantics':'raw_probability','score_0':[.8,.6,.1,.1],'score_1':[.1,.3,.8,.6],'score_2':[.1,.1,.1,.3]})
    assert sum(v['n'] for v in ambiguity(d,['0','1','2'],y)['top_score_bins'].values())==4
    try:
        ambiguity(d.assign(score_0=2),['0','1','2'],y)
    except ValueError: pass
    else: raise AssertionError('Invalid score accepted')
    # Integrated task scope, grouping, score and overlap fixture with non-numeric IDs.
    f=pd.DataFrame({'id':['a','b','c','d','e'],'subject':['x','x','','q','q'],
        'text':['same','same','different','z','z'],'category':['1','3','4','0','4'],
        'ticket_type':['0','0','0','1','0'],'urgency':['0','1','1','3','2']}).set_index('id',drop=False)
    plan=pd.DataFrame({'fold':[0,0,1,2,2],'group':[0,0,2,3,3]},index=f.index)
    for task in ('EC','EU'):
        labs=LABELS[task]; anchor=ANCHORS[task]
        pp=pd.Series([labs[0],labs[0],labs[1],labs[1],labs[2]],index=f.index)
        sd=pd.DataFrame({'predicted':pp,'score_semantics':'raw_probability'},index=f.index)
        for lab in labs: sd['score_'+lab]=pp.eq(lab).astype(float)
        records=[{'id':anchor,'spec':{'weight':'W03','reg':'R00','model':'M00','norm':'N00'},'metrics':{'macro':.1,'weighted':.1}}]
        report=task_report(f,plan,task,records,{anchor:pp},sd)
        assert report['scope_n']==4 and report['exact_subject_body']['conflict_groups']==1
        assert sum(x['n'] for x in report['by_fold'].values())==4
        assert report['all_candidates_wrong']==report['errors']
        json.dumps(report,allow_nan=False)
    print('R1_SELF_TEST_OK (7 helper checks + 2 integrated task fixtures)')


def run(repo,previous):
    sys.path.insert(0,str(repo))
    from src.ml.shortlist_opt10 import audit_normalization
    from src.ml.baseline96 import safe, read_csv, read_json, digest, new_run, write_json, PINS
    from src.ml.profiles import ENDAVA
    from src.ml.optimization_runs import relpath
    # Reuse complete verification of train pins, manifests, folds and all 81 OOF files.
    preview, rows, meta, frames, plans, _ = audit_normalization(previous,repo)
    f=frames[ENDAVA].set_index('id',drop=False); plan=plans[ENDAVA].set_index('id',drop=False).loc[f.index]
    pred={}; score={}; source_hashes={}
    for r in rows:
        if r['spec']['task'] not in ('EC','EU') and r['id']!=GATE: continue
        path=safe(repo,r['run']+'/candidates/'+r['id']+'/predictions.csv'); d=read_csv(path)
        require(d.id.is_unique and set(d.id)==set(f.index),'Prediction IDs changed')
        d=d.set_index('id').loc[f.index]; require(d.fold.tolist()==plan.fold.astype(str).tolist(),'Prediction folds changed')
        h=digest(path)
        manifest=read_json(safe(repo,r['run']+'/manifest.json'))
        require(h==manifest['files']['candidates/'+r['id']+'/predictions.csv'],'Prediction digest changed')
        pred[r['id']]=d.predicted; source_hashes[r['id']]=h
        if r['id'] in ANCHORS.values(): score[r['id']]=d
    results={t:task_report(f,plan,t,[r for r in rows if r['spec']['task']==t],pred,score[ANCHORS[t]]) for t in ANCHORS}
    type0=f.ticket_type.eq('0'); gate=pred[GATE].eq('0'); urgency_ok=pred[ANCHORS['EU']].eq(f.urgency)
    table=pd.crosstab(f.loc[type0,'category'],f.loc[type0,'urgency']).reindex(columns=LABELS['EU'],fill_value=0)
    results['dependency']={'category_by_urgency_type0':{str(k):{str(c):int(v) for c,v in vals.items()} for k,vals in table.to_dict('index').items()},
                           'gate_anchor':GATE,'type0_n':int(type0.sum()),'missed_applicability':int((type0&~gate).sum()),
                           'false_applicability':int((~type0&gate).sum()),'correct_applicable':int((type0&gate&urgency_ok).sum()),
                           'wrong_urgency':int((type0&gate&~urgency_ok).sum())}
    results['limitations']=['Label conflicts are not verified annotation errors. Frozen lexical groups are not exact equivalence.',
        'Exact field-pair majority disagreement is descriptive on this sample, not a future performance bound.',
        'Representation comparisons do not isolate subject/body causality; no new fit.',
        'Raw probability is not calibrated. No cross-classifier score comparison.',
        'Adaptive train-only diagnostics do not establish independent generalization or semantic model benefit.',
        'No raw text, token strings, IDs, record-level scores or examples are exported.']
    out=new_run(repo,'runs','p097r1'); info=dict(policy=POLICY,source_run=previous,source_manifest_sha256=preview['evidence']['source_manifest_sha256'],
        policy_sha256=digest(Path(__file__).resolve()),fold_hashes=preview['evidence']['fold_hashes'],train_sha256={ENDAVA:PINS[ENDAVA]['train']},
        source_prediction_sha256=source_hashes,verified_oof_candidates=81,new_cv_fits=0,validation_read=False,final_test_read=False,
        verified_legacy_profiles=['polaris-support-v1',ENDAVA],diagnostic_scope=['EC','EU'],deployable=False)
    try:
        write_json(out/'metadata.json',info); write_json(out/'diagnostics.json',results)
        files={n:digest(safe(out,n)) for n in ('metadata.json','diagnostics.json')}
        write_json(out/'status.json',{'status':'completed'}); write_json(out/'manifest.tmp',{'status':'completed','deployable':False,'files':files}); (out/'manifest.tmp').replace(out/'manifest.json')
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    print(json.dumps({'policy':POLICY,'run':relpath(repo,out),'EC_errors':results['EC']['errors'],'EU_errors':results['EU']['errors'],'new_cv_fits':0,'validation_read':False,'final_test_read':False},indent=2)); print('R1_DIAGNOSTICS_OK_NO_FIT')


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--repo',type=Path,default=Path.cwd()); p.add_argument('--previous-run'); p.add_argument('--self-test',action='store_true'); args=p.parse_args()
    if args.self_test: self_test()
    else:
        require(bool(args.previous_run),'--previous-run required'); run(args.repo.resolve(strict=True),args.previous_run)
