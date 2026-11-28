"""Small synthetic dictionaries only; no dataset I/O or model fitting."""
from copy import deepcopy
import json
import unittest

from src.ml.research_r66_review import (
    MODELS, selection, template, aggregate, render_html, summary_name,
)


class ReviewTests(unittest.TestCase):
    def fixture(self):
        truth = {}; folds = {}; groups = {}; predictions = {m:{} for m in MODELS}
        for label,n in (('1',2),('3',2),('12',1),('4',4),('5',4)):
            for j in range(n):
                i = f'c{label}-{j}'
                truth[i] = (label,'0','1'); folds[i] = j%3; groups[i] = i
                for m in MODELS:
                    predictions[m][i] = label if j < 2 else '1'
        groups['c4-3'] = groups['c5-3'] = 'mixed'
        return truth,folds,groups,predictions

    def sample(self):
        return selection(*self.fixture(),control_quota=1,mixed_limit=1)

    def complete(self, records):
        rows = template(records)
        for row in rows:
            row.update(topic_clear='yes',text_distinction='uncertain',missing_context='uncertain',
                       semantics='unknown',template_variation='no',evidence='sufficient',observation='semantics_unknown')
        return rows

    def test_all_rare_rows_and_unique_ids(self):
        records,pairs,public = self.sample()
        truth,_,_,_ = self.fixture()
        rare = {i for i,t in truth.items() if t[0] in ('1','3','12')}
        self.assertTrue(rare <= {r['id'] for r in records})
        self.assertEqual(len(records),len({r['id'] for r in records}))
        self.assertEqual(len(records),len({r['review_id'] for r in records}))
        self.assertLessEqual(len(records),11)
        self.assertEqual(public['cohorts']['all_ec12']['selected'],1)

    def test_selection_deterministic_under_input_order(self):
        args = self.fixture()
        original = selection(*args,control_quota=1,mixed_limit=1)
        a,b,c,d = args
        reordered = selection(dict(reversed(list(a.items()))),dict(reversed(list(b.items()))),
                              dict(reversed(list(c.items()))),d,control_quota=1,mixed_limit=1)
        self.assertEqual(original,reordered)

    def test_mixed_pairs_refer_to_two_distinct_labels(self):
        records,pairs,public = self.sample(); by = {r['review_id']:r for r in records}
        self.assertEqual(len(pairs),1)
        pair = pairs[0]['review_ids']
        self.assertEqual(len(pair),2)
        self.assertNotEqual(by[pair[0]]['category'],by[pair[1]]['category'])
        self.assertEqual(by[pair[0]]['group'],by[pair[1]]['group'])
        self.assertEqual(public['mixed_label_groups'],1)

    def test_shortage_does_not_duplicate_or_change_cohort(self):
        records,_,public = selection(*self.fixture(),control_quota=9,mixed_limit=20)
        self.assertEqual(public['cohorts']['ec4_all_correct']['requested'],9)
        self.assertEqual(public['cohorts']['ec4_all_correct']['selected'],2)
        self.assertEqual(len(records),len({r['id'] for r in records}))

    def test_group_crossing_and_reference_holes_rejected(self):
        truth,folds,groups,p = self.fixture()
        groups['c1-1'] = groups['c3-0']
        with self.assertRaisesRegex(ValueError,'crosses folds'):
            selection(truth,folds,groups,p)
        truth,folds,groups,p = self.fixture()
        del p[MODELS[0]]['c1-0']
        with self.assertRaisesRegex(ValueError,'coverage'):
            selection(truth,folds,groups,p)

    def test_blank_template_is_pending(self):
        records,_,_ = self.sample()
        result = aggregate(records,template(records))
        self.assertEqual(result['status'],'partial')
        self.assertEqual(result['overall']['pending'],len(records))
        self.assertEqual(result['overall']['completed'],0)

    def test_completed_and_partial_counts_have_explicit_denominators(self):
        records,_,_ = self.sample(); rows = self.complete(records)
        result = aggregate(records,rows)
        self.assertEqual(result['status'],'complete')
        self.assertEqual(result['overall']['completed'],len(records))
        rows[0]['topic_clear'] = ''
        partial = aggregate(records,rows)
        self.assertEqual(partial['status'],'partial')
        self.assertEqual(partial['overall']['completed'],len(records)-1)
        self.assertEqual(partial['overall']['in_progress'],1)

    def test_annotation_tampering_and_duplicates_rejected(self):
        records,_,_ = self.sample(); rows = self.complete(records)
        changed = deepcopy(rows); changed[0]['category'] = '11'
        with self.assertRaisesRegex(ValueError,'immutable'):
            aggregate(records,changed)
        changed = deepcopy(rows); changed[1] = changed[0]
        with self.assertRaisesRegex(ValueError,'duplicate'):
            aggregate(records,changed)
        with self.assertRaisesRegex(ValueError,'row coverage'):
            aggregate(records,rows[:-1])

    def test_choices_and_verified_semantics_need_evidence(self):
        records,_,_ = self.sample(); rows = self.complete(records)
        rows[0]['topic_clear'] = 'invented'
        with self.assertRaisesRegex(ValueError,'choice'):
            aggregate(records,rows)
        rows[0]['topic_clear'] = 'yes'; rows[0]['semantics'] = 'verified'
        with self.assertRaisesRegex(ValueError,'primary source'):
            aggregate(records,rows)
        rows[0]['semantics_source'] = 'synthetic-codebook-reference'
        self.assertEqual(aggregate(records,rows)['status'],'complete')

    def test_public_summary_excludes_private_text_and_notes(self):
        records,_,_ = self.sample(); rows = self.complete(records)
        rows[0]['notes'] = 'PRIVATE_NOTE_SECRET'
        rows[0]['semantics_source'] = 'PRIVATE_SOURCE_SECRET'
        for r in records:
            r.update(subject='PRIVATE_SUBJECT_SECRET',text='PRIVATE_BODY_SECRET')
        raw = json.dumps(aggregate(records,rows))
        self.assertNotIn('PRIVATE_',raw)
        self.assertNotIn(records[0]['review_id'],raw)

    def test_html_escapes_ticket_content_and_has_no_scripts(self):
        records,pairs,_ = self.sample()
        for r in records:
            r.update(subject='<script>alert(1)</script>',text='<img src=x onerror=alert(1)>')
        rendered = render_html(records,pairs)
        self.assertNotIn('<script>',rendered)
        self.assertNotIn('<img ',rendered)
        self.assertIn('&lt;script&gt;',rendered)
        self.assertIn('default-src',rendered)

    def test_summary_filename_cannot_escape_run(self):
        self.assertEqual(summary_name('aggregate-review-v2.json'),'aggregate-review-v2.json')
        for value in ('../aggregate-review.json','C:/other.json','aggregate-review/next.json',
                      'review.csv','aggregate-review.json/..','aggregate-review\\escape.json'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                summary_name(value)


if __name__ == '__main__':
    unittest.main()
