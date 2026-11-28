"""Один CPU full-train fit на child; вызывается только из sealed attempt."""
import os
import time
import warnings
from src.ml.polaris_artifact_contract import (SPECS,TARGETS,FLAGS,SYNTHETIC,require,
    candidate_id,check_attempt,check_frame,snapshot,check_reload,logloss,apparent_gap)
from src.ml.polaris_artifact_io import (ROOT,path,load,dump,digest,sources,preflight)

def work(c,task,ref):
    require(task in SPECS and os.environ.get('P09_ARTIFACT_CHILD')=='1','P09 artifact parent-supervised worker required')
    # Verify without importing project data loaders or fitting anything.
    ss=preflight(c,False); plan=load(path(ref+'/plan.json')); claim=load(path(c['claim']))
    require(plan['policy']==c['policy'] and claim['run']==ref and plan['run']==ref
        and claim['plan_sha256']==digest(path(ref+'/plan.json')) and plan['source_sha256']==ss
        and plan['input_sha256']==c['input_sha256'],'P09 artifact worker plan/claim lineage')
    folder=ROOT/ref/'tasks'/task; attempt=load(path(ref+f'/tasks/{task}/attempt.json'))
    check_attempt(task,attempt,plan)
    if task=='PP':
        prior=load(path(ref+'/tasks/PD/result.json')); monitor=load(path(ref+'/tasks/PD/monitor.json'))
        require(prior['status']=='completed' and monitor['status']=='ok','P09 artifact first fit not complete; stop')
    dump(folder/'worker-started.json',dict(run=ref,task=task,pid=os.getpid(),retry_allowed=False,**FLAGS))

    # Matplotlib is an indirect historical factory import. Parent confines MPL/TEMP
    # support files to this run; no user cache initialization outside the run.
    import numpy as np
    import pandas as pd
    import joblib
    import psutil
    from threadpoolctl import threadpool_limits
    from sklearn.exceptions import ConvergenceWarning
    from src.ml.optimization import Candidate,pipeline_factory,task_metrics

    require(digest(path(c['train']))==c['input_sha256'][c['train']],'P09 artifact train changed before read')
    frame=pd.read_csv(path(c['train']),dtype=str,keep_default_na=False,encoding='utf-8-sig')
    check_frame(frame,c)
    x=frame[['subject','text']].copy(); y=frame[TARGETS[task]].to_numpy()
    model,kwargs,weights=pipeline_factory(Candidate(**SPECS[task]),y)
    require(set(kwargs)==(set() if task=='PD' else {'classifier__sample_weight'}),'P09 artifact fit kwargs contract')
    if task=='PP':
        require(np.allclose(kwargs['classifier__sample_weight'],[weights[v] for v in y],rtol=0,atol=0)
            and abs(float(np.mean(kwargs['classifier__sample_weight']))-1)<1e-12,'P09 artifact historical W03 exposure')
    dump(folder/'fit-started.json',dict(run=ref,task=task,candidate=candidate_id(SPECS[task]),
        fit_call_ordinal=attempt['ordinal'],train_rows=len(frame),features=['subject','text'],
        train_sha256=c['input_sha256'][c['train']],time_utc=__import__('datetime').datetime.now(
            __import__('datetime').timezone.utc).isoformat(),**FLAGS))
    print('P09_ARTIFACT_TRAINING',task,'rows',len(frame),'candidate',candidate_id(SPECS[task]),flush=True)
    with threadpool_limits(limits=1):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always'); begin=time.perf_counter()
            model.fit(x,y,**kwargs)  # Exactly one fit call per worker, no retry.
            elapsed=time.perf_counter()-begin
        convergence=any(issubclass(w.category,ConvergenceWarning) for w in caught)
        dump(folder/'fit-returned.json',dict(run=ref,task=task,candidate=candidate_id(SPECS[task]),
            fit_call_returned=True,fit_seconds=elapsed,convergence_warning=convergence,
            warning_categories=[w.category.__name__ for w in caught],
            optimizer_iterations=np.asarray(model['classifier'].n_iter_).reshape(-1).tolist(),**FLAGS))
        require(not convergence,'P09 artifact convergence warning; completed fit preserved, no automatic retuning')
        predictions=model.predict(x)
        metrics=task_metrics(task,y,predictions)
        classes=[str(v) for v in model.classes_]
        require(set(classes)==set(c['label_counts'][task]),'P09 artifact learned class coverage')
        if task=='PD':
            train_scores=model.predict_proba(x)
            loss=logloss(y.tolist(),classes,train_scores.tolist(),weights)
            semantics='raw_probability_not_calibrated'
        else:
            train_scores=model.decision_function(x)
            signs=np.where(np.asarray(y)[:,None]==np.asarray(classes)[None,:],1.,-1.)
            per_row=np.square(np.maximum(0.,1.-signs*train_scores)).sum(axis=1)
            ws=np.array([weights[v] for v in y],dtype=np.float64)
            loss=dict(weighted_mean_OvR_squared_hinge_sum_over_classes_without_L2=float(np.dot(ws,per_row)/ws.sum()),
                optimizer_objective_or_epoch_loss_claimed=False,not_comparable_to_cross_entropy=True)
            semantics='raw_margin_confidence_null'
        # Check score order/finiteness, then discard record-level train diagnostics.
        snapshot(classes,predictions.tolist(),train_scores.tolist(),semantics)
        del train_scores
        smoke=pd.DataFrame([SYNTHETIC],columns=['subject','text'])
        def predict(m):
            scores=m.predict_proba(smoke) if task=='PD' else m.decision_function(smoke)
            return snapshot([str(v) for v in m.classes_],m.predict(smoke).tolist(),scores.tolist(),semantics)
        before=predict(model)
        target=path(ref+'/models/'+TARGETS[task]+'.joblib',False)
        with target.open('xb') as stream: joblib.dump(model,stream,compress=3)
        pin=digest(target)
        # Only the artifact produced by this worker, never historical pickle input.
        require(digest(target)==pin,'P09 artifact new model changed before reload')
        restored=joblib.load(target); after=predict(restored); check_reload(before,after)
        require(digest(target)==pin,'P09 artifact new model changed after reload')
        result=dict(status='completed',run=ref,task=task,target=TARGETS[task],candidate=candidate_id(SPECS[task]),
            spec=SPECS[task],train_rows=len(frame),train_label_counts=c['label_counts'][task],
            train_sha256=c['input_sha256'][c['train']],feature_columns=['subject','text'],
            classes=classes,classifier_params=model['classifier'].get_params(deep=False),
            class_weights=weights,sample_weights_used=task=='PP',
            feature_policy=c['feature_policy'],score_semantics=semantics,
            score_calibration_performed=False,train_metrics=metrics,train_loss_diagnostic=loss,
            historical_train_OOF_metrics=c['historical_OOF'][task],
            apparent_generalization_gap=apparent_gap(metrics,c['historical_OOF'][task]),
            model_path='models/'+TARGETS[task]+'.joblib',model_sha256=pin,model_bytes=target.stat().st_size,
            synthetic_reload_smoke=dict(source='authored_synthetic_input_without_ground_truth',
                before=before,after=after,matched=True,formal_slide19_validation_check=False),
            resources=dict(fit_seconds=elapsed,observed_OS_peak_RSS_bytes=int(getattr(psutil.Process().memory_info(),
                'peak_wset',0)),threads=1),fitted_feature_pipelines=1,new_classifier_fits=1,
            independent_acceptance_assessed=False,**FLAGS)
        require(digest(path(c['train']))==c['input_sha256'][c['train']] and sources(c)==ss,
            'P09 artifact immutable source/train changed during fit')
        dump(folder/'result.json',result)
    print('P09_ARTIFACT_WORKER_COMPLETE',task,'train_macro',metrics['macro'],
        'historical_OOF_macro',c['historical_OOF'][task]['macro'],'synthetic_reload',True,flush=True)
