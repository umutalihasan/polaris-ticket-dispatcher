"""R6.6.A+ pure diagnostics. No estimators, model loading or dataset I/O."""
from collections import Counter, defaultdict
import hashlib
import math

import numpy as np

from src.ml.research_r6_preflight import require
from src.ml.research_r6_neural import LABELS, eligible, label, metrics, weight_vector
from src.ml.research_r6_hybrid import id_hash

POLICY = 'endava-r66-a-plus-audit-v1'
KS = (1, 5, 10)
SAMPLERS = ('S0', 'S0R', 'S1', 'S2', 'S3', 'S4a', 'S4b', 'S5a', 'S5b')
FLAGS = dict(new_classifier_fits=0, new_encoder_training=0, new_embedding_extraction=0,
             new_model_predictions=0, new_benchmark_fits=0, validation_read=False,
             final_test_read=False, freeze_authorized=False, deployable=False)


def rank(*parts):
    return hashlib.sha256(('R66-AUDIT-v1|' + '|'.join(map(str, parts))).encode()).digest()


def describe(values):
    a = np.asarray([x for x in values if x is not None], dtype=float)
    require(np.isfinite(a).all(), 'nonfinite diagnostic statistic')
    if not len(a):
        return dict(n=0, mean=None, p10=None, median=None, p90=None, maximum=None)
    return dict(n=len(a), mean=float(a.mean()), p10=float(np.quantile(a, .1)),
                median=float(np.median(a)), p90=float(np.quantile(a, .9)), maximum=float(a.max()))


def choose_group_unique(ids, groups, cap, *salt):
    chosen = []; seen = set()
    for i in sorted(ids, key=lambda i: (rank(*salt, i), i)):
        if groups[i] not in seen:
            chosen.append(i); seen.add(groups[i])
            if len(chosen) == cap:
                break
    return chosen


def query_ids(task, truth, groups):
    out = []
    for c in LABELS[task]:
        ids = [i for i in truth if eligible(task, truth[i]) and label(task, truth[i]) == c]
        all_rows = c in (('1', '3', '12') if task == 'EC' else ('0',))
        out.extend(sorted(ids) if all_rows else choose_group_unique(ids, groups, 256 if task == 'EC' else 512, task, c))
    return out


def common_errors(task, truth, predictions):
    ids = [i for i in truth if eligible(task, truth[i])]
    require(predictions and all(set(p) >= set(ids) for p in predictions.values()), 'error reference coverage')
    wrong = {i: all(p[i] != label(task, truth[i]) for p in predictions.values()) for i in ids}
    out = {}
    for c in LABELS[task]:
        members = [i for i in ids if label(task, truth[i]) == c]
        out[c] = dict(support=len(members), all_references_wrong=sum(wrong[i] for i in members),
                      correct_by_reference={n: sum(p[i] == c for i in members) for n, p in predictions.items()},
                      identical_wrong_decision=sum(wrong[i] and len({p[i] for p in predictions.values()}) == 1 for i in members))
    return out, wrong


def paired_disagreements(task,truth,predictions):
    ids=[i for i in truth if eligible(task,truth[i])]; names=list(predictions); out=[]
    for j,a in enumerate(names):
        for b in names[j+1:]:
            out.append(dict(reference_a=a,reference_b=b,by_class={c:dict(
                support=sum(label(task,truth[i])==c for i in ids),
                different_decision=sum(label(task,truth[i])==c and predictions[a][i]!=predictions[b][i] for i in ids),
                a_correct_b_wrong=sum(label(task,truth[i])==c and predictions[a][i]==c and predictions[b][i]!=c for i in ids),
                a_wrong_b_correct=sum(label(task,truth[i])==c and predictions[a][i]!=c and predictions[b][i]==c for i in ids)) for c in LABELS[task]}))
    return out


