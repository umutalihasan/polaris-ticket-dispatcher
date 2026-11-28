"""FIX1 regression: synthetic filesystem only. No model, dataset, Torch or fits."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from src.ml.research_r66_d01_fix1_runtime import (REVISION,same_protocol,scratch_path,
    environment_map,zero_fit_failure,inventory_matches)

class RuntimeFixContracts(unittest.TestCase):
    def test_experimental_protocol_unchanged(self):
        original=dict(policy='p',seed=90400,claim='old',completion='old',legacy_prerequisites={})
        current=dict(original,runtime_fix=REVISION,recovery_parent={},claim='new',completion='new')
        same_protocol(original,current)
        for key,value in [('seed',9),('new_sampling',True),('policy','changed')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                other=dict(current); other[key]=value; same_protocol(original,other)

    def test_stage_and_destination_validation(self):
        p=Path.cwd().resolve()
        self.assertEqual(scratch_path(p,'encoder'),p/'_runtime/encoder')
        for stage in ('../outside','unknown',''):
            with self.assertRaises(ValueError): scratch_path(p,stage)
        with self.assertRaises(ValueError): scratch_path(Path('relative'),'encoder')

    def test_all_environment_destinations_are_scoped(self):
        p=Path.cwd().resolve()/'synthetic-scratch'
        values=environment_map(p)
        self.assertEqual(values['TMP'],values['TEMP'])
        self.assertEqual(values['TMP'],values['TMPDIR'])
        self.assertTrue(all(Path(v).is_relative_to(p) for v in values.values()))
        self.assertEqual(Path(values['TORCHINDUCTOR_CACHE_DIR']),p/'inductor')

    def test_nonzero_or_other_failed_attempt_rejected(self):
        failure=dict(status='failed_preserved_no_retry',accepted_completed_fits=0,
            attempts=[dict(stage='encoder',fold=0)],error_type='ValueError')
        start=dict(fold=0,optimizer_steps=0)
        log="m=Model(ROOT,'S02',10,(8,4,False),90400+f); opt=None\ntempfile.py\nmodeling_bert.py\ntorch\\_dynamo\\package.py\nValueError: D01_UNLISTED_WRITE_BLOCKED"
        zero_fit_failure(failure,start,log)
        bad=dict(failure,accepted_completed_fits=1)
        with self.assertRaises(ValueError): zero_fit_failure(bad,start,log)
        with self.assertRaises(ValueError): zero_fit_failure(failure,dict(start,optimizer_steps=1),log)
        with self.assertRaises(ValueError): zero_fit_failure(failure,start,log+'\nR66D01_STEP')
        with self.assertRaises(ValueError): zero_fit_failure(failure,start,'other traceback')

    def test_unexpected_parent_checkpoint_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); parent='failed'; p=root/parent; p.mkdir()
            for n in ('plan.json','failure.json'): (p/n).touch()
            files={}
            for f in (0,1,2):
                dest=p/f'fold{f}'; dest.mkdir()
                for n in ('scope.json','auxiliary.npz'):
                    (dest/n).touch(); files[parent+f'/fold{f}/'+n]='pin'
            inventory_matches(root,parent,files)
            (p/'fold0/checkpoint.safetensors').touch()
            with self.assertRaises(ValueError): inventory_matches(root,parent,files)

    def child(self,body):
        code="""
import os, sys, tempfile
from pathlib import Path
from src.ml import research_r66_d01_fix1_io as io
from src.ml.research_r66_d01_fix1_runtime import scratch_path, activate_scratch
root=Path(sys.argv[1]).resolve(); io.ROOT=root; io.MODEL=root/'runs/model'
dest=root/'runs/fold0'; dest.mkdir(parents=True)
(root/'data').mkdir()
p=scratch_path(dest,'encoder')
io.audit_guard([dest],allow_train=False,scratch=[p])
activate_scratch(dest,'encoder')
"""+body+"""
"""
        # Parent process owns cleanup; the child audit hook is never disabled.
        with tempfile.TemporaryDirectory() as directory:
            result=subprocess.run([sys.executable,'-B','-c',code,directory],capture_output=True,text=True,
                env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_tempfile_and_cache_enumeration_under_guard(self):
        self.child("""
assert Path(tempfile.gettempdir())==p/'tmp'
with tempfile.TemporaryFile(mode='w+b') as stream:
    stream.write(b'synthetic'); stream.seek(0); assert stream.read()==b'synthetic'
cache=Path(os.environ['TORCHINDUCTOR_CACHE_DIR']); (cache/'small.txt').write_text('synthetic')
assert 'small.txt' in os.listdir(cache)
""")

    def test_external_write_and_data_enumeration_stay_blocked(self):
        self.child("""
try: (root/'outside.txt').write_text('must not be written')
except ValueError: pass
else: raise AssertionError('external write allowed')
assert not (root/'outside.txt').exists()
try: list((root/'data').iterdir())
except PermissionError: pass
else: raise AssertionError('data enumeration allowed')
try: (root/'data/validation.csv').open('rb')
except ValueError: pass
else: raise AssertionError('closed data path allowed')
try: list(dest.iterdir())
except PermissionError: pass
else: raise AssertionError('run enumeration outside scratch allowed')
""")

    def test_existing_scratch_cannot_be_reused(self):
        self.child("""
try: activate_scratch(dest,'encoder')
except FileExistsError: pass
else: raise AssertionError('scratch silently reused')
""")

if __name__=='__main__': unittest.main()
