"""Изолированный адаптер Endava. Исходные коды классов сохраняются."""
import hashlib
import io
import json
import tempfile
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from src.text import combine_text

ROOT = Path(__file__).resolve().parents[2]
BASE = Path('data/external/endava-real')
FIELDS = ['title','body','ticket_type','category','sub_category1','sub_category2','business_service','urgency','impact']
COLUMNS = ['id','subject','text',*FIELDS[2:]]
TARGETS = ['category','ticket_type','urgency','impact']
EXPECTED = dict(dataset_id='endava-real-v1', source_doi='10.17632/7pfzrjpct7.1',
                source_member='IT Incidents/all_tickets.csv',
                source_sha256='26ef6f2e5c800371b4d7505070a71e15535c3a7b57c3ac0deb8a4ff8823c64c8',
                source_rows=48549, seed=42, split_percent=[70,20,10], category_min_support=20,
                preprocessing='text-join-v1', threads=1)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def config(root=ROOT):
    c = json.loads((root/'configs/endava-real.json').read_text(encoding='utf-8'))
    if c != EXPECTED:
        raise ValueError('Unexpected Endava configuration')
    return c


def normalized(series):
    return series.str.lower().str.replace(r'\s+', ' ', regex=True).str.strip()


def texts(frame):
    return pd.Series([combine_text(s,t) for s,t in zip(frame.subject,frame.text,strict=True)], index=frame.index, dtype=str)


def counts(series):
    return {str(k):int(v) for k,v in series.value_counts().sort_index().items()}


def read_source(archive, c):
    with zipfile.ZipFile(archive) as z:
        entries = [x for x in z.infolist() if not x.is_dir()]
        if len(entries)!=1 or entries[0].filename!=c['source_member'] or entries[0].file_size>20_000_000:
            raise ValueError('Unexpected archive layout')
        raw=z.read(entries[0])
    if sha(raw)!=c['source_sha256'] or b'\x00' in raw:
        raise ValueError('Unexpected source bytes')
    d=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
    if d.columns.tolist()!=FIELDS or len(d)!=c['source_rows']:
        raise ValueError('Unexpected source schema')
    d=d.rename(columns={'title':'subject','body':'text'})
    d.insert(0,'id',[f'ENDAVA-{i:06d}' for i in range(1,len(d)+1)])
    validate_frame(d)
    if not ((d.ticket_type=='1')==(d.urgency=='3')).all() or not ((d.ticket_type=='1')==(d.impact=='4')).all():
        raise ValueError('Unexpected conditional label relation')
    return d


def validate_frame(d):
    if d.columns.tolist()!=COLUMNS or d.empty or d.isna().any().any():
        raise ValueError('Invalid Endava frame')
    if d.id.duplicated().any() or d.id.str.strip().eq('').any() or d.text.str.strip().eq('').any():
        raise ValueError('Invalid IDs or empty text')
    if normalized(d.text).duplicated().any() or normalized(texts(d)).duplicated().any():
        raise ValueError('Duplicate normalized text')
    if not all(d[f].str.fullmatch(r'[0-9]+').all() for f in FIELDS[2:]):
        raise ValueError('Invalid source labels')


def split(d, c):
    # Rare classes retained only in train, excluded from category benchmark.
    rng=np.random.default_rng(c['seed'])
    groups={k:[] for k in ('train','validation','test')}
    eligible=[]
    for label,g in d.groupby('category',sort=True):
        ids=rng.permutation(g.index.to_numpy())
        n=len(ids)
        if n<c['category_min_support']:
            groups['train'].extend(ids.tolist()); continue
        eligible.append(str(label))
        nv=max(1,n*20//100); nt=max(1,n*10//100)
        groups['validation'].extend(ids[:nv].tolist())
        groups['test'].extend(ids[nv:nv+nt].tolist())
        groups['train'].extend(ids[nv+nt:].tolist())
    frames={k:d.loc[sorted(v)].reset_index(drop=True) for k,v in groups.items()}
    if sum(map(len,frames.values()))!=len(d):
        raise ValueError('Split lost rows')
    guard(frames)
    for f in frames.values():
        if set(f.category)&set(eligible)!=set(eligible) or set(f.ticket_type)!={'0','1'} or set(f.loc[f.ticket_type=='0','urgency'])!={'0','1','2'}:
            raise ValueError('Missing evaluation class')
    return frames, eligible


def guard(frames):
    for f in frames.values(): validate_frame(f)
    for i,a in enumerate(frames.values()):
        for b in list(frames.values())[i+1:]:
            if set(a.id)&set(b.id) or set(normalized(a.text))&set(normalized(b.text)) or set(normalized(texts(a)))&set(normalized(texts(b))):
                raise ValueError('Split intersection')


def prepare(archive, root=ROOT):
    c=config(root); d=read_source(archive,c); frames,eligible=split(d,c)
    base=root/BASE; base.mkdir(parents=True,exist_ok=True); dest=base/'prepared'
    if dest.exists(): raise FileExistsError('Prepared data exists; no overwrite')
    tmp=Path(tempfile.mkdtemp(prefix='.prepare-',dir=base))
    try:
        hashes={}
        for name,f in frames.items():
            p=tmp/(name+'.csv'); f.to_csv(p,index=False,encoding='utf-8',lineterminator='\n'); hashes[name]=sha(p.read_bytes())
        meta=dict(config=c, source_license_reported='CC BY 4.0 (Mendeley record)',
                  source_upstream_byte_identity_verified=False, source_columns=FIELDS,
                  source_id_policy='row ordinal in pinned source, not original ID',
                  rows=len(d), empty_subject=int(d.subject.str.strip().eq('').sum()),
                  empty_text=0, normalized_body_duplicates=0, normalized_join_duplicates=0,
                  lengths={k:{'p50':float(d[k].str.len().quantile(.5)),'p95':float(d[k].str.len().quantile(.95)),'max':int(d[k].str.len().max())} for k in ['subject','text']},
                  category_eligible=eligible, category_excluded=counts(d.loc[~d.category.isin(eligible),'category']),
                  source_counts={k:counts(d[k]) for k in TARGETS},
                  type_urgency_counts=[{'type':a,'urgency':b,'n':int(n)} for (a,b),n in d.groupby(['ticket_type','urgency']).size().items()],
                  splits={k:{'n':len(f),'sha256':hashes[k],'counts':{t:counts(f[t]) for t in TARGETS},'conditional_urgency':counts(f.loc[f.ticket_type=='0','urgency'])} for k,f in frames.items()},
                  split_policy='category-stratified random, rare categories train-only; no source timestamps or event IDs',
                  polaris_data_accessed=False, test_policy='no model reads test.csv before separate final evaluation')
        write_json(tmp/'metadata.json',meta); tmp.rename(dest)
    finally:
        if tmp.exists(): shutil.rmtree(tmp)
    return meta


def load_development(root=ROOT):
    c=config(root); base=root/BASE/'prepared'
    meta=json.loads((base/'metadata.json').read_text(encoding='utf-8'))
    if meta['config']!=c: raise ValueError('Prepared config mismatch')
    frames={}
    for name in ('train','validation'):
        raw=(base/(name+'.csv')).read_bytes()
        if sha(raw)!=meta['splits'][name]['sha256']: raise ValueError('Split hash mismatch')
        f=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
        if len(f)!=meta['splits'][name]['n']: raise ValueError('Split count mismatch')
        frames[name]=f
    guard(frames)
    return frames['train'],frames['validation'],meta
