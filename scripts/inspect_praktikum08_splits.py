"""Inspect ONLY the already-approved train and validation CSV files.
No split regeneration, raw dataset, test files, network, or writes to repository.
"""
import argparse
import csv
import json
import math
from pathlib import Path

COUNTS = {'train':16153, 'validation':4000}

def inspect(path, split):
    path=path.resolve(strict=True)
    if path.name.lower() not in {f'{split}.csv',f'polaris_{split}.csv',f'{split}_tickets.csv'}:
        raise ValueError(f'{split}: unexpected basename {path.name}; refusing to inspect. Use the existing split file, not raw/holdout.')
    lengths={'subject':[], 'text':[], 'canonical_json_bytes':[]}
    candidates=[]
    ids=set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        fields=set(reader.fieldnames or [])
        body='body' if 'body' in fields else 'text'
        id_key='ticket_id' if 'ticket_id' in fields else 'id'
        department='routing' if 'routing' in fields else 'department'
        if not {'subject',body,id_key,department,'priority'} <= fields:
            raise ValueError(f'{split}: unexpected columns {sorted(fields)}')
        for i,row in enumerate(reader,1):
            if None in row or any(row[k] is None for k in ('subject',body,id_key,department,'priority')):
                raise ValueError(f'{split}: malformed row {i}')
            subject,text=row['subject'],row[body]
            ident=row[id_key]
            if not ident or ident in ids: raise ValueError(f'{split}: missing/duplicate ID at row {i}')
            ids.add(ident)
            lengths['subject'].append(len(subject));lengths['text'].append(len(text))
            lengths['canonical_json_bytes'].append(len(json.dumps({'subject':subject,'text':text},ensure_ascii=False,separators=(',',':')).encode('utf-8')))
            if split=='train' and subject.strip() and text.strip() and '\x00' not in subject+text:
                # Only IDs/lengths by default. Candidate text requires explicit --show-candidates.
                if len(subject)<=60 and len(text)<=180 and len(candidates)<8:
                    candidates.append({'csv_data_row':i,'source_id':ident,'subject':subject,'text':text,'department':row[department],'priority':row['priority']})
    if len(ids)!=COUNTS[split]:raise ValueError(f'{split}: expected {COUNTS[split]}, found {len(ids)}; fixed split not confirmed')
    return lengths, ids, candidates

def stats(values):
    values=sorted(values)
    def pct(p):return values[max(0,math.ceil(len(values)*p)-1)]
    return {'n':len(values),'p50':pct(.5),'p95':pct(.95),'p99':pct(.99),'max':values[-1],'empty':values.count(0)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train',required=True,type=Path)
    p.add_argument('--validation',required=True,type=Path)
    p.add_argument('--show-candidates',action='store_true',help='Display up to 8 short train examples locally for manual privacy review; do not publish without review')
    a=p.parse_args()
    if a.train.resolve()==a.validation.resolve():p.error('train and validation must be separate files')
    t,ti,cs=inspect(a.train,'train'); v,vi,_=inspect(a.validation,'validation')
    if ti & vi:raise ValueError('Train/validation ID overlap; stop')
    combined={k:stats(t[k]+v[k]) for k in t}
    def cap(k,step): return max(step,math.ceil(combined[k]['max']/step)*step)
    subject,text=cap('subject',128),cap('text',1024)
    report={'scope':'fixed train and validation only; no holdout; counts and ID disjointness checked, provenance must be confirmed from existing split artifacts','train':{k:stats(x) for k,x in t.items()},'validation':{k:stats(x) for k,x in v.items()},'combined':combined,'proposed_not_approved':{'max_subject_chars':subject,'max_text_chars':text,'max_request_bytes':math.ceil((12*(subject+text)+1024)/1024)*1024,'rationale':'Round up observed maxima; body includes worst-case ASCII JSON escaping (12 bytes per Unicode code point) and 1024 bytes overhead. Independent HTTP cap; arbitrary additional JSON whitespace can exceed it. Review outliers before adopting.'},'train_candidates':cs if a.show_candidates else [{k:c[k] for k in ('csv_data_row','source_id','department','priority')} for c in cs]}
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
