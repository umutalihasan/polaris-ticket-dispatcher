"""Fixed lexical diagnostics; no learned transforms or label correction."""
from collections import Counter, defaultdict
import heapq
import random
import re
import unicodedata

import numpy as np

from src.ml.research_r6_preflight import require
from src.ml.research_r6_neural import eligible
from src.ml.research_r66_audit import describe, rank

PATTERNS = {
    'forwarded': r'\b(?:forwarded\s+(?:message|by)|original\s+message|begin\s+forwarded)\b',
    'reply_header': r'\b(?:from|sent|to|cc|subject)\s*:',
    'reply_prefix': r'(?:^|\s)(?:re|fw|fwd)\s*:',
    'legal_footer': r'\b(?:confidential|intended\s+recipient|unauthorized\s+(?:use|disclosure))\b',
    'automatic': r'\b(?:automatically\s+generated|do\s+not\s+reply|automatic\s+notification)\b',
    'category': r'\bcategory\s*[:=]',
    'priority': r'\bpriority\s*[:=]',
    'assignee_owner': r'\b(?:assigned\s+to|assignee|owner)\s*[:=]',
    'resolution': r'\b(?:resolution|resolved|closed|closure)\b',
    'task_reference': r'\b(?:task|ticket|reference|request)\s*(?:id|number|no\b|#|:)',
    'approval': r'\b(?:approval|approved|rejected)\b',
    'survey_result': r'\b(?:survey|satisfaction|result\s+notification)\b',
}
WORKFLOW = ('category','priority','assignee_owner','resolution','task_reference','approval','survey_result')
COMPILED = {k:re.compile(v,re.I) for k,v in PATTERNS.items()}


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())


def template_view(text):
    text = normalized(text)
    text = re.sub(r'\b\d{1,4}(?:[-/.:]\d{1,4}){1,2}\b', '<date>', text)
    text = re.sub(r'\b(?:re|fw|fwd)\s*:', '<reply>', text)
    text = re.sub(r'\b(?:from|sent|to|cc|subject)\s*:', '<header>', text)
    return text


def shingles(text):
    if not text:
        return frozenset()
    return frozenset(text[j:j+5] for j in range(max(1,len(text)-4)))


def jaccard(a,b):
    # Two empty fields contain no evidence of similarity.
    return len(a & b)/len(a | b) if a or b else None


def exact_views(data, truth):
    buckets = {n:defaultdict(list) for n in ('raw_field_pair','normalized_field_pair','joined_normalized')}
    for i,r in data.items():
        buckets['raw_field_pair'][r['subject'],r['text']].append(i)
        buckets['normalized_field_pair'][normalized(r['subject']),normalized(r['text'])].append(i)
        buckets['joined_normalized'][normalized(r['subject']+' '+r['text'])].append(i)
    out = {}; evidence=[]
    scopes = {'EC_all_native':lambda i:True,'EC_benchmark':lambda i:eligible('EC',truth[i]),
              'EU_oracle':lambda i:eligible('EU',truth[i])}
    for name,view in buckets.items():
        out[name]={}
        for scope,keep in scopes.items():
            column=2 if scope=='EU_oracle' else 0
            groups=[m for v in view.values() if len(m:=[i for i in v if keep(i)])>1]
            conflicts=[m for m in groups if len({truth[i][column] for i in m})>1]
            conflict_pairs=0
            for m in conflicts:
                counts=Counter(truth[i][column] for i in m)
                conflict_pairs += len(m)*(len(m)-1)//2-sum(v*(v-1)//2 for v in counts.values())
            out[name][scope]=dict(repeated_buckets=len(groups),rows_in_repeated_buckets=sum(map(len,groups)),
                conflicting_buckets=len(conflicts),rows_in_conflicting_buckets=sum(map(len,conflicts)),
                conflicting_pairs=conflict_pairs,eligible_rows=sum(keep(i) for i in data))
            evidence.extend(dict(view=name,scope=scope,ids=m[:20],bucket_rows=len(m),ids_truncated=len(m)>20) for m in conflicts[:20])
    return out,evidence


