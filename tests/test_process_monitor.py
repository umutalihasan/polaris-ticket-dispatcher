"""Синтетические процессы и mock identities; ни моделей, ни dataset/fit."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock
import uuid

from src import process_monitor as m


def process(pid, created, parents=()):
    p = Mock()
    p.pid = pid
    p.create_time.return_value = created
    p.parents.return_value = list(parents)
    p.is_running.return_value = True
    p.status.return_value = 'running'
    p.memory_info.return_value.rss = 100
    return p


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.launcher = process(10, 100.)
        self.worker = process(20, 101., [self.launcher])
        self.factory = Mock(return_value=self.worker)
        self.hello = dict(kind='ready', token='fixture', pid=20, created=101.)

    def test_descendant_handshake(self):
        self.assertIs(m.validate_handshake(self.hello, 'fixture', self.launcher, self.factory), self.worker)

    def test_wrong_nonce_rejected_before_PID_lookup(self):
        with self.assertRaises(m.MonitorError):
            m.validate_handshake(self.hello, 'other', self.launcher, self.factory)
        self.factory.assert_not_called()

    def test_reused_PID_creation_time_rejected(self):
        self.worker.create_time.return_value = 102.
        with self.assertRaisesRegex(m.MonitorError, 'creation time'):
            m.validate_handshake(self.hello, 'fixture', self.launcher, self.factory)

    def test_unrelated_process_rejected(self):
        self.worker.parents.return_value = []
        with self.assertRaisesRegex(m.MonitorError, 'not owned'):
            m.validate_handshake(self.hello, 'fixture', self.launcher, self.factory)

    def test_job_membership_required(self):
        job = Mock()
        job.contains.return_value = False
        with self.assertRaisesRegex(m.MonitorError, 'outside'):
            m.validate_handshake(self.hello, 'fixture', self.launcher, self.factory, job)

    def test_preexisting_venv_child_attached_before_workload_gate(self):
        job = Mock()
        job.contains.side_effect = [False, True]
        self.assertIs(m.validate_handshake(self.hello, 'fixture', self.launcher, self.factory, job), self.worker)
        job.assign.assert_called_once_with(20)

    def test_boolean_and_negative_PIDs_rejected(self):
        for pid in (True, -1, 0, '20'):
            with self.subTest(pid=pid), self.assertRaises(m.MonitorError):
                m.validate_handshake(dict(self.hello, pid=pid), 'fixture', self.launcher, self.factory)

    def test_RSS_deduplicates_process_identity(self):
        second = process(30, 102.)
        rows = m.sample_processes([self.worker, self.worker, second])
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(rows.values()), 200)


class SyntheticProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polaris-monitor-unit-')
        self.scratch = Path(self.temp.name).resolve()
        self.assertTrue(self.scratch.is_relative_to(Path(tempfile.gettempdir()).resolve()))
        self.addCleanup(self.temp.cleanup)

    def execute(self, mode, backend):
        token = uuid.uuid4().hex
        command = [sys.executable, '-B', '-I', str(Path(m.__file__).resolve()), '--synthetic-worker', mode, '--token', token]
        return m.run_worker(command, cwd=self.scratch, env=os.environ.copy(), token=token,
                            backend=backend, timeout=10 if mode == 'tree' else 3)

    def test_PID_tree_normal_grandchild(self):
        result = self.execute('tree', 'pid-tree')
        self.assertGreaterEqual(result['monitor']['observed_processes'], 3)
        self.assertEqual(result['payload']['new_fits'], 0)
        self.assertEqual(result['monitor']['containment'], 'best_effort_pid_tree')
        self.assertTrue(set(result['payload']['descendant_pids']) <=
                        {v['pid'] for v in result['monitor']['observed_process_identities']})

    def test_PID_tree_orphan_is_failure_and_cleaned(self):
        with self.assertRaises(m.MonitorError) as caught:
            self.execute('orphan', 'pid-tree')
        self.assertIn('Descendant', str(caught.exception))
        self.assertTrue(caught.exception.report['cleanup_verified_for_observed_processes'])

    @unittest.skipUnless(os.name == 'nt', 'Windows Job Objects require Windows')
    def test_job_object_normal_grandchild(self):
        result = self.execute('tree', 'job')
        self.assertEqual(result['monitor']['containment'], 'job_object')
        self.assertGreaterEqual(result['monitor']['observed_processes'], 3)
        self.assertIn('job_peak_committed_bytes_not_RSS', result['monitor'])

    @unittest.skipUnless(os.name == 'nt', 'Windows Job Objects require Windows')
    def test_job_timeout_kills_descendants(self):
        with self.assertRaises(m.MonitorError) as caught:
            self.execute('timeout', 'job')
        self.assertIn('timeout', str(caught.exception))
        self.assertTrue(caught.exception.report['cleanup_verified_for_observed_processes'])

    @unittest.skipUnless(os.name == 'nt', 'Windows Job Objects require Windows')
    def test_job_bad_nonce_never_releases_workload_gate(self):
        with self.assertRaises(m.MonitorError) as caught:
            self.execute('wrong-token', 'job')
        self.assertIn('handshake', str(caught.exception))
        self.assertTrue(caught.exception.report['cleanup_verified_for_observed_processes'])


if __name__ == '__main__':
    unittest.main()
