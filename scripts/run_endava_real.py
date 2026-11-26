"""Запуск 9.4-9.5 для Endava. Test и Polaris не открываются."""
import argparse
import datetime as dt
import json
import platform
import subprocess
import uuid
import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits
from src.ml.endava_data import ROOT,BASE,load_development,write_json,sha
from src.ml.endava_experiment import run


def main():
    argparse.ArgumentParser().parse_args()
    train,valid,meta=load_development(); eligible=meta['category_eligible']
    directory=ROOT/BASE/'runs'/('e09-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]); directory.mkdir(parents=True,exist_ok=False)
    write_json(directory/'status.json',{'status':'running'})
    try:
        with threadpool_limits(limits=1):
            metrics,details,predictions,errors=run(train,valid,eligible)
        files=['src/text.py','src/ml/training.py','src/ml/evaluation.py','src/ml/department.py','src/ml/classifiers.py','src/ml/classification_metrics.py','src/ml/endava_data.py','src/ml/endava_experiment.py','scripts/run_endava_real.py','scripts/prepare_endava_real.py','scripts/audit_endava_real.py','configs/endava-real.json']
        head=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
        result=dict(run_id=directory.name,dataset_id=meta['config']['dataset_id'],source_sha256=meta['config']['source_sha256'],dev_split_hashes={k:meta['splits'][k]['sha256'] for k in ('train','validation')},
                    category_eligible=eligible,category_excluded=meta['category_excluded'],environment=dict(python=platform.python_version(),platform=platform.platform(),pandas=pd.__version__,numpy=np.__version__,sklearn=sklearn.__version__),git_head=head.stdout.strip() if head.returncode==0 else None,
                    source_hashes={f:sha((ROOT/f).read_bytes()) for f in files},metrics=metrics,diagnostics=details,audit=None,polaris_data_accessed=False,endava_test_read=False,deployable=False)
        pd.DataFrame(metrics).to_csv(directory/'validation.csv',index=False); predictions.to_csv(directory/'predictions.csv',index=False); errors.to_csv(directory/'category-errors.csv',index=False)
        pd.DataFrame([dict(model=k,**r) for k,v in details.items() for r in v['per_class']]).to_csv(directory/'per-class.csv',index=False)
        write_json(directory/'metadata.json',result); write_json(directory/'status.json',{'status':'completed'})
        print(json.dumps(dict(run_directory=str(directory.relative_to(ROOT)),**result),indent=2,ensure_ascii=False))
    except BaseException:
        write_json(directory/'status.json',{'status':'failed'}); raise

if __name__=='__main__': main()
