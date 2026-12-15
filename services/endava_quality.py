"""Проверки качества №13 для сохранённого профиля C Endava."""

import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from services.demo import BENCHMARK, BENCHMARK_SHA, ENDAVA_MODELS, TICKETS, DemoEndava
from services.demo_encoder import SNAPSHOT, SNAPSHOT_SHA
from services.ml_runtime import checked
from services.protocol import ENDAVA, ROOT

SPLIT_ROOT = ROOT / 'data/external/endava-real/prepared'
SPLIT_METADATA_SHA = '6ae4e48dcc6a4cc233341a2716767231e5dcdc66ac8923ed74579f5ad05c75eb'
SIZES = {'train': 33995, 'validation': 9704, 'test': 4850}
OUT = ROOT / 'artifacts/praktikum13/endava-profile-c'
THRESHOLDS = {'macro_f1': 0.72, 'u0_recall': 0.80}
CONTROLS = {'endava-access': ('4', '1', None), 'endava-outlook-failure': ('4', '0', '0')}


def fingerprint(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')


def pins():
    manifest = json.loads(checked(BENCHMARK, 'manifest.json', BENCHMARK_SHA))
    metadata = json.loads(checked(BENCHMARK, 'metadata.json', manifest['files']['metadata.json']))
    registry = json.loads(checked(BENCHMARK, 'registry.json', manifest['files']['registry.json']))
    split = json.loads(checked(SPLIT_ROOT, 'metadata.json', SPLIT_METADATA_SHA))
    checked(SNAPSHOT, 'snapshot.json', SNAPSHOT_SHA)
    records = {row['id']: row for row in registry}
    labels = {task: records[key]['metrics']['labels'] for task, key in ENDAVA_MODELS.items()}
    if (any(metadata[key] is not False for key in ('validation_read', 'final_test_read'))
            or metadata['previous']['train_sha256'] != split['splits']['train']['sha256']
            or {name: item['n'] for name, item in split['splits'].items()} != SIZES
            or set(split['category_eligible']) != set(labels['category'])
            or set(labels['ticket_type']) != {'0', '1'} or set(labels['urgency']) != {'0', '1', '2'}):
        raise ValueError('Endava archived split and profile C metadata disagree')
    if any(records[key]['status'] != 'completed'
           or 'C' not in records[key]['common_runtime_benchmark_profile_ids'] for key in ENDAVA_MODELS.values()):
        raise ValueError('The selected Endava models do not belong to profile C')

    return {'profile_id': ENDAVA, 'benchmark': BENCHMARK.name, 'benchmark_sha256': BENCHMARK_SHA,
            'models': ENDAVA_MODELS, 'labels': labels, 'encoder_sha256': SNAPSHOT_SHA,
            'runtime_sha256': {name: fingerprint((ROOT / name).read_bytes()) for name in
                               ('services/demo.py', 'services/demo_encoder.py', 'services/endava_quality.py')},
            'dataset': split['config']['dataset_id'], 'split_metadata_sha256': SPLIT_METADATA_SHA,
            'split_sizes': SIZES, 'thresholds': THRESHOLDS}


def prepare():
    provenance = pins()
    controls = {case: dict(zip(ENDAVA_MODELS, values, strict=True)) for case, values in CONTROLS.items()}
    path = OUT / 'preparation.json'
    if path.exists():
        receipt = json.loads(path.read_bytes())
        if receipt['pins'] != provenance or receipt['controls'] != controls:
            raise ValueError('Saved Endava preparation no longer matches its pinned controls')
    else:
        fixtures = {case: (subject, text) for profile, case, subject, text, _ in TICKETS if profile == ENDAVA}
        demo = DemoEndava()
        try:
            for case, expected in controls.items():
                result = demo.suggest(*fixtures[case])
                if result['models'] != ENDAVA_MODELS or any(result[key] != value for key, value in expected.items()):
                    raise ValueError(f'Endava synthetic prediction differs from the recorded baseline: {case}')
        finally:
            demo.close()
        OUT.mkdir(parents=True, exist_ok=True)
        write_json(path, {'pins': provenance, 'controls': controls})
    return {'status': 'profile_c_prepared', 'report': str(path), 'models': ENDAVA_MODELS,
            'synthetic_controls_verified': list(controls), 'planned_test_rows': SIZES['test'],
            'validation_read': False, 'final_test_read': False, 'new_fits': 0}


def read_final_split(labels):
    import pandas as pd
    from src.ml.endava_data import guard

    metadata = json.loads(checked(SPLIT_ROOT, 'metadata.json', SPLIT_METADATA_SHA))
    frames = {}
    for name, size in SIZES.items():
        raw = checked(SPLIT_ROOT, f'{name}.csv', metadata['splits'][name]['sha256'])
        frame = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding='utf-8-sig')
        if len(frame) != size:
            raise ValueError(f'Unexpected Endava {name} row count')
        frames[name] = frame
    guard(frames)
    final = frames['test']
    incident = final.ticket_type.eq('0')
    if (set(final.category) != set(labels['category'])
            or set(final.ticket_type) != set(labels['ticket_type'])
            or set(final.loc[incident, 'urgency']) != set(labels['urgency'])
            or not incident.eq(final.urgency.ne('3')).all()):
        raise ValueError('Unexpected final Endava target coverage')
    return final


