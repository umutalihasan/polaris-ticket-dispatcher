"""Public V2 integration slice: session, tickets, prediction, operator decision."""
import asyncio
import base64
import copy
import hashlib
import hmac
import json
import logging
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import anyio
import httpx
import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from services.protocol import ROOT, PROFILES, POLARIS, SPECS, Problem, BodyLimit, errors_for, json_body, ticket_text, validate
from services.store import PostgresStore

CONFIG = ROOT / 'artifacts/praktikum10/settings.json'
VERSION = 'p097polarisart-20261128T130614Z-6f748ae1'


def settings_file():
    settings = json.loads(CONFIG.read_text(encoding='utf-8'))
    if settings.get('identity_adapter') != 'local-development-single-operator':
        raise ValueError('An explicit local identity adapter is required')
    UUID(settings['operator_id'])
    if len(bytes.fromhex(settings['fingerprint_key'])) != 32:
        raise ValueError('Invalid HMAC key')
    return settings


class MLClient:
    def __init__(self, settings):
        self.client = httpx.Client(base_url='http://127.0.0.1:8001', trust_env=False)

    def close(self):
        self.client.close()

    def ready(self, profile):
        try:
            response = self.client.get('/internal/v2/health/ready/' + profile, timeout=.3)
            body = response.json()
            return response.status_code == 200 and body == {
                'profile_id': POLARIS, 'ready': True, 'bundle_id': 'polaris-p09-0.1.0-prep.2'}
        except (httpx.HTTPError, ValueError):
            return False

    def predict(self, body, deadline):
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0:
            raise Problem('MODEL_TIMEOUT')
        try:
            response = self.client.post('/internal/v2/predict', json=body,
                headers={'X-Deadline-At': deadline.isoformat()}, timeout=httpx.Timeout(remaining, connect=min(.3, remaining)))
            if response.status_code != 200:
                code = response.json().get('code')
                raise Problem('MODEL_TIMEOUT' if code == 'MODEL_TIMEOUT' else 'MODEL_UNAVAILABLE')
            result = response.json()
            try:
                validate('PolarisInference', result, 'internal')
            except Problem:
                raise Problem('MODEL_UNAVAILABLE', 'ML response does not match the contract') from None
            if result['profile_id'] != body['profile_id'] or result['bundle_id'] != 'polaris-p09-0.1.0-prep.2' \
                    or result['model_version'] != VERSION or result['taxonomy_version'] != '1.0.0' \
                    or result['task_model_versions'] != {'department': VERSION, 'priority': VERSION} \
                    or result['priority_confidence'] is not None:
                raise Problem('MODEL_UNAVAILABLE', 'ML provenance mismatch')
            return result
        except httpx.TimeoutException:
            raise Problem('MODEL_TIMEOUT') from None
        except (httpx.HTTPError, ValueError):
            raise Problem('MODEL_UNAVAILABLE') from None


