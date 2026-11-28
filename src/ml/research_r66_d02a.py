"""D02A: только сохранённые probabilities и native labels, без ML библиотек."""
import csv
import math
from collections import Counter

CLASSES=('1','3','4','5','6','7','8','9','11','12')
CANDIDATES=('D01_HYBRID','D01_DIRECT','C03_MLP','C02_LR')
PAIRS=(('D01_HYBRID','C03_MLP'),('D01_HYBRID','C02_LR'),('D01_HYBRID','D01_DIRECT'))
COHORTS=('both_correct','candidate_only_correct','reference_only_correct','both_wrong')
FLAGS=dict(validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False)
COUNTERS=dict(completed_fits=385,unused_nested_inner_fits=24,new_fits=0,new_feature_fits=0,
    model_objects_loaded=0,encoder_forwards=0,optimizer_steps=0,training_started=False)
HEADER=['id','outer_fold','native_fold','scope','predicted','confidence','score_semantics',
    *['score_'+label for label in CLASSES]]

def require(ok,message):
    if not ok: raise ValueError(message)

def probability(values):
    p=tuple(float(v) for v in values)
    require(len(p)==10 and all(math.isfinite(v) and 0<=v<=1 for v in p)
        and abs(math.fsum(p)-1)<=1e-6,'D02A invalid probability vector')
    return p

def predicted(p): return CLASSES[max(range(10),key=lambda j:p[j])]

def read_predictions(stream,ids,fold,native):
    reader=csv.DictReader(stream); require(reader.fieldnames==HEADER,'D02A prediction CSV schema')
    result={}
    for i,row in zip(ids,reader):
        require(row['id']==i and i not in result and int(row['outer_fold'])==fold
            and int(row['native_fold'])==native[i] and native[i]!=fold
            and row['scope']=='inner_holdout' and row['score_semantics']=='raw_probability',
            'D02A prediction identity/native-fold mismatch')
        p=probability([row['score_'+label] for label in CLASSES])
        require(row['predicted']==predicted(p) and abs(float(row['confidence'])-max(p))<1e-12,
            'D02A stored prediction does not match scores')
        result[i]=p
    require(len(result)==len(ids) and next(reader,None) is None,'D02A CSV row coverage/extra rows')
    return result

def check_scopes(tr,iv,fold,native,groups,truth):
    require(tr and iv and len(set(tr))==len(tr) and len(set(iv))==len(iv) and not set(tr)&set(iv),
        'D02A scope IDs overlap/duplicates')
    require(all(i in truth and truth[i] in CLASSES and native[i]!=fold for i in tr+iv),
        'D02A outer-evaluation row or excluded native label in scope')
    require(not {groups[i] for i in tr}&{groups[i] for i in iv},'D02A group leakage')

def metrics(ids,truth,scores,weights):
    cm=[[0]*10 for _ in CLASSES]; loss=[]; sw=[]
    for i in ids:
        j=CLASSES.index(truth[i]); p=scores[i]; k=CLASSES.index(predicted(p)); cm[j][k]+=1
        w=weights[truth[i]]; require(math.isfinite(w) and w>0,'D02A invalid W03 weight')
        loss.append(w*-math.log(max(p[j],1e-15))); sw.append(w)
    per=[]
    for j,label in enumerate(CLASSES):
        tp=cm[j][j]; support=sum(cm[j]); fp=sum(row[j] for row in cm)-tp; fn=support-tp
        per.append(dict(label=label,support=support,tp=tp,fp=fp,fn=fn,
            f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0))
    n=len(ids); require(n>0,'D02A empty evaluation')
    return dict(rows=n,confusion_matrix=cm,per_class=per,
        macro=math.fsum(p['f1'] for p in per)/10,
        weighted=math.fsum(p['f1']*p['support'] for p in per)/n,
        accuracy=sum(cm[j][j] for j in range(10))/n,
        weighted_CE_without_L2=math.fsum(loss)/math.fsum(sw))

def verify_metrics(current,stored):
    m=stored['metrics']
    require(m['labels']==list(CLASSES) and current['rows']==m['n']
        and current['confusion_matrix']==m['confusion_matrix'],'D02A persisted confusion matrix mismatch')
    for key in ('macro','weighted','accuracy'):
        require(math.isclose(current[key],m[key],rel_tol=0,abs_tol=1e-12),'D02A metric mismatch: '+key)
    for a,b in zip(current['per_class'],m['per_class']):
        require(all(a[k]==b[k] for k in ('label','support','tp','fp','fn'))
            and math.isclose(a['f1'],b['f1'],rel_tol=0,abs_tol=1e-12),'D02A per-class mismatch')
    require(math.isclose(current['weighted_CE_without_L2'],stored['weighted_CE_without_L2'],
        rel_tol=1e-9,abs_tol=1e-10),'D02A stored natural weighted CE mismatch')

def cohort(truth,candidate,reference):
    a=candidate==truth; b=reference==truth
    return 'both_correct' if a and b else 'candidate_only_correct' if a else 'reference_only_correct' if b else 'both_wrong'

def score_info(p,label):
    j=CLASSES.index(label); order=sorted(range(10),key=lambda k:(-p[k],k))
    return dict(predicted=predicted(p),confidence=max(p),true_probability=p[j],
        true_rank=order.index(j)+1,true_margin=p[j]-max(p[k] for k in range(10) if k!=j))

def distribution(values):
    a=sorted(values)
    if not a: return dict(n=0,mean=None,p10=None,median=None,p90=None)
    def q(v):
        at=(len(a)-1)*v; lo=math.floor(at); hi=math.ceil(at)
        return a[lo]+(a[hi]-a[lo])*(at-lo)
    return dict(n=len(a),mean=math.fsum(a)/len(a),p10=q(.1),median=q(.5),p90=q(.9))

def diagnostics(ids,truth,scores):
    items=[score_info(scores[i],truth[i]) for i in ids]
    return dict(true_probability=distribution([v['true_probability'] for v in items]),
        true_margin=distribution([v['true_margin'] for v in items]),
        confidence=distribution([v['confidence'] for v in items]),
        true_rank_histogram=dict(sorted(Counter(str(v['true_rank']) for v in items).items())),
        true_in_top2=sum(v['true_rank']<=2 for v in items),
        top2_is_descriptive_only_no_routing_policy=True)

def paired(ids,truth,groups,candidate,reference):
    counts={k:[] for k in COHORTS}
    for i in ids: counts[cohort(truth[i],predicted(candidate[i]),predicted(reference[i]))].append(i)
    require(sum(map(len,counts.values()))==len(ids),'D02A cohort partition')
    return dict(n=len(ids),unique_groups=len({groups[i] for i in ids}),
        candidate_net_correct_gain=len(counts['candidate_only_correct'])-len(counts['reference_only_correct']),
        prediction_disagreements=sum(predicted(candidate[i])!=predicted(reference[i]) for i in ids),
        cohorts={key:dict(rows=len(values),unique_groups=len({groups[i] for i in values}),
            candidate=diagnostics(values,truth,candidate),reference=diagnostics(values,truth,reference))
            for key,values in counts.items()})

def private_case(i,fold,native,groups,truth,predictions):
    row=dict(id=i,group=groups[i],outer_fold=fold,native_fold=native[i],native_label=truth[i])
    for candidate in CANDIDATES:
        row.update({candidate+'_'+k:v for k,v in score_info(predictions[candidate][i],truth[i]).items()})
    for candidate,reference in PAIRS:
        row[candidate+'_vs_'+reference]=cohort(truth[i],predicted(predictions[candidate][i]),predicted(predictions[reference][i]))
    return row
