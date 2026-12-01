"""Отдельный HTTP ML-процесс; Core не десериализует модели."""
import logging
import copy
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from services.ml_runtime import ModelRuntime, ROOT
from services.protocol import POLARIS, ENDAVA, SPECS, Problem, BodyLimit, errors_for, json_body, ticket_text, validate

PACKAGE = ROOT / 'artifacts/praktikum10/models'
OFFLINE = ROOT / 'artifacts/praktikum10/offline.flag'


def create_app(runtime_factory=ModelRuntime):
    @asynccontextmanager
    async def lifespan(app):
        try:
            app.state.runtime = runtime_factory(PACKAGE)
        except Exception:
            logging.exception('Polaris bundle unavailable; Core can still accept manual decisions')
            app.state.runtime = None
        app.state.slot = threading.BoundedSemaphore(1)
        yield
        app.state.runtime = None

    app = FastAPI(title='Polaris Internal ML V2', lifespan=lifespan)
    app.openapi = lambda: copy.deepcopy(SPECS['internal'])
    app.add_middleware(BodyLimit, internal=True)
    errors_for(app, internal=True)

    @app.get('/internal/v2/health/live')
    def live():
        return {'alive': True}

    @app.get('/internal/v2/health/ready/{profile_id}')
    def ready(profile_id: str):
        if profile_id not in (POLARIS, ENDAVA):
            raise Problem('MODEL_UNAVAILABLE')
        available = profile_id == POLARIS and app.state.runtime is not None and not OFFLINE.exists()
        return JSONResponse({'profile_id': profile_id, 'ready': available,
            'bundle_id': 'polaris-p09-0.1.0-prep.2' if available else None}, status_code=200 if available else 503)

    @app.post('/internal/v2/predict')
    async def parse_predict(request: Request):
        body = ticket_text(await json_body(request), 'internal')
        try:
            deadline = datetime.fromisoformat(request.headers['X-Deadline-At'].replace('Z', '+00:00'))
            if deadline.tzinfo is None:
                raise ValueError('Timezone required')
            if request.headers.get('X-Correlation-ID'):
                UUID(request.headers['X-Correlation-ID'])
        except (KeyError, ValueError):
            raise Problem('VALIDATION_ERROR', 'Нужен X-Deadline-At с часовым поясом') from None
        deadline = min(deadline, datetime.now(timezone.utc) + timedelta(seconds=2))
        import anyio
        return await anyio.to_thread.run_sync(infer, body, deadline)

    def infer(body, deadline):
        if body['profile_id'] != POLARIS or app.state.runtime is None or OFFLINE.exists():
            raise Problem('MODEL_UNAVAILABLE', 'Профиль не готов к прогнозированию')
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0 or not app.state.slot.acquire(timeout=max(0, remaining)):
            raise Problem('MODEL_TIMEOUT')
        try:
            prediction = app.state.runtime.predict(body)
            if datetime.now(timezone.utc) >= deadline:
                raise Problem('MODEL_TIMEOUT')
            version = prediction['model_version']
            result = {'profile_id': POLARIS, 'bundle_id': 'polaris-p09-0.1.0-prep.2',
                'taxonomy_version': '1.0.0', 'score_type': 'raw_class_probability',
                'task_model_versions': {'department': version, 'priority': version}, 'model_version': version,
                'department': prediction['department'], 'priority': prediction['priority'],
                'department_confidence': prediction['scores']['department'], 'priority_confidence': None}
            return validate('PolarisInference', result, 'internal')
        except Problem:
            raise
        except Exception:
            logging.exception('ML inference failed')
            raise Problem('MODEL_UNAVAILABLE') from None
        finally:
            app.state.slot.release()

    return app


app = create_app()
