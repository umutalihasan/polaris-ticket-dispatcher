"""Фиксированный контракт двух full-train artifacts. Никакого fit при import."""
from collections import Counter
import math
from pathlib import PurePosixPath
import re

POLICY='polaris-course-artifact-generation-two-fits-v1'
SPECS={
    'PD':dict(task='PD',feature='F03',weight='W04',reg='R02',model='M00',norm='N00'),
    'PP':dict(task='PP',feature='F03',weight='W03',reg='R00',model='M01',norm='N00')}
TARGETS={'PD':'department','PP':'priority'}
FLAGS=dict(validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False)
SYNTHETIC=dict(subject='Account access request',text='The password reset page does not let me sign in. Please help.')
RUN_PATTERN=r'runs/p097polarisart-\d{8}T\d{6}Z-[a-f0-9]{8}'
TASK_FILES=('attempt.json','worker-started.json','fit-started.json','fit-returned.json','result.json','monitor.json')
OUTPUTS={'plan.json','report.json','metadata.json','reload-smoke.json',
    'models/department.joblib','models/priority.joblib',
    *[f'tasks/{t}/{n}' for t in SPECS for n in TASK_FILES]}
PUBLIC={n for n in OUTPUTS if n.endswith('.json')}

def require(ok,message):
    if not ok: raise ValueError(message)

def candidate_id(spec): return '-'.join(spec[k] for k in ('task','feature','weight','reg','model','norm'))

def validate_configuration(c):
    require(c['policy']==POLICY and c['specs']==SPECS and c['training_authorized'] is True
        and c['manual_execution_authorized'] is True and c['assistant_execution_authorized'] is False,
        'P09 artifact authorization/spec contract')
    require(c['fit_budget']==2 and c['historical_completed_fits']==385 and c['unused_nested_inner_fits']==24
        and c['train']=='data/train.csv' and c['train_rows']==16153 and c['automatic_retry'] is False,
        'P09 artifact fixed budget/train contract')
    require(all(c[k] is False for k in FLAGS),'P09 artifact isolation flags')
    require(c['synthetic_input']==SYNTHETIC and c['resources']==dict(threads=1,timeout_seconds=180,
        rss_limit_bytes=2*1024**3,heartbeat_seconds=10),'P09 artifact resource/smoke contract')
    return c

def safe_name(name):
    p=PurePosixPath(name)
    require(p.parts and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,
        'P09 artifact unsafe path')
    if p.parts[0]=='data': require(name=='data/train.csv','P09 artifact closed/unlisted dataset')
    if p.parts[0] in ('data','runs'):
        require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)',v.lower()) for v in p.parts),
            'P09 artifact closed split path')
    return p

def check_run(ref): require(re.fullmatch(RUN_PATTERN,ref) is not None,'P09 artifact run identity')

def counts_match(labels,expected):
    require(dict(Counter(labels))==expected,'P09 artifact immutable native support mismatch')

def check_frame(frame,c):
    require(list(frame.columns)==['id','subject','text','department','priority']
        and len(frame)==c['train_rows'] and frame.id.is_unique
        and not frame.id.str.strip().eq('').any() and not frame.text.str.strip().eq('').any(),
        'P09 artifact frozen train schema/IDs/size')
    for task in SPECS: counts_match(frame[TARGETS[task]].tolist(),c['label_counts'][task])

def check_attempt(task,attempt,plan):
    require(task in SPECS and attempt['task']==task and attempt['ordinal']==list(SPECS).index(task)+1
        and attempt['candidate']==candidate_id(SPECS[task]) and attempt['run']==plan['run']
        and attempt['fit_budget']==2 and attempt['retry_allowed'] is False,
        'P09 artifact attempt identity/budget')

def snapshot(classes,predictions,scores,semantics):
    require(len(classes)>=2 and len(set(classes))==len(classes) and predictions
        and len(predictions)==len(scores),'P09 artifact score dimensions')
    result=[]
    for pred,row in zip(predictions,scores,strict=True):
        require(len(row)==len(classes) and all(math.isfinite(float(v)) for v in row),'P09 artifact finite score alignment')
        require(pred==classes[max(range(len(row)),key=lambda j:row[j])],'P09 artifact score argmax mismatch')
        if semantics=='raw_probability_not_calibrated':
            require(all(0<=v<=1 for v in row) and abs(math.fsum(row)-1)<=1e-8,'P09 artifact probability contract')
            confidence=max(row)
        else:
            require(semantics=='raw_margin_confidence_null','P09 artifact unknown score semantics')
            confidence=None
        result.append(dict(predicted=pred,confidence=confidence,scores=[float(v) for v in row]))
    return dict(classes=list(classes),score_semantics=semantics,rows=result)

def check_reload(before,after):
    require(before['classes']==after['classes'] and before['score_semantics']==after['score_semantics']
        and len(before['rows'])==len(after['rows']),'P09 artifact reload metadata')
    for a,b in zip(before['rows'],after['rows'],strict=True):
        confidence_ok=(a['confidence'] is None and b['confidence'] is None) or (
            isinstance(a['confidence'],(int,float)) and isinstance(b['confidence'],(int,float))
            and math.isclose(a['confidence'],b['confidence'],rel_tol=0,abs_tol=1e-12))
        require(a['predicted']==b['predicted'] and confidence_ok
            and len(a['scores'])==len(b['scores'])
            and all(abs(x-y)<=1e-12 for x,y in zip(a['scores'],b['scores'],strict=True)),
            'P09 artifact serialization prediction changed')

def logloss(y,classes,scores,weights):
    require(len(y)==len(scores) and y,'P09 artifact CE rows')
    at={label:j for j,label in enumerate(classes)}
    losses=[-math.log(max(float(row[at[label]]),1e-15)) for label,row in zip(y,scores,strict=True)]
    ws=[weights[label] for label in y]
    require(all(math.isfinite(w) and w>0 for w in ws),'P09 artifact CE weights')
    return dict(unweighted_CE_without_L2=math.fsum(losses)/len(y),
        weighted_CE_without_L2=math.fsum(w*v for w,v in zip(ws,losses,strict=True))/math.fsum(ws),
        optimizer_objective_or_epoch_loss_claimed=False)

def apparent_gap(train,oof):
    return dict(train_macro=train['macro'],historical_OOF_macro=oof['macro'],
        train_minus_historical_OOF_macro=train['macro']-oof['macro'],
        comparison='full_train_apparent_vs_historical_adaptive_OOF_not_matched_models',
        overfitting_absence_proven=False,independent_generalization_assessed=False,
        per_epoch_validation_curve_available=False)

def accounting(completed,started):
    require(0<=completed<=started<=2,'P09 artifact fit ledger exceeds approved budget')
    return dict(historical_completed_fits=385,new_completed_fits=completed,
        cumulative_completed_97_fits=385+completed,fit_calls_started=started,fit_budget=2,
        unused_nested_inner_fits=24,new_CV_fits=0,new_encoder_training=0)
