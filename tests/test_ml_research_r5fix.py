import json
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import psutil
from src.ml import research_r5fix as f


class R5FixTests(unittest.TestCase):
    def test_sparse_monitor(self):
        m=f.MemoryMonitor(); m.start()
        try:
            r=m.result(False)
            self.assertEqual(r['combined_sampled_rss_bytes'],r['cpu_sampled_rss_bytes'])
            self.assertEqual(r['encoder_sampled_rss_bytes'],0)
            self.assertIsNone(r['actual_encoder_pid'])
        finally: m.close()

    def test_real_nested_process(self):
        code="import subprocess,sys; p=subprocess.Popen([sys.executable,'-c','import time; x=bytearray(16*1024*1024); time.sleep(20)']); print(p.pid,flush=True); sys.stdin.readline(); p.terminate(); p.wait()"
        p=subprocess.Popen([sys.executable,'-u','-c',code],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        m=f.MemoryMonitor(); m.start()
        try:
            m.attach(p.pid); pid=int(p.stdout.readline()); m.confirm(pid); time.sleep(.2)
            r=m.result(True)
            self.assertNotEqual(r['actual_encoder_pid'],r['launcher_pid'])
            self.assertIn(pid,r['observed_encoder_tree_pids'])
            self.assertGreater(r['actual_encoder_sampled_rss_bytes'],0)
            self.assertGreaterEqual(r['encoder_sampled_rss_bytes'],r['actual_encoder_sampled_rss_bytes'])
            self.assertEqual(r['combined_sampled_rss_bytes'],sum(r['combined_peak_components'].values()))
        finally:
            m.close(); p.stdin.write('\n'); p.stdin.flush(); p.wait(timeout=5); p.stdin.close(); p.stdout.close()

    def test_wrong_pid_rejected(self):
        m=f.MemoryMonitor(); m.launcher=Mock(pid=222)
        with patch.object(f,'tree_processes',return_value={222:m.launcher}):
            with self.assertRaises(ValueError): m.confirm(333)

    def test_sampled_sum_not_sum_of_maxima(self):
        parent=Mock(pid=100); parent.memory_info.side_effect=[Mock(rss=100),Mock(rss=50)]
        child=Mock(pid=200); child.memory_info.side_effect=[Mock(rss=20),Mock(rss=60)]; child.create_time.return_value=1
        m=f.MemoryMonitor(parent); m.launcher=child; m.actual=child
        with patch.object(f,'tree_processes',return_value={200:child}): m.sample(); m.sample()
        self.assertEqual(m.peaks['combined_sampled_rss_bytes'],120)
        self.assertEqual(m.peaks['cpu_sampled_rss_bytes']+m.peaks['encoder_sampled_rss_bytes'],160)

    def test_prediction_parity_rejected(self):
        keys=('profile','device','n','warmup_n','predicted_applicable','encoder_calls_per_measured_ticket','prediction_sha256','artifact_bytes','encoder_snapshot_bytes','total_model_bytes')
        r={k:1 for k in keys}; r.update(latency_ms={'p95':1},encoder_sampled_rss_bytes=100)
        self.assertTrue(f.compare(r,r)['prediction_parity'])
        with self.assertRaises(ValueError): f.compare(r,dict(r,prediction_sha256='changed'))

    def test_draft_scope(self):
        d=json.loads((Path(__file__).resolve().parents[1]/'configs/praktikum09-freeze-draft.json').read_text())
        ids={m for p in d['polaris_chains']+d['endava_chains'] for m in p['models']}
        self.assertEqual(len(ids),10); self.assertEqual(len(d['endava_chains']),3); self.assertEqual(len(d['polaris_chains']),2)
        self.assertEqual(d['status'],'draft_not_frozen'); self.assertFalse(d['validation_read']); self.assertFalse(d['final_test_read'])

    def test_monitor_fails_missing_actual(self):
        m=f.MemoryMonitor(); m.start()
        try:
            with self.assertRaises(ValueError): m.result(True)
        finally: m.close()
