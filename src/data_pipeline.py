"""Практикумы 5-6: проверка, очистка и независимое разбиение Polaris."""
import hashlib
import json
import platform
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/polaris_tickets_v2.csv'
DATA = ROOT / 'data'
REPORTS = ROOT / 'reports'
ROUTES = ['kb_autoresolve', 'engineering', 'sales_success', 'retention', 'security_incident']
PRIORITIES = ['low', 'medium', 'high', 'critical']
FIELDS = ['id', 'subject', 'text', 'department', 'priority']
REQUIRED = ['ticket_id', 'created_at', 'channel', 'subject', 'body', 'routing', 'priority', 'event_id', 'event_type']
SEED = 42


def normalize(series):
    return series.str.lower().str.replace(r'\s+', ' ', regex=True).str.strip()


def load_raw(path=RAW):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError(f'Отсутствуют поля: {sorted(missing)}')
    return df


def audit(df, path=RAW):
    key = normalize(df.subject + ' ' + df.body)
    body = normalize(df.body)
    grouped = df.assign(key=body).groupby('key')[['routing', 'priority']].nunique()
    conflicts = grouped.gt(1).any(axis=1)
    return {
        'rows': len(df), 'columns': len(df.columns), 'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        'schema': {c: str(t) for c, t in df.dtypes.items()},
        'blank': {c: int(df[c].str.strip().eq('').sum()) for c in df},
        'duplicate_id_extra': int(df.ticket_id.duplicated().sum()),
        'duplicate_rows_extra': int(df.duplicated().sum()),
        'duplicate_input_extra': int(key.duplicated().sum()),
        'duplicate_body_extra': int(body.duplicated().sum()),
        'duplicate_body_groups': int(body[body.duplicated(False)].nunique()),
        'conflicting_body_groups': int(conflicts.sum()),
        'conflicting_body_rows': int(body.isin(conflicts[conflicts].index).sum()),
        'short_body_lt_10_chars': int(df.body.str.strip().str.len().lt(10).sum()),
        'min_body_chars': int(df.body.str.strip().str.len().min()),
        'invalid_priority': int((~df.priority.isin(PRIORITIES)).sum()),
        'invalid_route': int((~df.routing.isin(ROUTES)).sum()),
        'invalid_date': int(pd.to_datetime(df.created_at, errors='coerce').isna().sum()),
        'event_inconsistent': int((df.event_id.eq('') != df.event_type.eq('')).sum()),
        'date_min': df.created_at.min(), 'date_max': df.created_at.max(),
        'subject_missing_by_channel': {k: int(v) for k,v in df.groupby('channel').subject.apply(lambda x: x.str.strip().eq('').sum()).items()},
        'channel_counts': df.channel.value_counts().to_dict(),
        'raw_priority': df.priority.value_counts().to_dict(), 'raw_route': df.routing.value_counts().to_dict(),
    }


def clean(df):
    # Не исправляем неизвестные метки автоматически. Новые конфликты требуют решения.
    if df.ticket_id.str.strip().eq('').any() or df.ticket_id.duplicated().any():
        raise ValueError('Проверить пустые или повторные ID вручную')
    if (~df.priority.isin(PRIORITIES)).any() or (~df.routing.isin(ROUTES)).any():
        raise ValueError('Проверить неизвестные метки вручную')
    if df.body.str.strip().eq('').any():
        raise ValueError('Проверить пустые тексты вручную')
    df = df.assign(
        subject=df['subject'].str.strip(),
        body=df['body'].str.strip()
    ).assign(
        body_key=lambda x: normalize(x['body'])
    )
    if df.groupby('body_key')[['routing', 'priority']].nunique().gt(1).any().any():
        raise ValueError('Проверить конфликтующие метки одинаковых текстов')
    # При равных метках сохраняем запись с темой, затем более раннюю и меньший ID.
    ordered = df.assign(has_subject=df.subject.ne('')).sort_values(
        ['has_subject', 'created_at', 'ticket_id'], ascending=[False, True, True], kind='stable')
    removed = ordered[ordered.body_key.duplicated()].copy()
    kept = ordered.drop_duplicates('body_key').drop(columns='has_subject').sort_values('ticket_id').reset_index(drop=True)
    kept = kept.rename(columns={'ticket_id':'id', 'body':'text', 'routing':'department'})
    return kept, removed


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=int)+'\n', encoding='utf-8')


