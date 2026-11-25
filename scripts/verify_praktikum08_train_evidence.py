"""Check only fixed train/validation against approved 8.10.1 evidence; optional prior hashes.
No raw/holdout read, no data writes, no split regeneration.
"""
import argparse
import hashlib
import json
from pathlib import Path
from inspect_praktikum08_splits import inspect, stats

ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train',required=True,type=Path);p.add_argument('--validation',required=True,type=Path)
    p.add_argument('--expected-train-sha256');p.add_argument('--expected-validation-sha256')
    a=p.parse_args()
    if a.train.resolve()==a.validation.resolve():p.error('Split paths must differ')
    report=json.loads((ROOT/'docs/08-api-storage-ui/review/data-evidence-8.10.1.json').read_text(encoding='utf-8'))
    t,ti,candidates=inspect(a.train,'train');v,vi,_=inspect(a.validation,'validation')
    if ti & vi:raise SystemExit('ID overlap')
    combined={k:stats(t[k]+v[k]) for k in t}
    if combined!=report['combined']:raise SystemExit('Statistics differ from approved report')
    if report['train_example'] not in candidates:raise SystemExit('Selected train evidence differs')
    hashes={k:sha(path) for k,path in [('train',a.train),('validation',a.validation)]}
    verified=bool(a.expected_train_sha256 and a.expected_validation_sha256)
    for k,expected in [('train',a.expected_train_sha256),('validation',a.expected_validation_sha256)]:
        if expected and hashes[k]!=expected.lower():raise SystemExit(f'{k}: prior SHA-256 mismatch')
    print(json.dumps({'counts':{'train':len(ti),'validation':len(vi)},'id_overlap':0,'approved_statistics_match':True,'selected_example_match':True,'sha256':hashes,'provenance_verified_against_prior_hashes':verified,'note':'Without trusted previously recorded hashes, provenance remains open; current hashes are not retrospective evidence.'},indent=2))
if __name__=='__main__':main()
