"""Synthetic metadata, tempfile commits and mocked processes only. No model/fit/GPU."""
from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from src.ml.research_r66_recovery_state import FORMAT,FILES,pack,unpack,boundary,tensor_sections,commit_epoch,verify_epoch
from src.ml.research_r66_recovery_io import run_path

DUMMY_TENSORS={k:'synthetic' for k in ('model.weight','best_model.weight','optimizer.0.step','rng.cpu','rng.cuda.0')}


class RecoveryTests(unittest.TestCase):
    def metadata(self,epoch=1):
        return dict(format=FORMAT,epoch=epoch,fit_rows=65,optimizer_steps=epoch*3,next_epoch=epoch+1,next_draw_index=0,
            cuda_rng_devices=1,tensor_inventory={k:{'dtype':'synthetic','shape':[1]} for k in DUMMY_TENSORS})

    def serializer(self,tensors,path):
        Path(path).write_bytes(b'synthetic tensor content')

    def test_optimizer_metadata_preserves_integer_keys_tuples_and_booleans(self):
        value={0:{'step':3},'groups':[{'params':[0,1],'betas':(.9,.999),'foreach':None,'capturable':False,'lr':2e-5}]}
        restored=unpack(json.loads(json.dumps(pack(value))))
        self.assertEqual(restored,value); self.assertIs(type(next(iter(restored))),int)
        self.assertIs(type(restored['groups'][0]['betas']),tuple)

    def test_python_rng_state_roundtrips_without_advancing_rng(self):
        rng=random.Random(42); state=rng.getstate(); decoded=unpack(pack(state))
        self.assertEqual(state,decoded); self.assertEqual(state,rng.getstate())
        restored=random.Random(); restored.setstate(decoded)
        self.assertEqual(rng.random(),restored.random())

    def test_codec_does_not_mutate_original(self):
        data={'params':[1,2],'nested':(None,True,{3:4.})}; before=deepcopy(data)
        pack(data); self.assertEqual(data,before)

    def test_nonfinite_and_unsupported_metadata_rejected(self):
        for value in (float('nan'),float('inf'),object()):
            with self.assertRaises(ValueError): pack(value)

    def test_wrong_scalar_tag_type_rejected(self):
        with self.assertRaisesRegex(ValueError,'type|mismatch'): unpack({'kind':'int','value':True})
        with self.assertRaises(ValueError): unpack({'kind':'unknown'})

    def test_duplicate_metadata_keys_rejected(self):
        entry=dict(kind='dict',items=[[pack(1),pack('first')],[pack(1),pack('second')]])
        with self.assertRaisesRegex(ValueError,'duplicate'): unpack(entry)

    def test_real_fold_boundary_counters(self):
        for rows,last in ((18086,1698),(18139,1701),(18179,1707)):
            boundary(3,rows,last,4,0)

    def test_partial_epoch_and_pending_cursor_rejected(self):
        with self.assertRaisesRegex(ValueError,'incomplete'): boundary(2,18086,1000,3,0)
        with self.assertRaisesRegex(ValueError,'incomplete'): boundary(1,65,3,2,1)

    def test_model_only_snapshot_is_not_full_training_state(self):
        with self.assertRaisesRegex(ValueError,'RNG|state section'): tensor_sections({'model.weight'},1)

    def test_all_device_rng_states_required(self):
        tensor_sections(DUMMY_TENSORS,1)
        with self.assertRaisesRegex(ValueError,'CUDA RNG'): tensor_sections(DUMMY_TENSORS,2)

    def test_receipt_is_last_and_valid_commit_is_verifiable(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            def save(tensors,path):
                self.assertFalse((Path(path).parent/'receipt.json').exists())
                self.assertFalse((Path(path).parent/'state.json').exists())
                self.serializer(tensors,path)
            receipt=commit_epoch(parent,self.metadata(),DUMMY_TENSORS,save)
            meta,checked=verify_epoch(parent/'epoch1')
            self.assertEqual(receipt,checked); self.assertEqual(meta['optimizer_steps'],3)
            self.assertEqual(set(receipt['files']),set(FILES[:2]))

    def test_existing_epoch_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp); commit_epoch(parent,self.metadata(),DUMMY_TENSORS,self.serializer)
            before=(parent/'epoch1/training-state.safetensors').read_bytes()
            with self.assertRaises(FileExistsError): commit_epoch(parent,self.metadata(),DUMMY_TENSORS,self.serializer)
            self.assertEqual(before,(parent/'epoch1/training-state.safetensors').read_bytes())

    def test_failed_serializer_keeps_partial_and_has_no_commit_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            def fail(tensors,path):
                Path(path).write_bytes(b'partial'); raise RuntimeError('synthetic interruption')
            with self.assertRaises(RuntimeError): commit_epoch(parent,self.metadata(),DUMMY_TENSORS,fail)
            self.assertTrue((parent/'epoch1/training-state.safetensors.partial').exists())
            self.assertFalse((parent/'epoch1/receipt.json').exists())
            with self.assertRaises(FileNotFoundError): verify_epoch(parent/'epoch1')

    def test_corrupt_tensor_file_rejected_without_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp); commit_epoch(parent,self.metadata(),DUMMY_TENSORS,self.serializer)
            path=parent/'epoch1/training-state.safetensors'; path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'hash mismatch'): verify_epoch(parent/'epoch1')
            self.assertEqual(path.read_bytes(),b'changed')

    def test_incomplete_tensor_inventory_stops_before_directory_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'inventory'):
                commit_epoch(Path(tmp),self.metadata(),{},self.serializer)
            self.assertFalse((Path(tmp)/'epoch1').exists())

    def test_metadata_corruption_rejected_by_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp); commit_epoch(parent,self.metadata(),DUMMY_TENSORS,self.serializer)
            (parent/'epoch1/state.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'hash mismatch'): verify_epoch(parent/'epoch1')

    def test_recovery_output_path_rejects_parent_and_foreign_runs(self):
        for name in ('runs/p097r66b-20261127T185843Z-d7271bd9','../elsewhere','data/final_test.csv'):
            with self.assertRaisesRegex(ValueError,'recovery run path'): run_path(name)

    def test_timeout_kills_exact_child_once_without_retry(self):
        from scripts.run_praktikum09_r66_recovery import child
        with patch('scripts.run_praktikum09_r66_recovery.semantic_python',return_value=Path('synthetic')), \
             patch('scripts.run_praktikum09_r66_recovery.subprocess.Popen') as factory:
            process=factory.return_value; process.poll.return_value=None
            process.communicate.side_effect=subprocess.TimeoutExpired('synthetic',1800)
            with self.assertRaises(subprocess.TimeoutExpired): child({},['--fit-worker','0'],1800)
            process.kill.assert_called_once(); process.wait.assert_called_once(); factory.assert_called_once()

    def test_interrupt_kills_exact_child_once_without_retry(self):
        from scripts.run_praktikum09_r66_recovery import child
        with patch('scripts.run_praktikum09_r66_recovery.semantic_python',return_value=Path('synthetic')), \
             patch('scripts.run_praktikum09_r66_recovery.subprocess.Popen') as factory:
            process=factory.return_value; process.poll.return_value=None; process.communicate.side_effect=KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt): child({},['--fit-worker','0'],1800)
            process.kill.assert_called_once(); factory.assert_called_once()

    def test_successful_child_returns_receipt_without_starting_second_process(self):
        from scripts.run_praktikum09_r66_recovery import child
        with patch('scripts.run_praktikum09_r66_recovery.semantic_python',return_value=Path('synthetic')), \
             patch('scripts.run_praktikum09_r66_recovery.subprocess.Popen') as factory:
            process=factory.return_value; process.returncode=0; process.communicate.return_value=('synthetic receipt','')
            self.assertEqual(child({},['--semantic-preflight'],180,True),'synthetic receipt')
            factory.assert_called_once(); process.kill.assert_not_called()

    def test_manifest_covers_nine_full_epoch_states(self):
        from scripts.run_praktikum09_r66_recovery import OUTPUTS
        self.assertEqual(len(OUTPUTS),83)
        self.assertTrue({f'fold{f}/epoch{e}/{name}' for f in (0,1,2) for e in (1,2,3) for name in FILES}<=OUTPUTS)


if __name__=='__main__': unittest.main()
