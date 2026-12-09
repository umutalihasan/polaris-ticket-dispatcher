"""Praktikum 12 text validation and opt-in latency checks for a local QA clone."""

import csv
import hashlib
import json
import os
import platform
import subprocess
import unittest
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from services.protocol import POLARIS, Problem, ticket_text


class TicketTextTests(unittest.TestCase):
    def test_outer_spaces_are_preserved(self):
        body = {'subject': '  Sign-in issue  ', 'text': '  The team cannot sign in.  '}
        self.assertEqual(ticket_text(body.copy()), body)

    def test_whitespace_only_fields_return_422(self):
        valid = {'subject': 'Sign-in issue', 'text': 'The team cannot sign in.'}
        for field in ('subject', 'text'):
            with self.subTest(field=field):
                with self.assertRaises(Problem) as caught:
                    ticket_text({**valid, field: '   '})
                data = caught.exception.data
                self.assertEqual((data['status'], data['code']), (422, 'VALIDATION_ERROR'))
                self.assertIn(field, [error['field'] for error in data['errors']])


@unittest.skipUnless(os.environ.get('POLARIS_P12_LATENCY_TEST') == '1',
                     'Set POLARIS_P12_LATENCY_TEST=1 to measure the running QA clone')
class PredictionLatencyTests(unittest.TestCase):
    def test_ten_new_tickets_within_two_seconds(self):
        import httpx

        from services.core import VERSION
        from services.management import HOME, authenticated

        root = HOME.parents[1]
        self.assertEqual(Path.cwd().resolve(), root, 'Run from the QA clone root')
        self.assertFalse((HOME / 'offline.flag').exists(), 'Remove the QA offline flag first')
        git_args = {'cwd': root, 'capture_output': True, 'text': True, 'check': True, 'timeout': 10}
        sha = subprocess.run(['git', 'rev-parse', 'HEAD'], **git_args).stdout.strip()
        status = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], **git_args)
        self.assertEqual(status.stdout, '', 'The application checkout must have clean tracked sources')

        base = 'http://127.0.0.1:8000'
        workspace = f'/api/v2/workspaces/{POLARIS}'
        payload = {'subject': 'Sign-in issue', 'text': 'The team cannot sign in.'}
        samples, limit = 10, 2.0
        rows, blocker = [], None
        ticket_ids, model_versions = set(), set()
        with httpx.Client(base_url=base, trust_env=False, timeout=10) as client:
            session = authenticated(client)['session']
            headers = {'X-CSRF-Token': session['csrf_token'], 'X-Recovery-Epoch': session['recovery_epoch']}
            capabilities = client.get(workspace + '/capabilities').raise_for_status().json()
            self.assertTrue(capabilities['prediction_ready'], 'Core reports that Polaris ML is unavailable')
            for index in range(1, samples + 1):
                try:
                    created = client.post(workspace + '/tickets', json=payload,
                                          headers={**headers, 'Idempotency-Key': str(uuid4())})
                except httpx.RequestError as exc:
                    blocker = f'Request {index}: create ticket {type(exc).__name__}'
                    break
                if created.status_code != 201:
                    blocker = f'Request {index}: create ticket HTTP {created.status_code}'
                    break
                try:
                    ticket_id = created.json()['ticket_id']
                except (ValueError, KeyError, TypeError):
                    ticket_id = None
                if not isinstance(ticket_id, str) or not ticket_id or ticket_id in ticket_ids:
                    blocker = f'Request {index}: missing or reused ticket ID'
                    break
                ticket_ids.add(ticket_id)
                predict_url = f'{workspace}/tickets/{ticket_id}/predict'
                predict_headers = {**headers, 'Idempotency-Key': str(uuid4())}
                start = perf_counter()
                try:
                    response = client.post(predict_url, headers=predict_headers)
                except httpx.RequestError as exc:
                    seconds = perf_counter() - start
                    rows.append((index, ticket_id, type(exc).__name__, seconds, 0))
                    continue
                seconds = perf_counter() - start
                version = None
                if response.status_code == 200:
                    try:
                        version = response.json()['prediction']['model_version']
                    except (ValueError, KeyError, TypeError):
                        pass
                    if isinstance(version, str):
                        model_versions.add(version)
                passed = response.status_code == 200 and seconds <= limit and version == VERSION
                rows.append((index, ticket_id, response.status_code, seconds, int(passed)))

        now = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        evidence = root / 'artifacts/praktikum12' / f'latency-{now}-{uuid4().hex[:8]}'
        evidence.mkdir(parents=True, exist_ok=False)
        with (evidence / 'latency.csv').open('x', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('run', 'id', 'status', 'seconds', 'pass'))
            writer.writerows(rows)
        failed = sum(not row[4] for row in rows)
        report = {
            'case': 'TC-05', 'git_commit': sha,
            'test_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'base_url': base, 'bundle_id': capabilities['bundle_id'], 'model_version': VERSION,
            'observed_model_versions': sorted(model_versions),
            'os': platform.platform(), 'cpu': os.environ.get('PROCESSOR_IDENTIFIER') or platform.processor(),
            'python': platform.python_version(), 'request_bytes_utf8': {
                field: len(value.encode('utf-8')) for field, value in payload.items()
            },
            'mode': 'sequential_after_readiness_and_earlier_checks', 'seconds_limit': limit,
            'expected_samples': samples, 'observed_samples': len(rows), 'blocker': blocker,
            'http_200_count': sum(row[2] == 200 for row in rows), 'failed_samples': failed,
            'first_seconds': rows[0][3] if rows else None,
            'max_seconds': max((row[3] for row in rows), default=None),
            'status': 'blocked' if blocker else 'failed' if failed else 'passed',
        }
        (evidence / 'summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps({**report, 'report': str(evidence / 'summary.json')}, indent=2), flush=True)
        self.assertIsNone(blocker, f'Incomplete measurement. Evidence: {evidence}')
        self.assertEqual(len(rows), samples)
        self.assertEqual(failed, 0, f'Latency or HTTP status failed. Evidence: {evidence}')