def template_profiles(data,truth,groups):
    subjects=defaultdict(list); templates=defaultdict(list)
    for i,r in data.items():
        if normalized(r['subject']): subjects[normalized(r['subject'])].append(i)
        templates[template_view(r['subject']+' '+r['text'])].append(i)
    out={}
    for c in sorted({t[0] for t in truth.values()},key=int):
        members=[i for i in truth if truth[i][0]==c]; chosen=set(members)
        related=[v for v in templates.values() if chosen.intersection(v)]
        out[c]=dict(rows=len(members),frozen_groups=len({groups[i] for i in members}),
            fixed_template_views=len(related),template_bucket_sizes=describe([len(v) for v in related]),
            rows_sharing_template_with_other_native_class=sum(any(truth[j][0]!=c for j in v) for v in related for i in v if i in chosen),
            repeated_nonempty_subject_rows=sum(sum(i in chosen for i in v) for v in subjects.values() if len(v)>1),
            model_inputs_changed=False,template_semantics_verified=False)
    return out


def unrank_pair(index,n):
    require(0<=index<n*(n-1)//2,'pair index out of bounds')
    low,high=0,n-1
    while low+1<high:
        mid=(low+high)//2
        if mid*(2*n-mid-1)//2<=index: low=mid
        else: high=mid
    return low,low+1+index-low*(2*n-low-1)//2


def sampled_pairs(members,cap,salt):
    ids=sorted(members); total=len(ids)*(len(ids)-1)//2
    numbers=range(total) if total<=cap else sorted(random.Random(int.from_bytes(rank(salt),'big')).sample(range(total),cap))
    for z in numbers:
        a,b=unrank_pair(z,len(ids)); yield ids[a],ids[b]


class PairPool:
    """Bounded deterministic lowest-hash reservoir of unique unordered pairs."""
    def __init__(self,cap):
        require(cap>0,'positive pair cap required')
        self.cap=cap; self.heap=[]; self.members={}; self.semantic={}; self.proposals=Counter(); self.dropped_proposals=0

    def add(self,a,b,source,cosine=None):
        if a==b: return
        pair=tuple(sorted((a,b))); self.proposals[source]+=1
        if pair in self.members:
            self.members[pair].add(source)
            if cosine is not None: self.semantic.setdefault(pair,{})[source]=float(cosine)
            return
        priority=int.from_bytes(rank('pair',*pair),'big')
        if len(self.members)>=self.cap:
            if (priority,pair)>=(-self.heap[0][0],self.heap[0][1]):
                self.dropped_proposals+=1; return
            _,old=heapq.heappop(self.heap); del self.members[old]; self.semantic.pop(old,None); self.dropped_proposals+=1
        self.members[pair]={source}; heapq.heappush(self.heap,(-priority,pair))
        if cosine is not None: self.semantic.setdefault(pair,{})[source]=float(cosine)


def candidate_pairs(data, groups, geometry, block_cap, global_cap, tick):
    pool=PairPool(global_cap); frozen=defaultdict(list); subjects=defaultdict(list)
    for i,r in data.items():
        frozen[groups[i]].append(i)
        if normalized(r['subject']): subjects[normalized(r['subject'])].append(i)
    truncated=Counter(); blocks=Counter()
    for source,index in (('frozen_group',frozen),('normalized_subject',subjects)):
        for key,members in sorted(index.items(),key=lambda kv:rank(source,kv[0])):
            if len(members)<2: continue
            blocks[source]+=1; truncated[source]+=int(len(members)*(len(members)-1)//2>block_cap)
            for a,b in sampled_pairs(members,block_cap,source+'|'+key): pool.add(a,b,source)
            if blocks[source]%64==0: tick('pair candidates '+source,quiet=True)
    for r in geometry:
        for neighbor in r['neighbors']:
            pool.add(r['id'],neighbor['id'],f"semantic_{r['space']}_{r['task']}_fold{r['fold']}",neighbor['cosine'])
    return pool,dict(candidate_proposals_by_source=dict(pool.proposals),examined_unique_candidates=len(pool.members),
        dropped_or_evicted_proposals=pool.dropped_proposals,global_cap=global_cap,block_cap=block_cap,
        truncated_blocks=dict(truncated),blocks=dict(blocks),empty_subjects_excluded_from_subject_blocks=sum(not normalized(r['subject']) for r in data.values()),
        semantic_query_count=len({r['id'] for r in geometry}),semantic_scope='selected_Q1_Q2_queries_only',
        rate_denominator='examined_unique_candidate_pairs_not_corpus_all_pairs')


def near_relations(data, truth, groups, pool, tick):
    # Cache only lexical sets under a small bounded LRU; long tickets must not multiply RAM.
    from functools import lru_cache
    @lru_cache(maxsize=256)
    def views(i):
        r=data[i]; text=normalized(r['subject']+' '+r['text'])
        return shingles(text),shingles(template_view(text))
    counts={s:Counter() for s in ('EC_all_native','EC_benchmark','EU_oracle')}; evidence=[]; strata=defaultdict(Counter)
    for pos,((a,b),sources) in enumerate(sorted(pool.members.items(),key=lambda kv:rank('pair',*kv[0]))):
        ra,rb=data[a],data[b]
        raw=(ra['subject'],ra['text'])==(rb['subject'],rb['text'])
        norm=(normalized(ra['subject']),normalized(ra['text']))==(normalized(rb['subject']),normalized(rb['text']))
        av,at=views(a); bv,bt=views(b); lexical=jaccard(av,bv); template=jaccard(at,bt)
        semantic=pool.semantic.get((a,b),{})
        semantic95=any(v>=.95 for v in semantic.values()); semantic99=any(v>=.99 for v in semantic.values())
        relation='raw_exact' if raw else 'normalized_exact' if norm else 'lexical_near' if lexical is not None and lexical>=.9 else 'template_only' if template is not None and template>=.8 else 'semantic_only' if semantic95 else 'below_threshold'
        flags=dict(raw_exact=raw,normalized_exact=norm,lexical_near=lexical is not None and lexical>=.9,
                   template_similar=template is not None and template>=.8,semantic_ge_095=semantic95,semantic_ge_099=semantic99)
        scopes=['EC_all_native']
        if eligible('EC',truth[a]) and eligible('EC',truth[b]): scopes.append('EC_benchmark')
        if eligible('EU',truth[a]) and eligible('EU',truth[b]): scopes.append('EU_oracle')
        for scope in scopes:
            col=2 if scope=='EU_oracle' else 0; conflict=truth[a][col]!=truth[b][col]
            c=counts[scope]; c['examined']+=1; c[relation]+=1; c['label_conflict_all_examined']+=conflict
            c[relation+'_conflict']+=conflict
            for name,on in flags.items():
                c['flag_'+name]+=on; c['flag_'+name+'_conflict']+=bool(on and conflict)
            for lab in set((truth[a][col],truth[b][col])):
                strata[scope,lab]['examined_pairs_touching_class']+=1
                strata[scope,lab]['related_conflicts']+=bool(conflict and relation!='below_threshold')
        if relation!='below_threshold':
            evidence.append(dict(ids=[a,b],sources=sorted(sources),relation=relation,flags=flags,
                same_frozen_group=groups[a]==groups[b],lexical_jaccard=lexical,template_jaccard=template,semantic_cosine_by_space_task_fold=semantic,
                category_conflict=truth[a][0]!=truth[b][0],urgency_conflict=truth[a][2]!=truth[b][2]))
        if pos%128==0: tick(f'near pairs {pos}/{len(pool.members)}',quiet=True)
    return dict(by_scope={k:dict(v) for k,v in counts.items()},by_class={s:{c:dict(v) for (ss,c),v in strata.items() if ss==s} for s in counts},
                interpretation='candidate_conditioned_relations_not_label_correctness'),evidence


def text_structure(data, truth, array, ids, predictions, tick):
    index={i:j for j,i in enumerate(ids)}; observations=[]; private=[]
    for pos,(i,r) in enumerate(data.items()):
        subject,body=r['subject'],r['text']; sw=set(normalized(subject).split()); bw=set(normalized(body).split())
        vector=array[index[i]]; a=vector[:384]; b=vector[384:]; denom=float(np.linalg.norm(a)*np.linalg.norm(b))
        matches={name:{field:[(m.start(),m.end()) for m in regex.finditer(text)] for field,text in (('subject',subject),('body',body))} for name,regex in COMPILED.items()}
        counts={name:sum(map(len,fields.values())) for name,fields in matches.items()}
        rec=dict(id=i,subject_words=len(subject.split()),body_words=len(body.split()),
            subject_chars=len(subject),body_chars=len(body),subject_empty=not subject.strip(),body_empty=not body.strip(),
            subject_word_coverage=len(sw & bw)/len(sw) if sw else None,word_jaccard=jaccard(sw,bw),
            subject_substring=bool(normalized(subject) and normalized(subject) in normalized(body)),
            field_cosine=float(np.clip(np.dot(a,b)/denom,-1,1)) if denom>0 and subject.strip() and body.strip() else None,
            markers=counts,marker_spans=matches)
        observations.append(rec)
        if any(counts[k] for k in WORKFLOW):
            private.append(dict(id=i,workflow_markers={k:matches[k] for k in WORKFLOW if counts[k]}))
        if pos%256==0: tick(f'text structure {pos}/{len(data)}',quiet=True)
    result={}; availability={}
    for task,classes in (('EC_all_native',sorted({t[0] for t in truth.values()},key=int)),('EU_native',('0','1','2','3'))):
        col=0 if task=='EC_all_native' else 2; result[task]={}
        for c in classes:
            rows=[r for r in observations if truth[r['id']][col]==c]
            result[task][c]=dict(rows=len(rows),
                measurements={k:describe([r[k] for r in rows]) for k in ('subject_words','body_words','subject_chars','body_chars','subject_word_coverage','word_jaccard','field_cosine')},
                subject_empty=sum(r['subject_empty'] for r in rows),body_empty=sum(r['body_empty'] for r in rows),
                subject_substring_rows=sum(r['subject_substring'] for r in rows),
                marker_rows={k:sum(r['markers'][k]>0 for r in rows) for k in PATTERNS},
                marker_occurrences={k:sum(r['markers'][k] for r in rows) for k in PATTERNS},
                matched_marker_characters={k:sum(end-start for r in rows for spans in r['marker_spans'][k].values() for start,end in spans) for k in PATTERNS})
    for k in WORKFLOW:
        rows=[r for r in observations if r['markers'][k]]
        availability[k]=dict(regex=PATTERNS[k],status='unknown',primary_source_evidence=None,rows=len(rows),
            by_field={f:sum(bool(r['marker_spans'][k][f]) for r in rows) for f in ('subject','body')},
            category_support=dict(Counter(truth[r['id']][0] for r in rows)),urgency_support=dict(Counter(truth[r['id']][2] for r in rows)))
    errors={}
    for task,refs in predictions.items():
        errors[task]={}
        for name,pred in refs.items():
            errors[task][name]={}
            for state in ('correct','wrong'):
                chosen=[r for r in observations if eligible(task,truth[r['id']]) and (pred[r['id']]==truth[r['id']][0 if task=='EC' else 2])==(state=='correct')]
                errors[task][name][state]=dict(rows=len(chosen),marker_rows={k:sum(r['markers'][k]>0 for r in chosen) for k in PATTERNS})
    return dict(by_class=result,error_strata=errors,heuristic_patterns=PATTERNS,
        limitations=['Surface markers can be absent after source preprocessing.','No chronology or native codebook inferred.','No latest-message extraction or model-input transformation.']),dict(
        ledger=availability,automatic_verified_fields=0,interpretation='presence_does_not_prove_target_leakage'),private
