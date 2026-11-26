"""Независимый повторный аудит завершенного запуска, без Test."""
import argparse
import json
import uuid
import re
import pandas as pd
from threadpoolctl import threadpool_limits
from src.ml.endava_data import ROOT,BASE,load_development,sha,write_json
from src.ml.endava_experiment import audit


def main():
    p=argparse.ArgumentParser(); p.add_argument('--run-id',required=True); args=p.parse_args()
    if not re.fullmatch(r'e09-\d{8}T\d{6}Z-[0-9a-f]{8}',args.run_id): raise ValueError('Invalid run ID')
    path=ROOT/BASE/'runs'/args.run_id
    if json.loads((path/'status.json').read_text(encoding='utf-8'))['status']!='completed': raise ValueError('Run incomplete')
    m=json.loads((path/'metadata.json').read_text(encoding='utf-8')); tr,va,meta=load_development()
    if m['dev_split_hashes']!={k:meta['splits'][k]['sha256'] for k in ('train','validation')}: raise ValueError('Split changed')
    for f,h in m['source_hashes'].items():
        if sha((ROOT/f).read_bytes())!=h: raise ValueError('Source changed')
    stored=pd.read_csv(path/'predictions.csv',dtype=str,keep_default_na=False)
    with threadpool_limits(limits=1): result=audit(tr,va,meta['category_eligible'],stored)
    result.update(run_id=args.run_id,source_hashes_match=True,endava_test_read=False,polaris_data_accessed=False)
    out=ROOT/BASE/'runs'/('audit-'+args.run_id+'-'+uuid.uuid4().hex[:8]); out.mkdir(exist_ok=False)
    write_json(out/'audit.json',result); print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=='__main__': main()
