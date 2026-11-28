"""Synthetic-only tests of the new auditor; no project dataset fixtures."""
import csv
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import audit_praktikum09_r6_hybrid as audit


class HybridAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='polaris-audit-unit-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / 'reports').mkdir()
        self.mock = patch.object(audit, 'ROOT', self.root)
        self.mock.start()
        self.addCleanup(self.mock.stop)

    def csv_file(self, rows):
        dest = self.root / 'artifacts'
        dest.mkdir(exist_ok=True)
        path = dest / 'predictions.csv'
        with path.open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(['id','fold','predicted','confidence','score_0','score_1','score_2','score_semantics'])
            w.writerows(rows)
        return {'predictions.csv': hashlib.sha256(path.read_bytes()).hexdigest()}

    def read(self, rows):
        files = self.csv_file(rows)
        return audit.predictions('artifacts', files, 'predictions.csv', 'EU',
                                 {'a': ('4','0','0')}, {'a': 1})

    def test_probability_round_trip(self):
        self.assertEqual(self.read([['a',1,'0',.6,.6,.3,.1,'raw_probability']]),
                         {'a': [.6,.3,.1]})

    def test_duplicate_and_foreign_fold_rejected(self):
        row = ['a',1,'0',.6,.6,.3,.1,'raw_probability']
        with self.assertRaisesRegex(ValueError, 'ID/fold'):
            self.read([row, row])
        with self.assertRaisesRegex(ValueError, 'ID/fold'):
            self.read([['a',0,'0',.6,.6,.3,.1,'raw_probability']])

    def test_invalid_scores_and_confidence_rejected(self):
        for row in (['a',1,'0',.6,.6,.3,.2,'raw_probability'],
                    ['a',1,'1',.6,.6,.3,.1,'raw_probability'],
                    ['a',1,'0',.9,.6,.3,.1,'raw_probability'],
                    ['a',1,'0',.6,.6,.3,.1,'margin']):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.read([row])

    def test_corrupt_fingerprint_rejected(self):
        files = self.csv_file([['a',1,'0',.6,.6,.3,.1,'raw_probability']])
        files['predictions.csv'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            audit.predictions('artifacts', files, 'predictions.csv', 'EU', {'a': ('4','0','0')}, {'a': 1})

    def test_aggregate_cannot_overwrite_or_escape(self):
        name = 'reports/audit.json'
        audit.write_report(name, {'new_cv_fits': 0})
        original = (self.root / name).read_bytes()
        with self.assertRaises(FileExistsError):
            audit.write_report(name, {'new_cv_fits': 999})
        self.assertEqual(original, (self.root / name).read_bytes())
        for value in ('runs/new.json', 'reports/../new.json', 'reports/nested/new.json',
                      'reports/a\\b.json', 'reports/C:bad.json'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit.report_destination(value)

    def test_aggregate_mismatch_is_not_tolerated(self):
        audit.assert_close({'x':[.1,2]}, {'x':[.1,2]}, 'synthetic')
        for a, b in (({'x':[.1,2]}, {'x':[.2,2]}), ({'x':1}, {'y':1}), ([1], [1,2])):
            with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                audit.assert_close(a, b, 'synthetic')


if __name__ == '__main__':
    unittest.main()