def geometry_part(array, reference_indices, queries, ids, truth, groups, task, fold, space, wrong, tick):
    """Queries are (id, array_index); caller supplies one isolated task/fold space."""
    refs = list(reference_indices); rid = [ids[j] for j in refs]
    qids = [i for i, _ in queries]
    require(len(set(rid)) == len(rid) and not set(rid) & set(qids), 'NN ID leakage')
    require(not {groups[i] for i in rid} & {groups[i] for i in qids}, 'NN group leakage')
    train = np.asarray(array[refs], dtype=np.float32)
    norms = np.linalg.norm(train, axis=1); valid = norms > 0
    y = np.asarray([label(task, truth[i]) for i in rid])
    require(set(y) == set(LABELS[task]), 'geometry reference class coverage')
    sample = {}
    for c in LABELS[task]:
        chosen = set(choose_group_unique([i for i in rid if label(task, truth[i]) == c], groups, 256, 'reference', task, fold, c))
        sample[c] = np.asarray([j for j, i in enumerate(rid) if i in chosen and valid[j]], dtype=int)
    distributions = defaultdict(list); records = []
    for start in range(0, len(queries), 16):
        batch = queries[start:start + 16]
        q = np.asarray(array[[j for _, j in batch]], dtype=np.float32)
        similarities = np.clip(q @ train.T, -1., 1.)
        similarities[:, ~valid] = -np.inf
        for (i, _), vector, row in zip(batch, q, similarities):
            c = label(task, truth[i])
            rec = dict(id=i, group=groups[i], label=c, task=task, fold=fold, space=space,
                       common_error=wrong[i], zero_query=bool(np.linalg.norm(vector) == 0))
            if rec['zero_query']:
                rec.update(neighbors=[], s_same=None, s_other=None, margin=None)
                records.append(rec); continue
            # Stable order by original reference ID order, including ties.
            order = np.argsort(-row, kind='stable')[:10]
            order = order[np.isfinite(row[order])]
            rec['neighbors'] = [dict(id=rid[j], label=str(y[j]), cosine=float(row[j])) for j in order]
            same = row[(y == c) & valid]; other = row[(y != c) & valid]
            rec['s_same'] = float(same.max()) if len(same) else None
            rec['s_other'] = float(other.max()) if len(other) else None
            rec['margin'] = rec['s_same'] - rec['s_other'] if len(same) and len(other) else None
            for d, index in sample.items():
                distributions[c, d].append(row[index].copy())
            records.append(rec)
        tick(f'geometry {space} {task} fold={fold} queries={min(start+16,len(queries))}/{len(queries)}', quiet=True)
    matrix = {}
    for (c, d), chunks in distributions.items():
        matrix.setdefault(c, {})[d] = describe(np.concatenate(chunks))
    return records, dict(space=space, task=task, fold=fold, queries=len(queries), references=len(refs),
                         zero_references=int((~valid).sum()), balanced_reference_counts={c:len(v) for c,v in sample.items()},
                         reference_native_support={c:int((y==c).sum()) for c in LABELS[task]},
                         class_similarity_distributions=matrix)


