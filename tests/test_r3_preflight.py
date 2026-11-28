import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from scripts import run_praktikum09_r3_preflight as r

class PreflightTests(unittest.TestCase):
    def test_fixed_budget(self):
        self.assertEqual(len(r.IDS),7); self.assertEqual(len(r.FILES),42)
    def test_path_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            for bad in ('../x','/x','x\\y','C:x','x/./y'):
                with self.assertRaises(ValueError): r.safe(d,bad)
    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,'x').write_bytes(b'abc')
            self.assertEqual(r.read(d,'x',hashlib.sha256(b'abc').hexdigest()),b'abc')
            with self.assertRaises(ValueError): r.read(d,'x','0'*64)
    def test_hardlink(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            a=Path(d,'a'); a.write_text('x'); os.link(a,Path(d,'b'))
            with self.assertRaises(ValueError): r.safe(d,'a')
    def test_scope(self):
        rows=[dict(category='4',ticket_type='0',urgency='2'),dict(category='2',ticket_type='0',urgency='0'),dict(category='4',ticket_type='1',urgency='3')]
        self.assertEqual([len(x) for x in r.scopes(rows).values()],[2,2])
    def test_language(self):
        rows=[dict(subject='A long enough English sentence',text='technical issue'),dict(subject='',text='abc'),dict(subject='A long enough English sentence',text='another technical issue')]
        detect=lambda _: [SimpleNamespace(lang='en',prob=.99)]
        a=r.language_sample(rows,3,907,detect)
        self.assertEqual(a,r.language_sample(rows,3,907,detect)); self.assertEqual(a['counts'],{'en':2,'unknown_short':1})
        self.assertEqual(a['english_share_all_sample'],2/3)
    def test_ambiguity(self):
        rows=[dict(subject='A long enough English sentence',text='technical issue')]
        self.assertEqual(r.language_sample(rows,1,1,lambda _: [SimpleNamespace(lang='en',prob=.5)])['counts'],{'unknown_ambiguous':1})
    def test_script(self):
        rows=[dict(subject='hello',text=''),dict(subject='hello',text='привет'),dict(subject='123',text='')]
        self.assertEqual(r.script_profile(rows),{'latin_only':1,'contains_non_latin':1,'no_letters':1})
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d,r.R2); base.mkdir(parents=True)
            meta={'policy':'endava-r2-sparse-v1','attempted_fits':21,'completed_configs':7,'failed_configs':0,'validation_read':False,'final_test_read':False,'deployable':False,'fold_hashes':{'endava-native-v1':r.FOLD_PIN},'provenance':{'legacy':{'train_sha256':{'endava-native-v1':r.TRAIN_PIN},'source_sha256':{}},'source_sha256':{}}}
            rows=[dict(id=c,status='completed',attempted_fits=3,fingerprint=str(i)) for i,c in enumerate(sorted(r.IDS))]
            files={}
            for f in r.FILES:
                p=base/f;p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps(meta if f=='metadata.json' else rows if f=='registry.json' else {})); files[f]=r.sha(p.read_bytes())
            (base/'status.json').write_text(json.dumps({'status':'completed'})); m=base/'manifest.json'; m.write_text(json.dumps(dict(status='completed',deployable=False,files=files))); pin=r.sha(m.read_bytes())
            self.assertEqual(r.verify_r2(d,pin)['verified_files'],42)
            (base/'ranking.csv').write_text('tampered')
            with self.assertRaises(ValueError): r.verify_r2(d,pin)
if __name__=='__main__': unittest.main()
