"""Чистые контракты D01: бюджет, метрики, область экспорта. Без обучения."""
import math
import numpy as np

POLICY='endava-r66-d01-ce-supcon-aux16-v1'
CLASSES=('1','3','4','5','6','7','8','9','11','12')
FLAGS=dict(validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False)
STAGES=('encoder','hybrid')
TOP_FILES={'plan.json','report.json'}
FOLD_FILES={
 'scope.json','auxiliary.npz',
 'encoder-ticket.json','encoder-worker.log','encoder-started.json','encoder-result.json',
 'encoder-resources.json','encoder-inner-predictions.csv','checkpoint.safetensors','training-progress.jsonl',
 'extraction-ticket.json','extraction-worker.log','extraction-started.json','extraction-result.json',
 'extraction-resources.json','embeddings.npy',
 'hybrid-ticket.json','hybrid-worker.log','hybrid-started.json','hybrid-result.json',
 'hybrid-resources.json','hybrid-model.joblib','hybrid-inner-predictions.csv'
}
EPOCH_FILES={'training-state.safetensors','state.json','receipt.json','metrics.json','restoration.json'}

def require(condition,message):
    if not condition: raise ValueError(message)

class Budget:
    def __init__(self): self.attempts=[]
    def record(self,stage,fold):
        expected=[(s,f) for f in (0,1,2) for s in STAGES]
        require(type(fold) is int and len(self.attempts)<6
                and (stage,fold)==expected[len(self.attempts)],'D01 fit order/duplicate/budget')
        self.attempts.append((stage,fold))
        return len(self.attempts)

def counters(epoch,rows,steps,aux,next_draw=0,pending=False):
    require(type(epoch) is int and 1<=epoch<=3 and type(rows) is int and rows>0,
            'D01 epoch scope')
    require(type(steps) is int and type(aux) is int and steps==epoch*math.ceil(rows/32)
            and aux==steps//16 and next_draw==0 and pending is False,
            'D01 epoch/cursor/partial batch mismatch')

def probabilities(scores,n):
    a=np.asarray(scores,dtype=np.float64)
    require(a.shape==(n,10) and np.isfinite(a).all() and ((a>=0)&(a<=1)).all()
            and np.allclose(a.sum(1),1,rtol=0,atol=1e-6),'D01 score contract')
    return a

def score_stats(ids,scores,truth,weights):
    from src.ml.research_r6_neural import metrics
    a=probabilities(scores,len(ids))
    y=np.asarray([CLASSES.index(truth[i]['category']) for i in ids],dtype=np.int64)
    sw=np.asarray([weights[truth[i]['category']] for i in ids],dtype=np.float64)
    require(np.isfinite(sw).all() and (sw>0).all(),'D01 evaluation weights')
    true=a[np.arange(len(ids)),y]; losses=-np.log(np.clip(true,1e-15,1.))
    return dict(rows=len(ids),weighted_CE_without_L2=float(sw@losses/sw.sum()),
        W03_objective_CE_per_natural_row=float(sw@losses/len(ids)),
        unweighted_CE_without_L2=float(losses.mean()),
        true_probabilities_below_floor=int((true<1e-15).sum()),
        metrics=metrics(y,a.argmax(1),CLASSES))

def all_outputs():
    names=set(TOP_FILES)
    for f in (0,1,2):
        prefix=f'fold{f}/'
        names.update(prefix+n for n in FOLD_FILES)
        for e in (1,2,3): names.update(prefix+f'epoch{e}/'+n for n in EPOCH_FILES)
    return names

def public_json_outputs():
    names={'plan.json','report.json'}
    for f in (0,1,2):
        names.update(f'fold{f}/'+n for n in ('encoder-result.json','extraction-result.json',
            'hybrid-result.json','encoder-resources.json','extraction-resources.json','hybrid-resources.json'))
        for e in (1,2,3):
            names.update(f'fold{f}/epoch{e}/'+n for n in ('metrics.json','restoration.json'))
    require('fold0/scope.json' not in names,'Private scope export')
    return names