def projections(rows, labels):
    import pandas as pd
    from sklearn.metrics import confusion_matrix
    from src.ml.classification_metrics import classification_metrics

    incidents = rows.ticket_type.eq('0')
    end_to_end = rows.urgency_pred.fillna('3')
    measures = {
        'category': (rows.category, rows.category_pred, labels['category']),
        'ticket_type': (rows.ticket_type, rows.ticket_type_pred, labels['ticket_type']),
        'urgency_oracle': (rows.loc[incidents, 'urgency'], rows.loc[incidents, 'urgency_before_type_gate'], labels['urgency']),
        'urgency_e2e': (rows.urgency, end_to_end, [*labels['urgency'], '3']),
    }
    metrics = {}
    matrices = {}
    for task, (truth, predicted, classes) in measures.items():
        metrics[task] = {'n': len(truth), **classification_metrics(truth, predicted, classes)}
        matrices[task] = pd.DataFrame(confusion_matrix(truth, predicted, labels=classes),
                                      index=classes, columns=classes).rename_axis('actual', axis=0)
    u0 = rows.urgency.eq('0')
    recall = {}
    for scope, predicted in (('oracle', rows.urgency_before_type_gate[incidents]), ('e2e', end_to_end)):
        actual = u0.loc[predicted.index]
        flagged = predicted.eq('0')
        tp = int((actual & flagged).sum())
        fn = int((actual & ~flagged).sum())
        fp = int((~actual & flagged).sum())
        tn = int((~actual & ~flagged).sum())
        recall[scope] = {'tp': tp, 'fn': fn, 'fp': fp, 'tn': tn, 'recall': tp / (tp + fn)}
    gates = {task: metrics[task]['macro'] >= THRESHOLDS['macro_f1']
             for task in ('category', 'ticket_type', 'urgency_oracle')}
    gates.update({f'u0_{scope}': entry['recall'] >= THRESHOLDS['u0_recall'] for scope, entry in recall.items()})
    return metrics, matrices, recall, gates


def evaluate():
    import pandas as pd

    provenance = pins()
    preparation = (OUT / 'preparation.json').read_bytes()
    if json.loads(preparation)['pins'] != provenance:
        raise ValueError('Run the preparation for this Endava profile and runtime')
    destination = OUT / 'final'
    attempt = OUT / 'final-attempt.json'
    if destination.exists() or attempt.exists():
        raise FileExistsError('Review the existing Endava final run before continuing')
    print('Verifies train, validation and test only for split checks. Evaluates all 4850 held-out test rows.')
    confirmation = input('To authorize this local run type EVALUATE_ENDAVA_PROFILE_C_FINAL_4850_ONLY: ')
    if confirmation != 'EVALUATE_ENDAVA_PROFILE_C_FINAL_4850_ONLY':
        raise PermissionError('Endava final evaluation was not confirmed')

    final = read_final_split(provenance['labels'])
    attempt_record = {'preparation_sha256': fingerprint(preparation), 'expected_rows': len(final)}
    write_json(attempt, attempt_record)
    results = []
    demo = DemoEndava()
    try:
        for number, item in enumerate(final[['subject', 'text']].itertuples(index=False), start=1):
            prediction = demo.predict_labels(item.subject, item.text, include_ungated_urgency=True)
            results.append({f'{task}_pred': prediction[task] for task in ENDAVA_MODELS}
                           | {'urgency_before_type_gate': prediction['urgency_before_type_gate']})
            if number % 100 == 0:
                print(f'P13_ENDAVA_FINAL_PROGRESS {number}/{len(final)}', flush=True)
    finally:
        demo.close()
    rows = final[['id', *ENDAVA_MODELS]].join(pd.DataFrame(results))
    metrics, matrices, recall, gates = projections(rows, provenance['labels'])
    summary = {'status': 'completed', 'quality_status': 'thresholds_met' if all(gates.values()) else 'thresholds_not_met',
               'test_rows': len(rows), 'metrics': metrics, 'u0': recall, 'gates': gates,
               'split_overlap_checks_passed': True, 'final_test_read': True, 'new_fits': 0}
    with TemporaryDirectory(dir=OUT) as work:
        staging = Path(work) / 'final'
        staging.mkdir()
        predictions = staging / 'predictions_test.csv'
        rows.to_csv(predictions, index=False, lineterminator='\n')
        pd.DataFrame.from_dict(metrics, orient='index').rename_axis('target').to_csv(staging / 'metrics.csv')
        for task, matrix in matrices.items():
            matrix.to_csv(staging / f'{task}_matrix.csv')
        write_json(staging / 'quality.json', summary)
        write_json(staging / 'receipt.json', {**attempt_record, 'pins': provenance,
                   'predictions_sha256': fingerprint(predictions.read_bytes())})
        staging.rename(destination)
    return {**summary, 'report': str(destination / 'quality.json')}
