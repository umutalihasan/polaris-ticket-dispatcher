"""Public V2 integration slice: session, tickets, prediction, operator decision."""
import asyncio
import base64
import copy
import hashlib
import hmac
import json
import logging
import os
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import anyio
import httpx
import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.openapi.utils import get_openapi
from services import access

from services.protocol import ROOT, PROFILES, POLARIS, SPECS, Problem, BodyLimit, errors_for, json_body, ticket_text, validate
from services.store import PostgresStore

CONFIG = ROOT / 'artifacts/praktikum10/settings.json'
VERSION = 'p097polarisart-20261128T130614Z-6f748ae1'


def settings_file():
    settings = json.loads(CONFIG.read_text(encoding='utf-8'))
    if settings.get('identity_adapter') not in ('local-development-single-operator', 'local-password-roles'):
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


def create_app(settings=None, store_factory=PostgresStore, ml_factory=MLClient, testing=False, *,
               demo_accounts=None, demo_gateway=None, demo_endava_factory=None):
    demo = demo_accounts is not None
    demo_endava = None
    if demo:
        from services.demo import DemoEndava
        demo_endava = (demo_endava_factory or DemoEndava)()
    if demo_gateway and not demo:
        raise ValueError('A public demo gateway requires isolated demo accounts')
    if demo_gateway:
        origin = demo_gateway['origin']
    elif demo:
        port = int(os.environ.get('POLARIS_DEMO_PORT', '8012'))
        if not 1 <= port <= 65535:
            raise ValueError('POLARIS_DEMO_PORT must be a valid TCP port')
        origin = f'http://127.0.0.1:{port}'
    else:
        origin = 'http://127.0.0.1:8000'
    secure_cookies = demo_gateway is not None
    session_cookie = 'polaris_demo_session' if demo else 'polaris_session'
    login_cookie = 'polaris_demo_login' if demo else 'polaris_login'

    @asynccontextmanager
    async def lifespan(app):
        app.state.settings = settings if settings is not None else settings_file()
        if not testing and app.state.settings.get('identity_adapter') != 'local-password-roles':
            raise ValueError('Run integration accounts-init before starting Core')
        app.state.store = store_factory(app.state.settings)
        app.state.ml = ml_factory(app.state.settings)
        app.state.store.epoch()
        if not app.state.store.access_ready():
            raise ValueError('Run integration accounts-init to prepare the customer channel')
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
            if demo_endava is not None:
                await anyio.to_thread.run_sync(demo_endava.close)
            app.state.ml.close()

    app = FastAPI(title='Polaris Core V2', lifespan=lifespan)
    def combined_spec():
        original = copy.deepcopy(SPECS['public'])
        original['info']['version'] = '2.2.0'
        generated = get_openapi(title=app.title, version='2.1.0', routes=app.routes)
        for path, operations in generated['paths'].items():
            if path.startswith(('/api/v2/auth/', '/api/v2/operations/', '/api/v2/customer/')) or path.endswith('/intake'):
                original['paths'][path.removeprefix('/api/v2')] = operations
        original['components']['schemas'].update(generated.get('components', {}).get('schemas', {}))
        return original
    app.openapi = combined_spec
    app.add_middleware(BodyLimit)
    errors_for(app)

    @app.middleware('http')
    async def local_boundary(request, call_next):
        peer = request.client.host if request.client else None
        if demo_gateway:
            permitted = peer == demo_gateway['peer'] and request.headers.get('host') == urlsplit(origin).netloc \
                and hmac.compare_digest(request.headers.get('X-Polaris-Demo-Gateway', '').encode('utf-8'),
                                        demo_gateway['key'].encode('ascii'))
        else:
            permitted = testing or peer in ('127.0.0.1', '::1')
        if not permitted:
            data = Problem('ACCESS_DENIED', 'Request did not arrive through the configured ingress').data
            return JSONResponse(data, status_code=403, media_type='application/problem+json', headers={'Cache-Control': 'no-store'})
        request_origin = request.headers.get('Origin')
        if request_origin and request_origin != origin:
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
        return app.state.store.session(request.cookies.get(session_cookie))[0]

    def permissions(actor):
        return access.permissions(actor['role'], demo=demo)

    def profile_access(request, profile):
        actor = session(request)
        if not permissions(actor)['read_tickets']:
            raise Problem('ACCESS_DENIED', 'Этот раздел доступен сотрудникам')
        if profile not in PROFILES:
            raise Problem('WORKSPACE_NOT_FOUND', effect_status='unknown')
        return actor

    def command_context(request, profile, permission):
        actor = profile_access(request, profile)
        if not permissions(actor)[permission]:
            raise Problem('ACCESS_DENIED', 'Действие недоступно для вашей роли', effect_status='unknown')
        return command_headers(request, actor)

    def command_headers(request, actor):
        if not hmac.compare_digest(request.headers.get('X-CSRF-Token', '').encode('utf-8'), actor['csrf_token'].encode('utf-8')):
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

    def customer_access(request):
        actor = session(request)
        if actor['role'] != 'customer':
            raise Problem('ACCESS_DENIED', 'Этот раздел доступен клиентам')
        return actor

    def reply(schema, status, body):
        if status < 400:
            try:
                validate(schema, body)
            except Problem:
                raise Problem('INTERNAL_ERROR', 'Ответ требует сверки по ключу команды',
                              effect_status='unknown', command_status='unknown') from None
        return JSONResponse(body, status_code=status,
            media_type='application/problem+json' if status >= 400 else 'application/json')

    def session_body(actor):
        return {'principal_id': str(actor['principal_id']), 'recovery_epoch': app.state.store.epoch(),
                'csrf_token': actor['csrf_token'], 'capabilities': permissions(actor)}

    @app.get('/api/v2/auth/challenge', tags=['Access'], response_model=access.ChallengeDTO,
             openapi_extra={'security': []})
    def login_challenge():
        nonce, cookie = access.challenge(app.state.settings['fingerprint_key'])
        response = JSONResponse({'csrf_token': nonce})
        response.set_cookie(login_cookie, cookie, httponly=True, samesite='strict', secure=secure_cookies,
                            max_age=600, path='/api/v2/auth')
        return response

    @app.post('/api/v2/auth/login', tags=['Access'], response_model=access.IdentityDTO,
        openapi_extra={'security': [], 'parameters': [{'in': 'header', 'name': 'X-CSRF-Token',
            'required': True, 'schema': {'type': 'string'}}], 'requestBody': {'required': True,
        'content': {'application/json': {'schema': {'type': 'object', 'additionalProperties': False,
            'required': ['username', 'password'], 'properties': {
                'username': {'type': 'string', 'minLength': 3, 'maxLength': 32},
                'password': {'type': 'string', 'minLength': 1, 'maxLength': 128, 'writeOnly': True}}}}}}})
    async def login(request: Request):
        body = await login_input(request)
        if not isinstance(body, dict) or set(body) != {'username', 'password'}:
            raise Problem('VALIDATION_ERROR', 'Укажите имя пользователя и пароль')
        return await login_response(request, body['username'], body['password'])

    async def login_input(request):
        access.verify_challenge(app.state.settings['fingerprint_key'], request.cookies.get(login_cookie),
                                request.headers.get('X-CSRF-Token', ''))
        return await json_body(request)

    async def login_response(request, username, password):
        actor, token = await anyio.to_thread.run_sync(access.login, app.state.store, username,
            password, request.cookies.get(session_cookie))
        body = await anyio.to_thread.run_sync(session_body, actor)
        response = JSONResponse(access.IdentityDTO.model_validate({'user': access.user_dto(actor), 'session': body}).model_dump(mode='json'))
        response.set_cookie(session_cookie, token, httponly=True, samesite='strict', secure=secure_cookies,
                            max_age=28800)
        response.delete_cookie(login_cookie, path='/api/v2/auth', secure=secure_cookies)
        return response

    if demo:
        @app.get('/api/v2/auth/demo-roles', include_in_schema=False)
        def demo_roles():
            return [{'role': role, 'display_name': account['display_name']} for role, account in demo_accounts.items()]

        @app.post('/api/v2/auth/demo-login', include_in_schema=False)
        async def demo_login(request: Request):
            body = await login_input(request)
            if not isinstance(body, dict) or set(body) != {'role'} or not isinstance(body['role'], str) \
                    or body['role'] not in demo_accounts:
                raise Problem('VALIDATION_ERROR', 'Выберите роль демонстрации')
            account = demo_accounts[body['role']]
            return await login_response(request, account['username'], account['password'])

        @app.get('/api/v2/demo/endava/tickets/{id}/suggestion', include_in_schema=False)
        def demo_endava_suggestion(id: UUID, request: Request):
            actor = profile_access(request, 'endava-native-v1')
            if not permissions(actor)['request_prediction']:
                raise Problem('ACCESS_DENIED', 'Прогноз недоступен для вашей роли')
            ticket = app.state.store.detail('endava-native-v1', str(id))['ticket']
            try:
                return demo_endava.suggest(ticket['subject'], ticket['text'])
            except TimeoutError:
                raise Problem('MODEL_TIMEOUT') from None
            except Exception:
                logging.exception('Endava benchmark C demo forecast failed')
                raise Problem('MODEL_UNAVAILABLE', 'Не удалось загрузить или выполнить модели Endava для демо') from None

    @app.get('/api/v2/auth/me', tags=['Access'], response_model=access.IdentityDTO)
    def me(request: Request):
        actor = session(request)
        return {'user': access.user_dto(actor), 'session': session_body(actor)}

    @app.get('/api/v2/operations/overview', tags=['Operations'], response_model=access.OverviewDTO)
    def operations(request: Request, profile_id: str = POLARIS):
        actor = profile_access(request, profile_id)
        return access.overview(app.state.store, profile_id, actor)

    @app.get('/api/v1/session')
    def bootstrap(request: Request):
        actor, token = app.state.store.session(request.cookies.get(session_cookie))
        body = session_body(actor)
        response = reply('Session', 200, body)
        response.set_cookie(session_cookie, token, httponly=True, samesite='strict', secure=secure_cookies, max_age=28800)
        return response

    @app.post('/api/v1/session/logout', status_code=204)
    def logout(request: Request):
        actor = session(request)
        if not hmac.compare_digest(request.headers.get('X-CSRF-Token', '').encode('utf-8'), actor['csrf_token'].encode('utf-8')):
            raise Problem('CSRF_VALIDATION_FAILED')
        app.state.store.logout(request.cookies[session_cookie])
        response = Response(status_code=204)
        response.delete_cookie(session_cookie, secure=secure_cookies)
        return response

    @app.get('/api/v2/workspaces')
    def workspaces(request: Request):
        actor = session(request)
        if not permissions(actor)['read_tickets']:
            raise Problem('ACCESS_DENIED', 'Этот раздел доступен сотрудникам')
        return reply('WorkspaceList', 200, {'profiles': list(PROFILES)})

    @app.get('/api/v2/workspaces/{profile_id}/capabilities')
    def capabilities(profile_id: str, request: Request):
        actor = profile_access(request, profile_id)
        ready = profile_id == POLARIS and app.state.ml.ready(profile_id)
        tasks = [{'task_id': task, 'domain_labels': spec['domain_labels'],
                  'trained_labels': list(spec['eligible_labels']) if ready else []}
                 for task, spec in PROFILES[profile_id]['tasks'].items()]
        allowed = permissions(actor)
        return reply('Capabilities', 200, {'profile_id': profile_id, 'taxonomy_version': '1.0.0',
            'prediction_ready': ready, 'bundle_id': 'polaris-p09-0.1.0-prep.2' if ready else None,
            'tasks': tasks, 'can_create': allowed['create_ticket'], 'can_decide': allowed['save_decision']})

    @app.post('/api/v2/workspaces/{profile_id}/tickets')
    async def create_ticket(profile_id: str, request: Request):
        context = await anyio.to_thread.run_sync(command_context, request, profile_id, 'create_ticket')
        body = ticket_text(await json_body(request))
        result = await anyio.to_thread.run_sync(app.state.store.admit, *context, profile_id, 'create', None, body)
        status, data = result['response']
        return reply('TicketCreated', status, data)

    @app.get('/api/v2/workspaces/{profile_id}/tickets/{id}')
    def detail(profile_id: str, id: UUID, request: Request):
        profile_access(request, profile_id)
        return reply('TicketDetail', 200, app.state.store.detail(profile_id, str(id)))

    @app.get('/api/v2/workspaces/{profile_id}/tickets/{id}/intake', tags=['Intake'], response_model=access.IntakeDTO)
    def intake(profile_id: str, id: UUID, request: Request):
        profile_access(request, profile_id)
        return app.state.store.intake(profile_id, str(id))

    @app.post('/api/v2/workspaces/{profile_id}/tickets/{id}/predict')
    async def predict(profile_id: str, id: UUID, request: Request):
        context = await anyio.to_thread.run_sync(command_context, request, profile_id, 'request_prediction')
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
        context = await anyio.to_thread.run_sync(command_context, request, profile_id, 'save_decision')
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

    @app.post('/api/v2/customer/tickets', tags=['Customer'], status_code=201,
        response_model=access.CustomerCreatedDTO, openapi_extra={'requestBody': {'required': True,
            'content': {'application/json': {'schema': {'$ref': '#/components/schemas/CreateTicket'}}}},
            'parameters': [{'in': 'header', 'name': name, 'required': True, 'schema': {'type': 'string'}}
                for name in ('X-CSRF-Token', 'X-Recovery-Epoch', 'Idempotency-Key')]})
    async def customer_create(request: Request):
        actor = await anyio.to_thread.run_sync(customer_access, request)
        context = await anyio.to_thread.run_sync(command_headers, request, actor)
        body = ticket_text(await json_body(request))
        result = await anyio.to_thread.run_sync(app.state.store.admit, *context, POLARIS, 'create', None, body, True)
        return reply('TicketCreated', *result['response'])

    @app.get('/api/v2/customer/tickets', tags=['Customer'], response_model=access.CustomerInboxDTO)
    def customer_inbox(request: Request, cursor: str | None = None):
        actor = customer_access(request)
        principal = str(actor['principal_id'])
        secret = app.state.settings['fingerprint_key']
        before = access.customer_cursor(secret, principal, cursor=cursor)
        items, last = app.state.store.customer_inbox(principal, before)
        return {'items': items, 'next_cursor': access.customer_cursor(secret, principal, last=last)}

    @app.get('/api/v2/customer/tickets/{id}', tags=['Customer'], response_model=access.CustomerTicketDTO)
    def customer_detail(id: UUID, request: Request):
        actor = customer_access(request)
        return app.state.store.customer_detail(str(actor['principal_id']), str(id))

    @app.get('/api/v2/customer/commands/{key}', tags=['Customer'], openapi_extra={
        'parameters': [{'in': 'header', 'name': 'X-Recovery-Epoch', 'required': True, 'schema': {'type': 'string', 'format': 'uuid'}}],
        'responses': {'200': {'description': 'Customer command receipt', 'content': {'application/json': {
            'schema': {'$ref': '#/components/schemas/Command'}}}}}})
    def customer_command(key: UUID, request: Request):
        actor = customer_access(request)
        epoch = request.headers.get('X-Recovery-Epoch')
        if epoch != app.state.store.epoch():
            raise Problem('RECOVERY_EPOCH_MISMATCH', effect_status='unknown')
        result = app.state.store.customer_command(str(actor['principal_id']), epoch, str(key))
        return reply('Command', 200, result)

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