def create_app(settings=None, store_factory=PostgresStore, ml_factory=MLClient, testing=False):
    @asynccontextmanager
    async def lifespan(app):
        app.state.settings = settings if settings is not None else settings_file()
        app.state.store = store_factory(app.state.settings)
        app.state.ml = ml_factory(app.state.settings)
        app.state.store.epoch()
        app.state.store.recover_expired()

        async def reconcile():
            while True:
                await asyncio.sleep(1)
                try:
                    await anyio.to_thread.run_sync(app.state.store.recover_expired)
                except psycopg.Error:
                    logging.error('Recovery postponed: database unavailable')

        task = asyncio.create_task(reconcile())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            app.state.ml.close()

    app = FastAPI(title='Polaris Core V2', lifespan=lifespan)
    app.openapi = lambda: copy.deepcopy(SPECS['public'])
    app.add_middleware(BodyLimit)
    errors_for(app)

    @app.middleware('http')
    async def local_boundary(request, call_next):
        if not testing and (not request.client or request.client.host not in ('127.0.0.1', '::1')):
            data = Problem('ACCESS_DENIED', 'Local development adapter accepts loopback only').data
            return JSONResponse(data, status_code=403, media_type='application/problem+json', headers={'Cache-Control': 'no-store'})
        origin = request.headers.get('Origin')
        if origin and origin != 'http://127.0.0.1:8000':
            data = Problem('CSRF_VALIDATION_FAILED').data
            return JSONResponse(data, status_code=403, media_type='application/problem+json', headers={'Cache-Control': 'no-store'})
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        error = Problem('DATABASE_UNAVAILABLE', 'Исход команды уточняется по её ключу',
                        effect_status='unknown', command_status='unknown')
        return JSONResponse(error.data, status_code=503, media_type='application/problem+json')

    def session(request):
        return app.state.store.session(request.cookies.get('polaris_session'))[0]

    def profile_access(request, profile):
        actor = session(request)
        if profile not in PROFILES:
            raise Problem('WORKSPACE_NOT_FOUND', effect_status='unknown')
        return actor

    def command_context(request, profile):
        actor = profile_access(request, profile)
        if not hmac.compare_digest(request.headers.get('X-CSRF-Token', ''), actor['csrf_token']):
            raise Problem('CSRF_VALIDATION_FAILED', effect_status='unknown')
        try:
            key = str(UUID(request.headers['Idempotency-Key']))
        except (KeyError, ValueError):
            raise Problem('IDEMPOTENCY_KEY_REQUIRED') from None
        try:
            epoch = str(UUID(request.headers['X-Recovery-Epoch']))
        except (KeyError, ValueError):
            raise Problem('RECOVERY_EPOCH_MISMATCH', effect_status='unknown') from None
        if epoch != app.state.store.epoch():
            raise Problem('RECOVERY_EPOCH_MISMATCH', effect_status='unknown')
        return str(actor['principal_id']), epoch, key

    def reply(schema, status, body):
        if status < 400:
            try:
                validate(schema, body)
            except Problem:
                raise Problem('INTERNAL_ERROR', 'Ответ требует сверки по ключу команды',
                              effect_status='unknown', command_status='unknown') from None
        return JSONResponse(body, status_code=status,
            media_type='application/problem+json' if status >= 400 else 'application/json')

    @app.get('/api/v1/session')
    def bootstrap(request: Request):
        actor, token = app.state.store.session(request.cookies.get('polaris_session'), create=True)
        body = {'principal_id': str(actor['principal_id']), 'recovery_epoch': app.state.store.epoch(),
                'csrf_token': actor['csrf_token'], 'capabilities': {
                    'read_tickets': True, 'create_ticket': True, 'request_prediction': True, 'save_decision': True}}
        response = reply('Session', 200, body)
        response.set_cookie('polaris_session', token, httponly=True, samesite='strict', secure=False, max_age=28800)
        return response

    @app.post('/api/v1/session/logout', status_code=204)
    def logout(request: Request):
        actor = session(request)
        if not hmac.compare_digest(request.headers.get('X-CSRF-Token', ''), actor['csrf_token']):
            raise Problem('CSRF_VALIDATION_FAILED')
        app.state.store.logout(request.cookies['polaris_session'])
        response = Response(status_code=204)
        response.delete_cookie('polaris_session')
        return response

    @app.get('/api/v2/workspaces')
    def workspaces(request: Request):
        session(request)
        return reply('WorkspaceList', 200, {'profiles': list(PROFILES)})

    @app.get('/api/v2/workspaces/{profile_id}/capabilities')
    def capabilities(profile_id: str, request: Request):
        profile_access(request, profile_id)
        ready = profile_id == POLARIS and app.state.ml.ready(profile_id)
        tasks = [{'task_id': task, 'domain_labels': spec['domain_labels'],
                  'trained_labels': list(spec['eligible_labels']) if ready else []}
                 for task, spec in PROFILES[profile_id]['tasks'].items()]
        return reply('Capabilities', 200, {'profile_id': profile_id, 'taxonomy_version': '1.0.0',
            'prediction_ready': ready, 'bundle_id': 'polaris-p09-0.1.0-prep.2' if ready else None,
            'tasks': tasks, 'can_create': True, 'can_decide': True})

    @app.post('/api/v2/workspaces/{profile_id}/tickets')
    async def create_ticket(profile_id: str, request: Request):
        context = await anyio.to_thread.run_sync(command_context, request, profile_id)
        body = ticket_text(await json_body(request))
        result = await anyio.to_thread.run_sync(app.state.store.admit, *context, profile_id, 'create', None, body)
        status, data = result['response']
        return reply('TicketCreated', status, data)

    @app.get('/api/v2/workspaces/{profile_id}/tickets/{id}')
    def detail(profile_id: str, id: UUID, request: Request):
        profile_access(request, profile_id)
        return reply('TicketDetail', 200, app.state.store.detail(profile_id, str(id)))

    @app.post('/api/v2/workspaces/{profile_id}/tickets/{id}/predict')
    async def predict(profile_id: str, id: UUID, request: Request):
        context = await anyio.to_thread.run_sync(command_context, request, profile_id)
        if await request.body():
            raise Problem('VALIDATION_ERROR', 'Predict не принимает тело запроса', effect_status='unknown')
        result = await anyio.to_thread.run_sync(app.state.store.admit, *context, profile_id, 'predict', str(id), {})
        if 'response' in result:
            return reply('PredictionReceipt', *result['response'])
        prediction = error = None
        try:
            prediction = await anyio.to_thread.run_sync(app.state.ml.predict, result['input'], result['deadline'])
        except Problem as failure:
            error = failure
        except Exception:
            logging.exception('ML call failed before terminalization')
            error = Problem('MODEL_UNAVAILABLE')
        status, data = await anyio.to_thread.run_sync(app.state.store.complete_prediction, *context, prediction, error)
        return reply('PredictionReceipt', status, data)

    @app.put('/api/v2/workspaces/{profile_id}/tickets/{id}/decision')
    async def decide(profile_id: str, id: UUID, request: Request):
        context = await anyio.to_thread.run_sync(command_context, request, profile_id)
        body = await json_body(request)
        validate('PolarisDecisionInput' if profile_id == POLARIS else 'EndavaDecisionInput', body)
        result = await anyio.to_thread.run_sync(app.state.store.admit, *context, profile_id, 'save_decision', str(id), body)
        return reply('DecisionReceipt', *result['response'])

    @app.get('/api/v2/workspaces/{profile_id}/commands/{key}')
    def command(profile_id: str, key: UUID, request: Request):
        actor = profile_access(request, profile_id)
        epoch = request.headers.get('X-Recovery-Epoch')
        if epoch != app.state.store.epoch():
            raise Problem('RECOVERY_EPOCH_MISMATCH', effect_status='unknown')
        result = app.state.store.command(str(actor['principal_id']), epoch, str(key), profile_id)
        return reply('Command', 200, result)

    @app.get('/api/v2/workspaces/{profile_id}/tickets')
    def inbox(profile_id: str, request: Request, limit: int = 20, cursor: str | None = None):
        actor = profile_access(request, profile_id)
        if not 1 <= limit <= 100:
            raise Problem('VALIDATION_ERROR', 'limit: 1..100')
        before = None
        secret = bytes.fromhex(app.state.settings['fingerprint_key'])
        if cursor:
            try:
                encoded, signature = cursor.split('.')
                expected = hmac.new(secret, encoded.encode(), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(signature, expected):
                    raise ValueError('Bad cursor')
                value = json.loads(base64.urlsafe_b64decode(encoded + '=' * (-len(encoded) % 4)))
                if value['principal'] != str(actor['principal_id']) or value['profile'] != profile_id or value['limit'] != limit:
                    raise ValueError('Cursor scope mismatch')
                before = (datetime.fromisoformat(value['created']), str(UUID(value['id'])))
            except (ValueError, KeyError, TypeError):
                raise Problem('VALIDATION_ERROR', 'Недействительный cursor') from None
        items, last = app.state.store.inbox(profile_id, limit, before)
        next_cursor = None
        if last:
            value = {'principal': str(actor['principal_id']), 'profile': profile_id, 'limit': limit,
                     'created': last['created_at'].isoformat(), 'id': str(last['id'])}
            encoded = base64.urlsafe_b64encode(json.dumps(value, sort_keys=True).encode()).decode().rstrip('=')
            next_cursor = encoded + '.' + hmac.new(secret, encoded.encode(), hashlib.sha256).hexdigest()
        return reply('Inbox', 200, {'profile_id': profile_id, 'items': items, 'next_cursor': next_cursor})

    @app.get('/{path:path}', include_in_schema=False)
    def frontend(path: str):
        if path.startswith(('api/', 'internal/')):
            raise Problem('WORKSPACE_NOT_FOUND')
        dist = (ROOT / 'frontend/dist').resolve()
        target = (dist / path).resolve()
        if not target.is_relative_to(dist):
            raise Problem('ACCESS_DENIED')
        if target.is_file():
            return FileResponse(target)
        if not (dist / 'index.html').is_file():
            return JSONResponse({'detail': 'Сначала выполните npm run build в frontend/'}, status_code=503)
        return FileResponse(dist / 'index.html')

    return app


app = create_app()