def geometry_summary(records):
    out = {}
    keys = sorted({(r['space'], r['task'], r['label']) for r in records})
    for space, task, c in keys:
        rows = [r for r in records if (r['space'], r['task'], r['label']) == (space, task, c)]
        entry = {}
        for cohort in ('all', 'common_error', 'any_reference_correct'):
            chosen = [r for r in rows if cohort == 'all' or r['common_error'] == (cohort == 'common_error')]
            valid = [r for r in chosen if r['neighbors']]
            by_group = defaultdict(list)
            for r in valid:
                by_group[r['group']].append(float(r['neighbors'][0]['label'] == c))
            stat = dict(queries=len(chosen), cosine_queries=len(valid), unique_query_groups=len({r['group'] for r in chosen}),
                        zero_queries=sum(r['zero_query'] for r in chosen),
                        s_same=describe([r['s_same'] for r in valid]), s_other=describe([r['s_other'] for r in valid]),
                        margin=describe([r['margin'] for r in valid]),
                        margin_nonpositive=sum(r['margin'] is not None and r['margin'] <= 0 for r in valid),
                        margin_denominator=sum(r['margin'] is not None for r in valid),
                        top1_group_mean=describe([np.mean(v) for v in by_group.values()]), k={})
            for k in KS:
                full = [r for r in valid if len(r['neighbors']) >= k]
                matches = [sum(n['label'] == c for n in r['neighbors'][:k]) for r in full]
                stat['k'][str(k)] = dict(denominator=len(full), any_same=sum(m > 0 for m in matches),
                                         same_label_count=sum(matches), purity=sum(matches)/(k*len(full)) if full else None)
            stat['nearest_positive_rank_within_top10'] = describe([
                next((j+1 for j,n in enumerate(r['neighbors']) if n['label'] == c), None) for r in valid])
            stat['positive_absent_in_top10'] = sum(not any(n['label'] == c for n in r['neighbors']) for r in valid)
            stat['fold_counts'] = dict(Counter(str(r['fold']) for r in chosen))
            stat['fold_diagnostics']={str(f):dict(
                cosine_queries=sum(r['fold']==f for r in valid),
                margin=describe([r['margin'] for r in valid if r['fold']==f]),
                top1_same=sum(r['fold']==f and r['neighbors'][0]['label']==c for r in valid)) for f in (0,1,2)}
            margin_groups=defaultdict(list)
            for r in valid:
                if r['margin'] is not None: margin_groups[r['group']].append(r['margin'])
            stat['margin_group_mean']=describe([np.mean(v) for v in margin_groups.values()])
            entry[cohort] = stat
        out.setdefault(space, {}).setdefault(task, {})[c] = entry
    return out


def restore_inner(record, truth, folds, groups):
    task, fold, seed = record['task'], record['fold'], record['seed_index']
    require(task in LABELS and fold in (0,1,2) and 0 <= seed < 32, 'recorded inner identity')
    outer = [i for i in truth if folds[i] != fold and eligible(task, truth[i])]
    selected = {groups[i] for i in outer if int.from_bytes(hashlib.sha256(
        f'R64|{task}|{fold}|{seed}|{groups[i]}'.encode()).digest()[:8], 'big') % 5 == 0}
    tr = [i for i in outer if groups[i] not in selected]
    iv = [i for i in outer if groups[i] in selected]
    require(len(tr) == record['fit_rows'] and id_hash(tr) == record['fit_id_sha256']
            and len(iv) == record['inner_rows'] and id_hash(iv) == record['inner_id_sha256'], 'historical inner ID hash mismatch')
    require(dict(Counter(label(task,truth[i]) for i in tr)) == record['fit_support'], 'historical inner support')
    return tr


def sampler_probabilities(labels, groups, classes):
    require(len(labels) == len(groups) > 0 and len(set(classes)) == len(classes), 'sampling identity')
    n = len(labels); counts = Counter(labels); gc = Counter(groups); cg = Counter(zip(labels, groups))
    require(set(counts) == set(classes), 'missing inner class')
    class_groups = {c:len({g for y,g in zip(labels,groups) if y == c}) for c in classes}
    natural = np.full(n, 1/n)
    aware = np.asarray([1/(len(classes)*class_groups[c]*cg[c,g]) for c,g in zip(labels,groups)])
    out = dict(S0=natural, S0R=natural, S1=np.asarray([1/(len(gc)*gc[g]) for g in groups]),
               S2=np.asarray([1/(len(classes)*counts[c]) for c in labels]), S3=aware,
               S4a=.75*natural+.25*aware, S4b=.5*natural+.5*aware)
    for key,beta in (('S5a',.99),('S5b',.999)):
        w = {c:(1-beta)/(-math.expm1(counts[c]*math.log(beta))) for c in classes}
        q = np.asarray([w[c] for c in labels]); out[key] = q/q.sum()
    require(tuple(out) == SAMPLERS and all(np.isfinite(q).all() and (q>0).all() and abs(q.sum()-1)<1e-12 for q in out.values()), 'sampling mass')
    return out


