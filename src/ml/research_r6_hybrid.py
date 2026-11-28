"""R6.4.H fold-local transfer contract, no encoder training."""
import hashlib
import json
import numpy as np
from src.ml.research_r6_preflight import require
from src.ml.research_r6_neural import LABELS, eligible

CANDIDATES=(('R6-H01','EC','R6-FT02','R4-EC04'),('R6-H02','EU','R6-FT04','R4-EU04'))
BUDGET=6
R64='runs/p097r6neural-20261127T143259Z-c788347c'
PIN='ad982647284f6bdf3d2fec7e46e6a0d4f3d802678a1a61cbba67eb490335f309'
POLICY='endava-r6-4-h-supervised-hybrid-v1'

def spec(cid):
    require(cid in {c[0] for c in CANDIDATES},'Unapproved transfer candidate')
    return next(c for c in CANDIDATES if c[0]==cid)

def scopes(task,fold,truth,folds,gate):
    require(task in LABELS and fold in (0,1,2) and set(truth)==set(folds)==set(gate),'scope identity')
    tr=[i for i in truth if folds[i]!=fold and eligible(task,truth[i])]
    ev=[i for i in truth if folds[i]==fold and (eligible(task,truth[i]) or (task=='EU' and gate[i]=='0'))]
    require(tr and ev and not set(tr)&set(ev),'fold isolation')
    return tr,ev

def id_hash(ids):
    return hashlib.sha256(json.dumps(ids,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def checkpoint_path(cid,fold):
    require(fold in (0,1,2),'invalid fold')
    return f'candidates/{spec(cid)[2]}/fold{fold}/checkpoint.safetensors'

def check_checkpoint(cid,fold,result,split,files):
    _,task,ft,_=spec(cid); path=checkpoint_path(cid,fold)
    require(result['candidate']==ft and result['task']==task and result['encoder']=='S02' and result['fold']==fold and result['status']=='completed','checkpoint task/fold mismatch')
    require(result['split']==split and split['task']==task and split['fold']==fold and result['training']['selection_scope']=='inner_group_holdout_only','checkpoint selection provenance')
    require(not any(result[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),'checkpoint scope')
    require(files[path]==result['checkpoint_sha256'],'checkpoint manifest mismatch')
    return files[path]

def validate_array(a,n):
    require(a.dtype==np.float32 and a.shape==(n,768),'embedding shape/dtype')
    for i in range(0,n,512):
        b=a[i:i+512]; norm=np.linalg.norm(b,axis=1)
        require(np.isfinite(b).all() and np.all((norm==0)|np.isclose(norm,1,atol=2e-5)),'embedding finite/norm contract')

def probabilities(value,task,n):
    labels=LABELS[task]; classes=value['classes']; a=np.asarray(value['scores'],dtype=float)
    require(len(classes)==len(labels) and set(classes)==set(labels) and a.shape==(n,len(labels)),'score class contract')
    require(np.isfinite(a).all() and ((a>=0)&(a<=1)).all() and np.allclose(a.sum(1),1,atol=1e-6,rtol=0),'score probability contract')
    require(value['score_semantics']=='raw_probability' and np.array_equal(np.asarray(classes)[a.argmax(1)],value['predictions']),'argmax contract')
    b=a[:,[classes.index(l) for l in labels]]
    require(np.array_equal(np.asarray(labels)[b.argmax(1)],value['predictions']),'canonical argmax mismatch')
    return b

class Budget:
    def __init__(self): self.attempts=[]
    def record(self,cid,fold):
        spec(cid); require(fold in (0,1,2) and (cid,fold) not in self.attempts and len(self.attempts)<BUDGET,'fit budget violation')
        self.attempts.append((cid,fold)); return len(self.attempts)
