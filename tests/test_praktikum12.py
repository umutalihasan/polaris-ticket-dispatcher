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
from statistics import median
from time import perf_counter
from uuid import uuid4

from services.protocol import ENDAVA, POLARIS, PROFILES, Problem, ticket_text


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


@unittest.skipUnless(os.environ.get('POLARIS_DEMO_LATENCY_TEST') == '1',
                     'Set POLARIS_DEMO_LATENCY_TEST=1 to measure the local Endava demo')
class EndavaDemoLatencyTests(unittest.TestCase):
    def test_first_and_ten_warm_predictions_cover_urgency(self):
        import httpx

        from services.demo import TICKETS

        models = {'category': 'R4-EC04', 'ticket_type': 'ET-F03-W04-R00-M01-N00', 'urgency': 'R4-EU04'}
        categories = PROFILES[ENDAVA]['tasks']['category']['eligible_labels']
        samples, limit = 10, 2.0
        base = 'http://127.0.0.1:8012'
        fixtures = {(subject, text): code for profile, code, subject, text, _ in TICKETS if profile == ENDAVA}

        with httpx.Client(base_url=base, trust_env=False, timeout=10) as client:
            challenge = client.get('/api/v2/auth/challenge').raise_for_status().json()
            manager = client.post('/api/v2/auth/demo-login', json={'role': 'manager'},
                                  headers={'X-CSRF-Token': challenge['csrf_token']}).raise_for_status().json()
            self.assertEqual(manager['user']['role'], 'manager')
            self.assertTrue(manager['session']['capabilities']['request_prediction'])

            ids, params = {}, {'limit': 100}
            while True:
                page = client.get(f'/api/v2/workspaces/{ENDAVA}/tickets', params=params).raise_for_status().json()
                for ticket in page['items']:
                    code = fixtures.get((ticket['subject'], ticket['text']))
                    if code:
                        ids.setdefault(code, ticket['id'])
                if len(ids) == len(fixtures) or not page['next_cursor']:
                    break
                params['cursor'] = page['next_cursor']
            self.assertEqual(set(ids), set(fixtures.values()), 'Run integration demo-init with the current sources')

            def measure(code, timeout):
                start = perf_counter()
                try:
                    response = client.get(f'/api/v2/demo/endava/tickets/{ids[code]}/suggestion', timeout=timeout)
                except httpx.RequestError as error:
                    return {'fixture': code, 'seconds': perf_counter() - start, 'status': type(error).__name__}
                seconds = perf_counter() - start
                try:
                    result = response.json()
                except ValueError:
                    result = {}
                if not isinstance(result, dict):
                    result = {}
                row = {'fixture': code, 'seconds': seconds, 'status': response.status_code}
                if response.status_code != 200:
                    return {**row, 'error': result.get('code')}
                ticket_type = result.get('ticket_type')
                urgency_valid = (ticket_type == '0' and result.get('urgency') in ('0', '1', '2')
                                 or ticket_type == '1' and 'urgency' in result and result['urgency'] is None)
                return {**row, 'models': result.get('models'), 'predicted_type': ticket_type,
                        'urgency': result.get('urgency'),
                        'valid': result.get('models') == models and result.get('category') in categories and urgency_valid}

            first = measure('endava-vpn', 120)
            probes, warm = [], []
            selected = {}
            if first.get('valid'):
                selected[first['predicted_type']] = first['fixture']
                for code in fixtures.values():
                    if len(selected) == 2:
                        break
                    if code == first['fixture']:
                        continue
                    row = measure(code, 20)
                    probes.append(row)
                    if not row.get('valid'):
                        break
                    selected.setdefault(row['predicted_type'], code)

            both_types = set(selected) == {'0', '1'}
            if both_types:
                for index in range(samples):
                    expected_type = str(index % 2)
                    row = measure(selected[expected_type], 20)
                    row['valid'] = bool(row.get('valid')) and row.get('predicted_type') == expected_type
                    warm.append(row)
                    if not row['valid']:
                        break

        elapsed = [row['seconds'] for row in warm if row.get('valid')]
        passed = len(elapsed) == samples and max(elapsed) <= limit
        subjects = {code: subject for (subject, _), code in fixtures.items()}
        print(json.dumps({
            'base_url': base, 'role': 'manager', 'mode': 'first_request_then_both_type_branches',
            'first': first, 'coverage_probes': probes,
            'selected_subjects': {kind: subjects[code] for kind, code in selected.items()},
            'warm': warm, 'warm_limit_seconds': limit,
            'warm_median_seconds': median(elapsed) if elapsed else None,
            'warm_max_seconds': max(elapsed) if elapsed else None,
            'warm_type_0_count': sum(row.get('predicted_type') == '0' for row in warm),
            'warm_type_1_count': sum(row.get('predicted_type') == '1' for row in warm),
            'status': 'passed' if passed else 'failed',
        }, indent=2), flush=True)
        self.assertTrue(first.get('valid'), 'First response failed or did not return benchmark profile C')
        self.assertTrue(all(row.get('valid') for row in probes), 'A coverage probe returned an invalid response')
        self.assertTrue(both_types, 'Synthetic fixtures did not cover both predicted types. Urgency evidence is incomplete')
        self.assertEqual(len(elapsed), samples, 'Warm responses must preserve the expected Type and Urgency branch')
        self.assertTrue(passed, 'At least one warm request exceeded two seconds')
