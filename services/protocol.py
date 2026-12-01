"""Общие DTO-проверки по существующим контрактам №8."""
import json
from pathlib import Path
from uuid import uuid4

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[1]
POLARIS, ENDAVA = 'polaris-support-v1', 'endava-native-v1'
PROFILES = json.loads((ROOT / 'contracts/domain-profiles.json').read_text(encoding='utf-8'))['profiles']
ERRORS = {e['code']: e for e in json.loads((ROOT / 'contracts/errors-v2.json').read_text(encoding='utf-8'))['errors']}
SPECS = {key: yaml.safe_load((ROOT / 'contracts' / name).read_text(encoding='utf-8')) for key, name in (
    ('public', 'public-api-v2.openapi.yaml'), ('internal', 'internal-ml-v2.openapi.yaml'))}
WHITESPACE = ''.join(chr(int(v[2:], 16)) for v in json.loads(
    (ROOT / 'contracts/validation-policy.json').read_text(encoding='utf-8'))['whitespace_codepoints'])


class Problem(Exception):
    def __init__(self, code, detail='', **context):
        item = ERRORS[code]
        self.data = {'type': 'about:blank', 'title': code, 'status': item['status'], 'code': code,
                     'detail': detail or code, 'effect_status': item['default_effect_status'],
                     'recovery_action': item['recovery_action'], 'correlation_id': str(uuid4()), **context}
        if code == 'VALIDATION_ERROR':
            self.data.setdefault('errors', [{'field': 'body', 'code': 'invalid', 'message': detail or 'Некорректный ввод'}])
        super().__init__(code)


def validate(name, body, scope='public'):
    schema = {'$ref': '#/components/schemas/' + name, 'components': SPECS[scope]['components']}
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(body))
    if errors:
        fields = [{'field': ('.'.join(map(str, e.absolute_path)) or 'body').encode('utf-8', 'replace').decode('utf-8'), 'code': 'invalid',
                   'message': 'Значение не соответствует контракту'} for e in errors[:8]]
        raise Problem('VALIDATION_ERROR', 'Проверьте поля запроса', errors=fields)
    return body


def ticket_text(body, scope='public'):
    validate('CreateTicket', body, scope)
    for field in ('subject', 'text'):
        value = body[field]
        if not value.strip(WHITESPACE) or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise Problem('VALIDATION_ERROR', 'Проверьте текстовые поля')
    return body


class BodyLimit:
    def __init__(self, app, internal=False):
        self.app, self.internal = app, internal

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] not in ('POST', 'PUT'):
            return await self.app(scope, receive, send)
        headers = dict(scope['headers'])
        body = bytearray()
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            body.extend(message.get('body', b''))
            if len(body) > 32768:
                error = Problem('REQUEST_BODY_TOO_LARGE', 'Тело запроса превышает 32768 bytes', effect_status='unknown')
                return await JSONResponse(error.data, status_code=413, media_type='application/problem+json',
                    headers={'Cache-Control': 'no-store'})(scope, receive, send)
            if not message.get('more_body', False):
                break
        if headers.get(b'content-encoding', b'identity').lower() != b'identity':
            error = Problem('VALIDATION_ERROR', 'Поддерживается только Content-Encoding: identity')
            if self.internal:
                error.data['effect_status'] = 'unknown'
            return await JSONResponse(error.data, status_code=422, media_type='application/problem+json')(scope, receive, send)
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {'type': 'http.request', 'body': bytes(body), 'more_body': False}
            return await receive()

        await self.app(scope, replay, send)


def errors_for(app, internal=False):
    @app.exception_handler(Problem)
    async def problem(request, exc):
        data = dict(exc.data)
        if internal:
            data.pop('command_status', None)
            data['effect_status'] = 'unknown'
        elif request.headers.get('Idempotency-Key') and 'command_status' not in data \
                and data['code'] in ('VALIDATION_ERROR', 'CSRF_VALIDATION_FAILED'):
            data.update(command_status='unknown', effect_status='unknown')
        return JSONResponse(data, status_code=data['status'], media_type='application/problem+json',
                            headers={'Cache-Control': 'no-store'})

    @app.exception_handler(RequestValidationError)
    async def bad_parameters(request, exc):
        return await problem(request, Problem('VALIDATION_ERROR', 'Некорректные параметры запроса'))


async def json_body(request, optional=False):
    raw = await request.body()
    if optional and not raw:
        return {}
    try:
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise ValueError('Duplicate JSON key')
                result[key] = value
            return result
        def nonfinite(value):
            raise ValueError('Nonfinite JSON')
        return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=nonfinite)
    except (ValueError, UnicodeError):
        raise Problem('VALIDATION_ERROR', 'Нужен корректный UTF-8 JSON') from None
