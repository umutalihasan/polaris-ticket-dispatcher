"""Manual R6.6.A preparation and human-review aggregation. No training modes."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
from uuid import uuid4

sys.dont_write_bytecode = True
from src.ml.research_r6_preflight import (
    require, safe, verified, digest, load, read_csv, train_index, folds_index, column,
)
from src.ml.research_r66_review import (
    POLICY, LABELS, MODELS, FIELDS, CHOICES, selection, template, aggregate, render_html, summary_name,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'configs/praktikum09-r66-review.json'
CLAIM = 'runs/p097r66review-claim-v1.json'
RECEIPT = 'runs/p097r66review-prepared-v1.json'
RUN_PREFIX = 'p097r66review'
TRAIN = 'data/external/endava-real/prepared/train.csv'
OLD_CONFIG = 'configs/praktikum09-r6-preflight.json'
SOURCES = (CONFIG,'src/ml/research_r66_review.py','scripts/prepare_praktikum09_r66_review.py',
           'src/ml/research_r6_preflight.py')
PREPARED_FILES = {'plan.json','preparation-summary.json','review-input.jsonl','review-template.csv','review.html'}
FLAGS = dict(new_cv_fits=0,new_classifier_fits=0,new_encoder_training=0,new_benchmark_fits=0,
             new_model_predictions=0,validation_read=False,final_test_read=False,
             freeze_authorized=False,deployable=False)
PINS = {
    'r65':('runs/p097r65hier-20261127T165039Z-93f4a33b','0e826be93078724a655673f722c8fa2390bc322c303c0c7f000b7d46023b9841'),
    'hybrid':('runs/p097r6hybrid-20261127T153849Z-517c522f','635e03eee52d33d5d659a6522f4574350862bdd7d6e62d9ebb0efb06c385d2ea'),
    'r4':('runs/p097r4-20261127T082851Z-71d5ebd9','644102a7c682579842c47022c56bcd0a1d30e00ac136e84175578bc7ad2bfc62'),
    'r63':('runs/p097r6asym-20261127T140238Z-2f5743fb','81fbb0697e71a762bc63b72b9535c073583c9df66d305c6dc6966443b3806cc4'),
}


def guard(writes, allow_train):
    data = (ROOT/'data').resolve(); train = (ROOT/TRAIN).resolve(); runs = (ROOT/'runs').resolve()
    def hook(event,args):
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            if Path(os.fsdecode(args[0])).resolve().is_relative_to(data):
                raise PermissionError('R66 DATA ENUMERATION BLOCKED')
        if event != 'open' or not isinstance(args[0],(str,bytes,os.PathLike)):
            return
        p = Path(os.fsdecode(args[0])).resolve()
        flags = args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing = bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if p.is_relative_to(data) and (p != train or writing or not allow_train):
            raise PermissionError('R66 DATA ACCESS BLOCKED')
        if writing and p.is_relative_to(runs) and not any(p.is_relative_to(w) for w in writes):
            raise PermissionError('R66 HISTORICAL RUN WRITE BLOCKED')
    sys.addaudithook(hook)


def dump(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)
        f.write('\n')


def source_hashes():
    return {n:digest(safe(ROOT,n)) for n in SOURCES}


def config():
    c = load(safe(ROOT,CONFIG))
    require(c['policy'] == POLICY and c['control_quota'] == 12 and c['mixed_group_limit'] == 20
            and c['max_unique_rows'] == 268, 'fixed review selection drift')
    require(c['historical_completed_fits'] == 361 and c['unused_nested_inner_fits'] == 24, 'accounting drift')
    require(c['cpu_python'] == sys.version.split()[0] == '3.15.2', 'use original CPU .venv Python 3.15.2')
    require(c['preflight_config_sha256'] == 'd48435685de9bbb3241d37db350083e5143f7065a322b890748a0e64f989c3cd'
            and c['preflight_helper_sha256'] == '4fcb5ded480cead26e39d3034d7e3cbc363659cd27575c56280d06a3d7ff790b',
            'legacy source pins')
    verified(ROOT,OLD_CONFIG,c['preflight_config_sha256'])
    verified(ROOT,'src/ml/research_r6_preflight.py',c['preflight_helper_sha256'])
    for tag,pin in PINS.items():
        require((c[tag+'_run'],c[tag+'_manifest_sha256']) == pin, 'historical anchor drift')
    return c


def historical_manifest(c,tag):
    m = load(verified(ROOT,c[tag+'_run']+'/manifest.json',c[tag+'_manifest_sha256']))
    require(m['status'] == 'completed' and m['deployable'] is False and isinstance(m['files'],dict), 'historical completion')
    return m['files']


def hard_predictions(run,files,name,truth,folds):
    headers, rows = read_csv(verified(ROOT,run+'/'+name,files[name]))
    require({'id','fold','predicted','score_semantics'} <= set(headers), 'historical prediction schema')
    out = {}
    for row in rows:
        i = row['id']
        require(i in truth and i not in out and int(row['fold']) == folds[i], 'historical prediction ID/fold')
        require(row['predicted'] in LABELS and row['score_semantics'] == 'raw_probability', 'historical label/score semantics')
        out[i] = row['predicted']
    return out


def prepare_inputs(c):
    old = load(safe(ROOT,OLD_CONFIG))
    require(old['train_path'] == TRAIN and old['train_sha256'] ==
            '4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9'
            and old['fold_sha256'] == 'ca716dfb75823ce1884ffd4d799cd0e744110c8bf307a629aeff4aef497b4715', 'train/fold contract')
    rm = historical_manifest(c,'r65')
    r65 = load(verified(ROOT,c['r65_run']+'/report.json',rm['report.json']))
    require(r65['cumulative_completed_97_fits'] == 361 and r65['completed_new_classifier_fits'] == 6
            and r65['unused_nested_inner_fits'] == 24, 'R6.5 accounting')
    require(not any(r65[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')), 'R6.5 scope')
    path = verified(ROOT,TRAIN,old['train_sha256'])
    truth = train_index(path,old); _, rows = read_csv(path); data = {r['id']:r for r in rows}
    path = verified(ROOT,old['fold_path'],old['fold_sha256'])
    folds,ng = folds_index(path,truth); headers,rows = read_csv(path)
    ik = column(headers,('id','row_id','ticket_id'))
    gk = column(headers,('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
    groups = {r[ik]:r[gk] for r in rows}
    require(ng == 32443 and list(data) == list(truth), 'train/group identity')
    eligible = {i for i in truth if truth[i][0] in LABELS}
    predictions = {}
    for tag,cid in (('r4','R4-EC04'),('r63','R6-A02')):
        files = historical_manifest(c,tag)
        p = hard_predictions(c[tag+'_run'],files,f'candidates/{cid}/predictions.csv',truth,folds)
        require(set(p) == set(truth), 'historical full train coverage')
        predictions[cid] = {i:p[i] for i in truth if i in eligible}
    files = historical_manifest(c,'hybrid'); p = {}
    for fold in range(3):
        part = hard_predictions(c['hybrid_run'],files,f'candidates/R6-H01/fold{fold}/predictions.csv',truth,folds)
        require(not set(p) & set(part) and all(folds[i] == fold for i in part), 'H01 fold coverage')
        p.update(part)
    require(set(p) == eligible, 'H01 category coverage')
    predictions['R6-H01'] = p
    records,pairs,public = selection(truth,folds,groups,predictions,c['control_quota'],c['mixed_group_limit'])
    require(public['eligible_rows'] == 33986 and public['frozen_groups'] == 32434
            and public['mixed_label_groups'] == 70 and public['rows_in_mixed_label_groups'] == 850,
            'historical category/group audit parity')
    require(all(public['cohorts']['all_ec'+lab]['selected'] == n for lab,n in (('1',51),('3',97),('12',32))),
            'rare class cohort counts')
    require(len(records) <= 268, 'selection size cap')
    shared = {lab:sum(truth[i][0] == lab and all(p[i] != lab for p in predictions.values()) for i in eligible)
              for lab in ('1','3','12')}
    require(shared == {'1':44,'3':65,'12':9}, 'historical shared-error parity')
    public['shared_errors'] = shared
    identity = [dict(id=r['id'],category=r['category'],cohorts=r['cohorts'],pair_ids=r['pair_ids']) for r in records]
    selection_sha = hashlib.sha256(json.dumps(identity,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    plan = dict(policy=POLICY,stage='R6.6.A',source_sha256=source_hashes(),python=sys.version.split()[0],
                train_sha256=old['train_sha256'],fold_sha256=old['fold_sha256'],
                historical_manifest_sha256={c[t+'_run']:c[t+'_manifest_sha256'] for t in PINS},
                selection_sha256=selection_sha,selection=public,annotation_choices=CHOICES,
                mutable_annotation_file='review.csv',
                completed_97_fits=361,unused_nested_inner_fits=24,train_read=True,**FLAGS)
    for r in records:
        r.update(subject=data[r['id']]['subject'],text=data[r['id']]['text'])
    return plan,records,pairs


def run_path(ref):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r66review-\d{8}T\d{6}Z-[a-f0-9]{8}',ref), 'review run path')
    path = ROOT/ref; st = path.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode)
            and not getattr(st,'st_file_attributes',0)&0x400 and path.resolve().is_relative_to(ROOT), 'review run identity')
    return path


def read_records(run):
    path = safe(run,'review-input.jsonl')
    with path.open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def verify_preparation():
    claim = load(safe(ROOT,CLAIM)); receipt = load(safe(ROOT,RECEIPT))
    require(claim['policy'] == receipt['policy'] == POLICY and claim['run'] == receipt['run'], 'review claim identity')
    run = run_path(claim['run'])
    manifest = load(verified(run,'manifest.json',receipt['manifest_sha256']))
    require(manifest['status'] == 'completed' and manifest['deployable'] is False
            and set(manifest['files']) == PREPARED_FILES, 'review manifest contract')
    for name,pin in manifest['files'].items():
        verified(run,name,pin)
    plan = load(safe(run,'plan.json'))
    require(plan['source_sha256'] == claim['source_sha256'] == source_hashes(), 'review source drift')
    require(plan['completed_97_fits'] == 361 and plan['unused_nested_inner_fits'] == 24, 'review accounting')
    require(all(plan[k] == v for k,v in FLAGS.items()), 'zero-fit/access flags')
    return run,plan,receipt


def write_csv(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f,fieldnames=FIELDS,quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)


def create_review(plan,records,pairs,writes):
    require(not (ROOT/CLAIM).exists() and not (ROOT/RECEIPT).exists(), 'review already claimed; preserve it')
    base = ROOT/'runs'; st = base.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode)
            and not getattr(st,'st_file_attributes',0)&0x400, 'runs parent identity')
    run = base/(RUN_PREFIX+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8])
    run.mkdir(exist_ok=False)
    writes.extend((run.resolve(),(ROOT/CLAIM).resolve(),(ROOT/RECEIPT).resolve()))
    dump(ROOT/CLAIM,dict(policy=POLICY,run=run.relative_to(ROOT).as_posix(),source_sha256=plan['source_sha256'],**FLAGS))
    dump(run/'plan.json',plan)
    dump(run/'preparation-summary.json',dict(policy=POLICY,status='prepared_not_human_reviewed',
         selection=plan['selection'],annotation_choices=CHOICES,completed_97_fits=361,unused_nested_inner_fits=24,**FLAGS))
    with (run/'review-input.jsonl').open('x',encoding='utf-8',newline='\n') as f:
        for record in records:
            f.write(json.dumps(record,ensure_ascii=False,allow_nan=False)+'\n')
    initial = template(records)
    write_csv(run/'review-template.csv',initial)
    write_csv(run/'review.csv',initial)
    with (run/'review.html').open('x',encoding='utf-8',newline='\n') as f:
        f.write(render_html(records,pairs))
    require(source_hashes() == plan['source_sha256'], 'source drift during preparation')
    files = {n:digest(safe(run,n)) for n in sorted(PREPARED_FILES)}
    dump(run/'manifest.json',dict(status='completed',kind='review_preparation',deployable=False,files=files))
    pin = digest(safe(run,'manifest.json'))
    dump(ROOT/RECEIPT,dict(policy=POLICY,run=run.relative_to(ROOT).as_posix(),manifest_sha256=pin,**FLAGS))
    print(json.dumps(dict(run=run.relative_to(ROOT).as_posix(),manifest_sha256=pin,
                          selected_rows=len(records),private_html=str(run/'review.html'),
                          editable_csv=str(run/'review.csv'),new_fits=0),indent=2))
    print('R66_REVIEW_PREPARED_NO_FIT',flush=True)


def csv_rows(raw):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    require(reader.fieldnames is not None and len(reader.fieldnames) == len(FIELDS)
            and set(reader.fieldnames) == set(FIELDS), 'annotation CSV headers')
    return list(reader)


def summarize(name,writes):
    run,plan,receipt = verify_preparation()
    name = summary_name(name); base = name[:-5]
    snapshot_name = base+'.annotations.csv'; manifest_name = base+'.manifest.json'
    require(not any((run/n).exists() for n in (name,snapshot_name,manifest_name)), 'summary exists; use a new version name')
    raw = safe(run,'review.csv').read_bytes()
    report = aggregate(read_records(run),csv_rows(raw))
    report.update(policy=POLICY,run=run.relative_to(ROOT).as_posix(),
                  preparation_manifest_sha256=receipt['manifest_sha256'],
                  annotations_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=source_hashes(),
                  completed_97_fits=361,unused_nested_inner_fits=24,train_file_read=False,
                  excluded_from_public_summary=['ticket IDs','subject','text','notes','semantics_source'],**FLAGS)
    writes.append(run.resolve())
    with (run/snapshot_name).open('xb') as f:
        f.write(raw)
    dump(run/name,report)
    dump(run/manifest_name,dict(policy=POLICY,status='completed',deployable=False,
         preparation_manifest_sha256=receipt['manifest_sha256'],
         files={name:digest(safe(run,name)),snapshot_name:digest(safe(run,snapshot_name))}))
    print(json.dumps(dict(summary=str(run/name),status=report['status'],
                          summary_manifest_sha256=digest(safe(run,manifest_name)),
                          selected=report['overall']['selected'],completed=report['overall']['completed'],
                          pending=report['overall']['pending'],in_progress=report['overall']['in_progress'],new_fits=0),indent=2))
    print('R66_REVIEW_SUMMARY_WRITTEN_NO_FIT',flush=True)


def verify_summary(run,receipt,name):
    name = summary_name(name); base = name[:-5]
    files = load(safe(run,base+'.manifest.json'))
    require(files['policy'] == POLICY and files['status'] == 'completed' and files['deployable'] is False
            and files['preparation_manifest_sha256'] == receipt['manifest_sha256']
            and set(files['files']) == {name,base+'.annotations.csv'}, 'summary manifest contract')
    for n,pin in files['files'].items():
        verified(run,n,pin)
    report = load(safe(run,name)); raw = safe(run,base+'.annotations.csv').read_bytes()
    expected = aggregate(read_records(run),csv_rows(raw))
    require(all(report[k] == v for k,v in expected.items())
            and report['run'] == run.relative_to(ROOT).as_posix()
            and report['preparation_manifest_sha256'] == receipt['manifest_sha256']
            and report['annotations_sha256'] == hashlib.sha256(raw).hexdigest()
            and report['source_sha256'] == source_hashes()
            and all(report[k] == v for k,v in FLAGS.items()), 'summary reproduction mismatch')
    print(json.dumps(dict(summary=name,status=report['status'],completed=report['overall']['completed'],new_fits=0),indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',action='store_true')
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--summarize',action='store_true')
    mode.add_argument('--verify',action='store_true')
    p.add_argument('--summary-name')
    a = p.parse_args(); writes = []
    guard(writes,allow_train=a.preflight or a.prepare)
    c = config()
    if a.verify:
        run,plan,receipt = verify_preparation()
        if a.summary_name:
            verify_summary(run,receipt,a.summary_name)
        print(json.dumps(dict(run=run.relative_to(ROOT).as_posix(),manifest_sha256=receipt['manifest_sha256'],
                              verified_preparation_files=len(PREPARED_FILES),new_fits=0),indent=2))
        print('R66_REVIEW_VERIFY_OK_NO_FIT',flush=True)
        return
    if a.summarize:
        summarize(a.summary_name or 'aggregate-review.json',writes)
        return
    require(a.summary_name is None, '--summary-name applies only to summarize/verify')
    if (ROOT/CLAIM).exists():
        run,plan,receipt = verify_preparation()
        print(json.dumps(dict(run=run.relative_to(ROOT).as_posix(),manifest_sha256=receipt['manifest_sha256'],
                              existing_preparation=True,new_fits=0),indent=2))
        print('R66_REVIEW_VERIFY_OK_NO_FIT',flush=True)
        return
    require(not (ROOT/RECEIPT).exists(), 'orphan preparation receipt; inspect it')
    plan,records,pairs = prepare_inputs(c)
    if a.preflight:
        print(json.dumps(plan,indent=2,ensure_ascii=False))
        print('R66_REVIEW_PREFLIGHT_OK_NO_FIT',flush=True)
        return
    create_review(plan,records,pairs,writes)


if __name__ == '__main__':
    main()