def sampling_report(labels, groups, classes, seeds, tick):
    n = len(labels); epochs = 3; draws = epochs*n
    gi = {g:j for j,g in enumerate(sorted(set(groups)))}; group_index = np.asarray([gi[g] for g in groups])
    y = np.asarray([classes.index(c) for c in labels]); w = weight_vector(y,len(classes))[y]
    out = {}
    for name,q in sampler_probabilities(labels, groups, classes).items():
        group_q = np.bincount(group_index, weights=q, minlength=len(gi))
        unique = np.ones(n) if name == 'S0' else expected_seen(q,draws)
        group_unique = np.ones(len(gi)) if name == 'S0' else expected_seen(group_q,draws)
        epoch_unique=np.ones(n) if name=='S0' else expected_seen(q,n)
        epoch_group_unique=np.ones(len(gi)) if name=='S0' else expected_seen(group_q,n)
        simulations = []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            sampled = np.concatenate([rng.permutation(n) for _ in range(epochs)]) if name == 'S0' else rng.choice(n,size=draws,p=q)
            frequency = np.bincount(sampled,minlength=n); seen_groups = set(group_index[frequency>0].tolist())
            simulations.append(dict(seed=seed,unique_records=int((frequency>0).sum()),unique_groups=len(seen_groups),
                repetition_fraction=1-int((frequency>0).sum())/draws,
                per_epoch=[dict(epoch=e+1,unique_records=len(set(part.tolist())),
                    unique_groups=len(set(group_index[part].tolist())),repetition_fraction=1-len(set(part.tolist()))/n)
                    for e,part in enumerate(sampled.reshape(epochs,n))],
                by_class={c:dict(draws=int(frequency[y==j].sum()),unique_records=int((frequency[y==j]>0).sum()),
                    unique_groups=len(set(group_index[(y==j)&(frequency>0)].tolist())),multiplicity=describe(frequency[y==j])) for j,c in enumerate(classes)}))
        by_class = {}
        for j,c in enumerate(classes):
            mask = y == j; mass = float(q[mask].sum()); subgroup = np.bincount(group_index[mask],weights=q[mask],minlength=len(gi))
            original_groups = np.unique(group_index[mask]); within_seen = expected_seen(subgroup[original_groups],draws) if name != 'S0' else np.ones(len(original_groups))
            by_class[c] = dict(rows=int(mask.sum()),groups=len(original_groups),class_probability=mass,expected_draws=draws*mass,
                expected_draws_per_record=describe(draws*q[mask]), expected_unique_records=float(unique[mask].sum()),
                expected_draws_per_epoch=n*mass,expected_unique_records_per_epoch=float(epoch_unique[mask].sum()),
                exposure_multiplier_relative_to_natural=draws*mass/(epochs*int(mask.sum())),
                expected_unique_groups_with_class=float(within_seen.sum()),
                row_concentration_diversity=float(mass**2/np.square(q[mask]).sum()),
                group_concentration_diversity=float(mass**2/np.square(subgroup).sum()),
                objective_mass=dict(unweighted_CE=mass,uncorrected_W03=float(np.dot(q[mask],w[mask])),
                    importance_corrected_W03=float(w[mask].sum()/n)))
        out[name] = dict(replacement=name!='S0',draws=draws,optimizer_steps_reference=epochs*math.ceil(n/32),
            expected_unique_records=float(unique.sum()),expected_unique_groups=float(group_unique.sum()),
            expected_repetition_fraction=1-float(unique.sum())/draws,
            per_epoch=dict(draws=n,expected_unique_records=float(epoch_unique.sum()),expected_unique_groups=float(epoch_group_unique.sum()),
                expected_repetition_fraction=1-float(epoch_unique.sum())/n),
            row_concentration_diversity=float(1/np.square(q).sum()),group_concentration_diversity=float(1/np.square(group_q).sum()),
            objective_mass_totals=dict(unweighted_CE=1.,uncorrected_W03=float(np.dot(q,w)),importance_corrected_W03=float(w.mean())),
            importance_corrected_per_example_weights=describe(w/(n*q)),
            concentration_is_independent_sample_count=False,by_class=by_class,simulations=simulations)
        tick(f'sampling {name}')
    return dict(inner_rows=n,inner_groups=len(gi),epochs=epochs,policy_selection=None,loss_selection=None,
                diversity_is_not_performance_bound=True,policies=out)


