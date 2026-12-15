import type { ApiProblem, Profile, Session } from '../entities/ticket';

export const appBase = import.meta.env.BASE_URL;

let accessGeneration = 0;
let viewerDeadline: number | undefined;
let viewerTimer: number | undefined;

function reopenDemo() {
  window.location.replace(appBase + window.location.search);
}

function checkDemoAccess() {
  if (viewerDeadline !== undefined && Date.now() >= viewerDeadline) reopenDemo();
}

function trackDemoAccess(response: Response) {
  const remaining = response.headers.get('X-Polaris-Viewer-Ttl');
  if (remaining === null) return;
  if (viewerDeadline === undefined) {
    window.addEventListener('focus', checkDemoAccess);
    window.addEventListener('pageshow', checkDemoAccess);
  }
  const delay = Number(remaining) * 1000;
  viewerDeadline = Date.now() + delay;
  window.clearTimeout(viewerTimer);
  viewerTimer = window.setTimeout(reopenDemo, delay);
}

export function resetAccessGeneration() { accessGeneration += 1; }

export class ApiError extends Error {
  constructor(public problem: ApiProblem, public status: number) {
    const messages: Record<string, string> = {
      VERSION_CONFLICT: 'Решение уже изменилось. Обновите карточку и проверьте значения перед сохранением.',
      MODEL_UNAVAILABLE: 'Прогноз недоступен. Можно сохранить ручное решение.',
      MODEL_TIMEOUT: 'Модель не ответила вовремя. Можно сохранить ручное решение.',
      COMMAND_IN_PROGRESS: 'Команда ещё выполняется. Уточните её исход.',
      PREDICTION_IN_PROGRESS: 'Для этой заявки уже запрошен прогноз.',
      IDEMPOTENCY_KEY_MISMATCH: 'Поля отличаются от исходной команды. Сначала уточните её результат.',
      RECOVERY_EPOCH_MISMATCH: 'Состояние сервера изменилось. Переподключитесь и выполните сверку.',
      AUTHENTICATION_REQUIRED: 'Сессия закончилась. Переподключитесь к рабочему месту.'
    };
    const fields = problem.errors?.map(item => item.field).join(', ');
    super(`${status} ${problem.code}: ${messages[problem.code] || problem.detail || problem.code}`
      + (fields ? `. Поля: ${fields}` : ''));
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const generation = accessGeneration;
  const response = await fetch(appBase + path.slice(1), { ...init, credentials: 'same-origin', cache: 'no-store' });
  if (response.headers.get('X-Polaris-Viewer-Locked') === '1') {
    reopenDemo();
    throw Error('Доступ к демоверсии истёк.');
  }
  trackDemoAccess(response);
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => {
    throw Error(`${response.status}: сервер вернул нечитаемый ответ. Уточните исход команды перед повтором.`);
  });
  if (!response.ok) {
    if (data.code === 'DEMO_ACCESS_EXPIRED') reopenDemo();
    if (response.status === 401 && generation === accessGeneration && !path.startsWith('/api/v2/auth/'))
      window.dispatchEvent(new Event('polaris:unauthorized'));
    throw new ApiError(data, response.status);
  }
  return data as T;
}

export interface Pending {
  key: string; principal: string; epoch: string; profile: Profile; kind: 'create' | 'predict' | 'save_decision';
  method: 'POST' | 'PUT'; path: string; ticketId: string | null; expectedVersion?: string; basis?: string | null;
}

export function pendingKey(session: Session, profile: Profile): string {
  return `polaris-command:${session.principal_id}:${profile}`;
}

export function readPending(session: Session, profile: Profile): Pending | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(pendingKey(session, profile)) || 'null') as Pending | null;
    const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    if (value && value.principal === session.principal_id && value.profile === profile
        && uuid.test(value.key) && uuid.test(value.epoch) && ['create', 'predict', 'save_decision'].includes(value.kind)) {
      const path = '/api/v2/workspaces/' + profile + '/tickets' + (value.kind === 'create' ? '' :
        '/' + value.ticketId + (value.kind === 'predict' ? '/predict' : '/decision'));
      if (value.path === path && value.method === (value.kind === 'save_decision' ? 'PUT' : 'POST')
          && (value.kind === 'create' || uuid.test(value.ticketId ?? ''))) return value;
    }
  } catch { /* Invalid local metadata cannot trigger a write. */ }
  return null;
}

export function remember(session: Session, profile: Profile, value: Pending | null): void {
  if (value) sessionStorage.setItem(pendingKey(session, profile), JSON.stringify(value));
  else sessionStorage.removeItem(pendingKey(session, profile));
}

export async function command(session: Session, pending: Pending, body?: unknown): Promise<Record<string, unknown>> {
  return api(pending.path, {method: pending.method, headers: {'Content-Type': 'application/json',
    'Idempotency-Key': pending.key, 'X-Recovery-Epoch': pending.epoch, 'X-CSRF-Token': session.csrf_token},
    body: body === undefined ? undefined : JSON.stringify(body)});
}