def run_quality(path=RAW):
    df = load_raw(path)
    metrics = audit(df, path)
    cleaned, removed = clean(df)
    metrics.update(clean_rows=len(cleaned), removed_rows=len(removed),
                   removed_by_priority=removed.priority.value_counts().to_dict(),
                   clean_priority=cleaned.priority.value_counts().to_dict(),
                   clean_route=cleaned.department.value_counts().to_dict(),
                   clean_blank_subject=int(cleaned.subject.eq('').sum()))
    DATA.mkdir(exist_ok=True)
    cleaned[FIELDS + ['event_id','event_type']].to_csv(DATA/'cleaned.csv', index=False, lineterminator='\n')
    removed[['ticket_id','priority','routing']].to_csv(DATA/'removed_duplicates.csv', index=False, lineterminator='\n')
    save_json(REPORTS/'quality_metrics.json', metrics)
    return metrics, cleaned


def split_data(df, seed=SEED, test_n=2000, valid_n=4000):
    """Сначала распределяем события целиком, затем стратифицируем одиночные записи."""
    df = df.reset_index(drop=True).copy()
    if len(df) < test_n + valid_n + 1:
        raise ValueError('Недостаточный объём для запланированных выборок')
    joint = df.department + '|' + df.priority
    classes = sorted(joint.unique())
    df['joint'] = joint
    sizes = np.array([len(df)-test_n-valid_n, valid_n, test_n])
    events = sorted(df.loc[df.event_id.ne(''), 'event_id'].unique())
    groups = df[df.event_id.ne('')].groupby(['event_id','joint']).size().unstack(fill_value=0).reindex(index=events, columns=classes, fill_value=0).to_numpy()
    solo = df[df.event_id.eq('')]
    solo_counts = solo.joint.value_counts().reindex(classes,fill_value=0).to_numpy()
    target = np.outer(sizes/len(df), joint.value_counts().reindex(classes).to_numpy())
    types = df[df.event_id.ne('')].groupby('event_id').event_type.first().reindex(events).to_numpy()
    rng = np.random.default_rng(seed)
    best = None
    # Фиксированный поиск распределения групп, без обучения модели или оценки test.
    for _ in range(12000):
        assignment = rng.choice(3, len(events), p=sizes/len(df))
        if any(set(types[assignment == j]) != set(types) for j in range(3)):
            continue
        counts = np.stack([groups[assignment==j].sum(axis=0) for j in range(3)])
        remaining = sizes-counts.sum(axis=1)
        if (remaining < 0).any():
            continue
        expected = counts + np.outer(remaining/len(solo), solo_counts)
        # Не допускаем почти пустой критический класс в test/validation.
        critical_columns = [c.endswith('|critical') for c in classes]
        if (expected[1:, critical_columns].sum(axis=1) < np.array([100, 60])).any():
            continue
        score = float(((expected-target)**2/np.maximum(target,1)).sum())
        if best is None or score < best[0]:
            best = (score, assignment.copy(), remaining.copy())
    if best is None:
        raise ValueError('Не найдено допустимое распределение событий')
    score, assignment, remaining = best
    solo_trainvalid, solo_test = train_test_split(solo, test_size=int(remaining[2]), random_state=seed, stratify=solo.joint)
    solo_train, solo_valid = train_test_split(solo_trainvalid, test_size=int(remaining[1]), random_state=seed, stratify=solo_trainvalid.joint)
    result = {}
    for j,(name,part) in enumerate(zip(['train','validation','test'],[solo_train,solo_valid,solo_test])):
        event_ids = [event for event,a in zip(events,assignment) if a==j]
        result[name] = pd.concat([part, df[df.event_id.isin(event_ids)]]).sort_values('id').reset_index(drop=True)
    validate_splits(result, len(df), test_n, valid_n)
    return result, score


def validate_splits(parts, total, test_n=2000, valid_n=4000):
    assert sum(len(x) for x in parts.values()) == total
    assert len(parts['test']) == test_n and len(parts['validation']) == valid_n
    assert (parts['test'].priority=='critical').sum() >= 60
    assert (parts['validation'].priority=='critical').sum() >= 100
    seen_ids, seen_text, seen_body, seen_events = set(), set(), set(), set()
    for df in parts.values():
        assert df.id.is_unique and set(df.department)==set(ROUTES) and set(df.priority)==set(PRIORITIES)
        ids, texts, bodies = set(df.id), set(normalize(df.subject+' '+df.text)), set(normalize(df.text))
        events = set(df.event_id)-{''}
        assert len(bodies)==len(df) and len(texts)==len(df)
        assert not (seen_ids & ids or seen_text & texts or seen_body & bodies or seen_events & events)
        seen_ids.update(ids); seen_text.update(texts); seen_body.update(bodies); seen_events.update(events)


