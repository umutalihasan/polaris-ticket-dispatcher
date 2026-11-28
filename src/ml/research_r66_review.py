"""Pure selection, local rendering and annotation aggregation for R6.6.A.

No estimator, tokenizer, encoder, dataset I/O or fitting on import.
"""
from collections import Counter, defaultdict
import hashlib
import html
import json
import re

from src.ml.research_r6_preflight import require

POLICY = 'endava-r66-review-v1'
PREFIX = 'R66-REVIEW-v1'
LABELS = ('1','3','4','5','6','7','8','9','11','12')
MODELS = ('R4-EC04','R6-A02','R6-H01')
IMMUTABLE_FIELDS = ('review_id','category','cohorts','pair_ids')
CHOICES = {
    'topic_clear': ('yes','no','uncertain'),
    'text_distinction': ('yes','no','uncertain'),
    'missing_context': ('yes','no','uncertain'),
    'semantics': ('unknown','verified'),
    'template_variation': ('yes','no','uncertain'),
    'evidence': ('sufficient','insufficient'),
    'observation': ('visible_distinction','context_missing','unresolved_overlap','semantics_unknown','insufficient_evidence'),
}
FIELDS = (*IMMUTABLE_FIELDS, *CHOICES, 'semantics_source', 'notes')


def rank(cohort, label='', group='', ident=''):
    return hashlib.sha256(f'{PREFIX}|{cohort}|{label}|{group}|{ident}'.encode()).hexdigest()


def selection(truth, folds, groups, predictions, control_quota=12, mixed_limit=20):
    require(set(truth) == set(folds) == set(groups), 'truth/fold/group identity')
    require(set(predictions) == set(MODELS), 'three fixed references required')
    require(isinstance(control_quota,int) and control_quota >= 0
            and isinstance(mixed_limit,int) and mixed_limit >= 0, 'selection quotas')
    eligible = [i for i,t in truth.items() if t[0] in LABELS]
    require(all(set(p) == set(eligible) for p in predictions.values()), 'reference eligible coverage')
    require(all(p[i] in LABELS for p in predictions.values() for i in eligible), 'reference label domain')
    assigned = {}
    by_group = defaultdict(list)
    for i in eligible:
        require(folds[i] in (0,1,2) and groups[i], 'fold/group contract')
        require(assigned.setdefault(groups[i],folds[i]) == folds[i], 'group crosses folds')
        by_group[groups[i]].append(i)
    members = {}
    cohorts = {}
    def add(i, cohort, pair=None):
        item = members.setdefault(i, dict(cohorts=set(), pairs=set()))
        item['cohorts'].add(cohort)
        if pair:
            item['pairs'].add(pair)
    for label in ('1','3','12'):
        cohort = 'all_ec'+label
        ids = sorted((i for i in eligible if truth[i][0] == label),
                     key=lambda i: rank(cohort,label,groups[i],i))
        for i in ids:
            add(i,cohort)
        cohorts[cohort] = dict(requested=len(ids), selected=len(ids), available=len(ids))
    for label in ('4','5'):
        for correct in (True,False):
            cohort = f'ec{label}_all_'+('correct' if correct else 'wrong')
            options = [i for i in eligible if truth[i][0] == label and
                       all((p[i] == label) if correct else (p[i] != label) for p in predictions.values())]
            options.sort(key=lambda i:rank(cohort,label,groups[i],i))
            seen = set(); chosen = []
            for i in options:
                if len(chosen) >= control_quota:
                    break
                if groups[i] in seen:
                    continue
                seen.add(groups[i]); chosen.append(i); add(i,cohort)
            cohorts[cohort] = dict(requested=control_quota,selected=len(chosen),available=len(options),
                                   available_groups=len({groups[i] for i in options}))
    mixed = {g:ids for g,ids in by_group.items() if len({truth[i][0] for i in ids}) > 1}
    chosen_groups = sorted(mixed,key=lambda g:rank('mixed_pairs','',g,''))[:mixed_limit]
    pairs = []
    for j,g in enumerate(chosen_groups,1):
        pair = f'M{j:02d}'; labels = sorted({truth[i][0] for i in mixed[g]},key=int)[:2]
        ids = [min((i for i in mixed[g] if truth[i][0] == label),
                   key=lambda i:rank('mixed_pairs',label,g,i)) for label in labels]
        require(len(ids) == 2 and ids[0] != ids[1], 'mixed pair identity')
        for i in ids:
            add(i,'mixed_pairs',pair)
        pairs.append((pair,ids))
    cohorts['mixed_pairs'] = dict(requested_pairs=mixed_limit, selected_pairs=len(pairs),
                                  selected=2*len(pairs), available_groups=len(mixed))
    aliases = {i:f'R{j:03d}' for j,i in enumerate(members,1)}
    records = []
    for i,member in members.items():
        records.append(dict(review_id=aliases[i], id=i, category=truth[i][0], fold=folds[i],
                            group=groups[i], cohorts=sorted(member['cohorts']), pair_ids=sorted(member['pairs']),
                            predictions={m:predictions[m][i] for m in MODELS}))
    public = dict(eligible_rows=len(eligible), frozen_groups=len(by_group),
                  mixed_label_groups=len(mixed), rows_in_mixed_label_groups=sum(map(len,mixed.values())),
                  selected_unique_rows=len(records), selected_unique_groups=len({r['group'] for r in records}),
                  category_counts=dict(Counter(r['category'] for r in records)), cohorts=cohorts,
                  upper_bound=sum(cohorts['all_ec'+l]['selected'] for l in ('1','3','12'))+4*control_quota+2*mixed_limit)
    private_pairs = [dict(pair_id=p,review_ids=[aliases[i] for i in ids]) for p,ids in pairs]
    require(len(records) <= public['upper_bound'], 'selection upper bound')
    return records,private_pairs,public