def expected_seen(probability,draws):
    q=np.asarray(probability,dtype=float)
    require(np.isfinite(q).all() and (q>=0).all() and (q<=1+1e-12).all() and draws>0,'coverage probability')
    q=np.clip(q,0,1); out=np.ones_like(q); mask=q<1
    out[mask]=-np.expm1(draws*np.log1p(-q[mask]))
    return out


def pr_curve(scores, positive):
    s = np.asarray(scores,dtype=float); y = np.asarray(positive,dtype=bool)
    require(s.shape == y.shape and s.ndim == 1 and len(s)>0 and np.isfinite(s).all(), 'PR inputs')
    order=np.argsort(-s,kind='stable'); sorted_s=s[order]; tp=np.cumsum(y[order])
    end=np.flatnonzero(np.r_[sorted_s[1:]!=sorted_s[:-1],True]); t=tp[end]; count=end+1
    ap=float(np.sum(np.diff(np.r_[0,t])*t/count)/y.sum()) if y.sum() else None
    return dict(n=len(s),positives=int(y.sum()),average_precision=ap,
                threshold_selection=False,points=[dict(score=float(sorted_s[e]),precision=float(a/b),
                    recall=float(a/y.sum()) if y.sum() else None,tp=int(a),fp=int(b-a)) for e,a,b in zip(end,t,count)])


def urgency_errors(truth, gate, predictions, probabilities, folds):
    ids = [i for i in truth if truth[i][1]=='0']; serving={i for i in truth if gate[i]=='0'}
    required = set(ids)|serving
    require(set(probabilities)==required and set(predictions)==required, 'urgency union coverage')
    require(all(predictions[i] in LABELS['EU'] for i in required), 'urgency decisions')
    oracle=metrics([int(truth[i][2]) for i in ids],[int(predictions[i]) for i in ids],LABELS['EU'])
    effective={i:predictions[i] if i in serving else '3' for i in truth}
    conditional=metrics([int(truth[i][2]) for i in truth],[int(effective[i]) for i in truth],('0','1','2','N/A'))
    fn=Counter(effective[i] for i in truth if truth[i][2]=='0' and effective[i]!='0')
    fp=Counter(truth[i][2] for i in truth if truth[i][2]!='0' and effective[i]=='0')
    per_fold={}
    for f in (0,1,2):
        chosen=[i for i in ids if folds[i]==f]
        per_fold[str(f)] = metrics([int(truth[i][2]) for i in chosen],[int(predictions[i]) for i in chosen],LABELS['EU'])
    margins={}
    for c in LABELS['EU']:
        margins[c]={}
        for state in ('correct','wrong'):
            chosen=[i for i in ids if truth[i][2]==c and (predictions[i]==c)==(state=='correct')]
            margins[c][state]=describe([probabilities[i][int(c)]-max(p for j,p in enumerate(probabilities[i]) if j!=int(c)) for i in chosen])
    return dict(oracle=oracle,conditional=conditional,folds=per_fold,oracle_score_margins=margins,
        e2e_u0=conditional['per_class'][0],gate_lost_u0=sum(truth[i][2]=='0' and i not in serving for i in truth),
        u0_false_negative_by_output=dict(fn),u0_false_positive_by_native=dict(fp),
        pr=pr_curve([probabilities[i][0] for i in ids],[truth[i][2]=='0' for i in ids]))