def run_split(cleaned=None):
    if cleaned is None:
        cleaned = pd.read_csv(DATA/'cleaned.csv', dtype=str, keep_default_na=False)
    parts, score = split_data(cleaned)
    meta = {'seed': SEED, 'method':'event groups + joint stratification of singletons', 'group_search_trials':12000, 'minimum_expected_critical':{'validation':100,'test':60},
            'group_balance_score':score, 'sizes':{k:len(v) for k,v in parts.items()},
            'versions':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'scikit-learn':sklearn.__version__,'matplotlib':matplotlib.__version__},
            'classes':{k:{'department':v.department.value_counts().to_dict(),'priority':v.priority.value_counts().to_dict(), 'event_groups':int(v.event_id.ne('').groupby(v.event_id).any().sum())} for k,v in parts.items()},
            'checks':{'id_overlap':0,'normalized_body_overlap':0,'normalized_input_overlap':0,'event_overlap':0,'all_classes_present':True}}
    for k,v in parts.items():
        v[FIELDS].to_csv(DATA/f'{k}.csv', index=False, lineterminator='\n')
        meta.setdefault('sha256',{})[k] = hashlib.sha256((DATA/f'{k}.csv').read_bytes()).hexdigest()
    save_json(REPORTS/'split_metadata.json',meta)
    return parts, meta


def plot_eda(dev):
    """Графики только по train + validation, без финального test."""
    out = REPORTS/'figures'; out.mkdir(parents=True,exist_ok=True)
    route = dev.department.value_counts().reindex(ROUTES)
    prio = dev.priority.value_counts().reindex(PRIORITIES)
    cross = pd.crosstab(dev.department,dev.priority).reindex(index=ROUTES,columns=PRIORITIES,fill_value=0)
    lengths = (dev.subject+' '+dev.text).str.strip().str.len()
    vec = CountVectorizer(stop_words=sorted(ENGLISH_STOP_WORDS), token_pattern=r'(?u)\b[a-zA-Z][a-zA-Z]+\b', binary=True)
    critical = dev.loc[dev.priority.eq('critical')]
    mat = vec.fit_transform(critical.subject+' '+critical.text)
    words = pd.Series(np.asarray(mat.sum(axis=0)).ravel(), index=vec.get_feature_names_out()).sort_values(ascending=False).head(12)
    plt.rcParams.update({'font.size':10,'figure.dpi':130})
    def save(fig, name):
        fig.tight_layout(); fig.savefig(out/f'{name}.png', dpi=150, bbox_inches='tight'); plt.close(fig)
    for counts, name, title, xlabel in [(route,'departments','Распределение маршрутов','Маршрут'),(prio,'priorities','Распределение приоритетов','Приоритет')]:
        fig,ax=plt.subplots(figsize=(8,4.5)); bars=ax.bar(counts.index,counts.values); ax.bar_label(bars,padding=3); ax.set(title=title,xlabel=xlabel,ylabel='Число заявок'); ax.set_ylim(0,max(counts)*1.15); ax.tick_params(axis='x',rotation=20); save(fig,name)
    fig,ax=plt.subplots(figsize=(8,5)); im=ax.imshow(cross.values,aspect='auto'); ax.set_xticks(range(len(PRIORITIES)),PRIORITIES); ax.set_yticks(range(len(ROUTES)),ROUTES); ax.set(title='Приоритеты по маршрутам',xlabel='Приоритет',ylabel='Маршрут'); fig.colorbar(im,ax=ax,label='Число заявок')
    for i in range(len(ROUTES)):
        for j in range(len(PRIORITIES)):
            ax.text(j,i,str(cross.iloc[i,j]),ha='center',va='center',color='black' if cross.iloc[i,j]>cross.values.max()*.6 else 'white')
    save(fig,'priority_by_department')
    fig,ax=plt.subplots(figsize=(8,4.5)); ax.boxplot([lengths[dev.priority.eq(p)] for p in PRIORITIES],tick_labels=PRIORITIES,showfliers=False); ax.set(title='Длина объединённого текста по приоритету',xlabel='Приоритет',ylabel='Символы (выбросы скрыты)'); save(fig,'text_length')
    fig,ax=plt.subplots(figsize=(8,5)); ax.barh(words.index[::-1],words.values[::-1]); ax.set(title='Слова в критических заявках',xlabel='Число заявок, содержащих слово',ylabel='Слово'); save(fig,'critical_words')
    summary={'rows':len(dev),'department':route.to_dict(),'priority':prio.to_dict(),'priority_by_department':cross.to_dict(orient='index'),
             'length_median':{p:float(lengths[dev.priority.eq(p)].median()) for p in PRIORITIES},'length_min':int(lengths.min()),'length_max':int(lengths.max()),
             'critical_word_document_frequency':words.to_dict(),'blank_subject':int(dev.subject.eq('').sum()),'blank_text':int(dev.text.eq('').sum()),'duplicate_body':int(normalize(dev.text).duplicated().sum())}
    save_json(REPORTS/'eda_metrics.json',summary)
    return summary