def immutable(record):
    return dict(review_id=record['review_id'],category=record['category'],
                cohorts=';'.join(record['cohorts']),pair_ids=';'.join(record['pair_ids']))


def template(records):
    rows = []
    for r in records:
        row = dict.fromkeys(FIELDS,''); row.update(immutable(r)); row['semantics'] = 'unknown'
        rows.append(row)
    return rows


def aggregate(records, annotations):
    expected = {r['review_id']:immutable(r) for r in records}
    require(len(expected) == len(records) and expected, 'review input identities')
    require(len(annotations) == len(records), 'annotation row coverage')
    seen = set(); parsed = []
    for row in annotations:
        require(set(row) == set(FIELDS) and all(isinstance(v,str) for v in row.values()), 'annotation columns/values')
        alias = row['review_id'].strip()
        require(alias in expected and alias not in seen, 'unknown or duplicate review_id')
        seen.add(alias)
        require(all(row[k].strip() == v for k,v in expected[alias].items()), 'immutable annotation fields changed')
        values = {k:row[k].strip().lower() for k in CHOICES}
        require(all(not v or v in CHOICES[k] for k,v in values.items()), 'unknown annotation choice')
        require(values['semantics'] != 'verified' or bool(row['semantics_source'].strip()),
                'verified semantics requires a primary source reference')
        complete = all(values.values())
        started = any(v for k,v in values.items() if k != 'semantics') or values['semantics'] == 'verified'
        parsed.append(dict(category=expected[alias]['category'],values=values,
                           status='complete' if complete else 'in_progress' if started else 'pending'))
    require(seen == set(expected), 'annotation ID coverage')
    def stats(rows):
        complete = [r for r in rows if r['status'] == 'complete']
        return dict(selected=len(rows), completed=len(complete),
                    in_progress=sum(r['status']=='in_progress' for r in rows),
                    pending=sum(r['status']=='pending' for r in rows),
                    missing_fields={k:sum(not r['values'][k] for r in rows) for k in CHOICES},
                    complete_observations=dict(Counter(r['values']['observation'] for r in complete)),
                    complete_answers={k:dict(Counter(r['values'][k] for r in complete)) for k in CHOICES})
    overall = stats(parsed)
    return dict(status='complete' if overall['completed'] == len(parsed) else 'partial', overall=overall,
                by_category={c:stats([r for r in parsed if r['category']==c])
                             for c in sorted({r['category'] for r in parsed},key=int)},
                interpretation='Descriptive human train-only review; no relabelling or training authorization.')


def summary_name(value):
    require(isinstance(value,str) and re.fullmatch(r'aggregate-review(?:-[a-z0-9]+)*\.json',value), 'unsafe summary filename')
    return value


def render_html(records, pairs):
    """Local static report, escaped data, no scripts or remote assets."""
    esc = lambda x:html.escape(str(x),quote=True)
    paired = defaultdict(list)
    for pair in pairs:
        for alias in pair['review_ids']:
            paired[alias].extend(i for i in pair['review_ids'] if i != alias)
    cards = []
    for r in records:
        alias = r['review_id']
        links = ' '.join(f'<a href="#{esc(i)}">{esc(i)}</a>' for i in paired[alias]) or '-'
        predictions = ' | '.join(f'{m}: {r["predictions"][m]}' for m in MODELS)
        cards.append(f'<article id="{esc(alias)}"><h2>{esc(alias)} · Category {esc(r["category"])}</h2>'
                     f'<p>Gruplar: {esc("; ".join(r["cohorts"]))} · Karşılaştırma: {links}</p>'
                     f'<h3>Konu</h3><pre>{esc(r["subject"])}</pre><h3>Metin</h3><pre>{esc(r["text"])}</pre>'
                     f'<details><summary>Mevcut model tahminlerini göster</summary><p>{esc(predictions)}</p></details></article>')
    return ('<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<title>Polaris R6.6.A · Yerel inceleme</title><style>'
            'body{font:16px/1.6 system-ui,sans-serif;margin:32px auto;padding:0 20px;max-width:1000px;background:#f4f6fa;color:#172337}'
            'article{background:white;border:1px solid #dbe2ed;border-radius:12px;padding:24px;margin:24px 0;scroll-margin-top:20px}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}h1,h2,h3{line-height:1.3}a{color:#2458aa}details{margin-top:20px}'
            '</style><h1>R6.6.A · Yerel metin incelemesi</h1>'
            f'<p>{len(records)} kayıt. Bu dosya yereldir. Model eğitimi veya yeni tahmin yapılmadı.</p>'
            '<p>Önce metni incele, gerekirse model tahminlerini aç. Yanıtları review.csv dosyasına yaz. '
            'Sınıf kodunun anlamı doğrulanmadıysa semantics=unknown bırak. Kaynak etiketleri değiştirme.</p>'
            '<p>Yanıt kodları: yes / no / uncertain; evidence: sufficient / insufficient. '
            'observation: visible_distinction / context_missing / unresolved_overlap / semantics_unknown / insufficient_evidence.</p>'
            + ''.join(cards) + '</html>')
