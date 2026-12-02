import { useEffect, useRef, useState } from 'react';
import { useMachine } from '@xstate/react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { commandMachine } from '../../features/command/machine';
import { api, ApiError, command, readPending, remember } from '../../shared/api';
import type { Pending } from '../../shared/api';
import { names } from '../../entities/ticket';
import type { Profile, Session, Ticket, Detail, Capability, Values, Decision } from '../../entities/ticket';

interface Props { session: Session; profile: Profile }
const score = (n: number | null) => n === null ? 'Оценка недоступна' : (100 * n).toFixed(1) + '% (без калибровки)';

export function Workspace({session, profile}: Props) {
  const active = useRef(true);
  useEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const query = useQueryClient();
  const prefix = '/api/v2/workspaces/' + profile;
  const scope = [session.principal_id, session.recovery_epoch, profile];
  const [id, setId] = useState<string | null>(() => readPending(session, profile)?.ticketId
    ?? new URLSearchParams(location.search).get('ticket'));
  const [subject, setSubject] = useState('');
  const [text, setText] = useState('');
  const [values, setValues] = useState<Values>({});
  const [basis, setBasis] = useState<string | null>(null);
  const [draftFor, setDraftFor] = useState<string | null>(null);
  const [draftVersion, setDraftVersion] = useState('0');
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState<Pending | null>(() => readPending(session, profile));
  const [machine, send] = useMachine(commandMachine);
  const capability = useQuery({queryKey: ['capability', ...scope], queryFn: () => api<Capability>(prefix + '/capabilities')});
  const inbox = useQuery({queryKey: ['inbox', ...scope], queryFn: () => api<{items: Ticket[]}>(prefix + '/tickets')});
  const detail = useQuery({queryKey: ['ticket', ...scope, id], queryFn: () => api<Detail>(prefix + '/tickets/' + id), enabled: !!id});
  const busy = machine.matches('sending');

  useEffect(() => {
    const loaded = detail.data;
    if (loaded && loaded.ticket.id === id && draftFor !== loaded.ticket.id) {
      setValues({});
      setBasis(pending?.kind === 'save_decision' && pending.ticketId === loaded.ticket.id
        ? pending.basis ?? null : loaded.current_decision?.prediction_id ?? null);
      setDraftFor(loaded.ticket.id);
      setDraftVersion(loaded.decision_version);
    }
  }, [detail.data, draftFor, pending, id]);

  function store(value: Pending | null) {
    remember(session, profile, value);
    if (active.current) setPending(value);
  }
  function open(ticketId: string) {
    if (!active.current) return;
    setId(ticketId); setValues({}); setBasis(null); setDraftFor(null);
    history.replaceState(null, '', '?profile=' + profile + '&ticket=' + encodeURIComponent(ticketId));
  }
  async function refresh() {
    await query.invalidateQueries({queryKey: ['ticket', ...scope]});
    await query.invalidateQueries({queryKey: ['inbox', ...scope]});
    await query.invalidateQueries({queryKey: ['capability', ...scope]});
  }
  function terminal(result: Record<string, unknown>, envelope: Pending) {
    store(null);
    if (!active.current) return;
    send({type: 'DONE'});
    if (envelope.kind === 'create') open(result.ticket_id as string);
    else if (envelope.ticketId) setId(envelope.ticketId);
    if (envelope.kind === 'save_decision' && typeof result.decision_version === 'string') setDraftVersion(result.decision_version);
  }
  const mutation = useMutation({mutationFn: async ({envelope, body}: {envelope: Pending; body?: unknown}) => {
    if (envelope.epoch !== session.recovery_epoch) throw Error('Эпоха изменилась. Сначала сверка и новое подключение');
    store(envelope); send({type: 'SEND'});
    try {
      const result = await command(session, envelope, body);
      terminal(result, envelope); setMessage('Операция сохранена');
    } catch (error) {
      if (error instanceof ApiError && error.problem.command_status === 'failed') {
        store(null); send({type: 'DONE'});
      } else send({type: 'UNKNOWN'});
      throw error;
    } finally { await refresh(); }
  }, onError: error => setMessage(error.message)});

  function envelope(kind: Pending['kind']): Pending {
    return {key: crypto.randomUUID(), principal: session.principal_id, epoch: session.recovery_epoch,
      profile, kind, method: kind === 'save_decision' ? 'PUT' : 'POST', ticketId: kind === 'create' ? null : id,
      path: prefix + '/tickets' + (kind === 'create' ? '' : '/' + id + (kind === 'predict' ? '/predict' : '/decision')),
      expectedVersion: draftVersion, basis};
  }
  function bodyFor(item: Pending): unknown {
    if (item.kind === 'create') {
      const blank = (value: string) => !value.replace(/[\s\u001c-\u001f\u0085\ufeff]/gu, '');
      if (blank(subject) || blank(text) || subject.includes('\0') || text.includes('\0')
          || Array.from(subject).length > 128 || Array.from(text).length > 2048)
        throw Error('Заполните тему до 128 и текст до 2048 символов');
      return {subject, text};
    }
    if (item.kind === 'predict') return undefined;
    if (!capability.data) throw Error('Сначала дождитесь загрузки доступных полей');
    const tasks = capability.data?.tasks ?? [];
    const body: Values = {expected_version: item.expectedVersion ?? '0', prediction_id: item.basis ?? null};
    for (const task of tasks) {
      const value = values[task.task_id] ?? detail.data?.current_decision?.[task.task_id as keyof Decision] ?? '';
      body[task.task_id] = typeof value === 'string' ? value : null;
    }
    if (profile === 'endava-native-v1' && body.ticket_type === '1') body.urgency = null;
    return body;
  }
  function perform(kind: Pending['kind']) {
    try {
      const item = envelope(kind);
      mutation.mutate({envelope: item, body: bodyFor(item)});
    } catch (error) { setMessage((error as Error).message); }
  }
  async function reconcile() {
    if (!pending) return;
    if (pending.epoch !== session.recovery_epoch) { setMessage('Эпоха изменилась; повтор старой команды отключён'); return; }
    try {
      const receipt = await api<{status: string; result: Record<string, unknown>}>(prefix + '/commands/' + pending.key,
        {headers: {'X-Recovery-Epoch': pending.epoch}});
      if (receipt.status === 'running') { setMessage('Команда ещё выполняется. Повторите сверку'); return; }
      if (receipt.status === 'succeeded') terminal(receipt.result, pending);
      else { store(null); send({type: 'DONE'}); }
      setMessage(receipt.status === 'succeeded' ? 'Исход команды подтверждён' : String(receipt.result.detail));
      await refresh();
    } catch (error) { setMessage((error as Error).message + '. Новая команда автоматически не отправлена'); }
  }
  const d = detail.data;
  function apply() {
    if (!d?.latest_prediction) return;
    setValues({department: d.latest_prediction.department, priority: d.latest_prediction.priority});
    setBasis(d.latest_prediction.id);
    setMessage('Рекомендации перенесены в форму. Проверьте и сохраните решение');
  }

  return <section>
    <h1>{profile === 'polaris-support-v1' ? 'Поддержка Polaris' : 'Endava: ручная обработка'}</h1>
    <p className="hint">{capability.data?.prediction_ready ? 'Готовые модели №9 подключены. Решение остаётся за оператором.'
      : 'Прогноз недоступен. Создание заявки и ручное решение остаются доступны.'}</p>
    {pending && <aside role="alert"><strong>Сначала уточните исход предыдущей команды</strong>
      <p>Ключ: {pending.key}. После перезагрузки исходные поля не сохраняются в браузере.</p>
      <button disabled={busy} onClick={reconcile}>Сверить команду</button>
      <button disabled={busy || pending.epoch !== session.recovery_epoch} onClick={() => {
        try { mutation.mutate({envelope: pending, body: bodyFor(pending)}); }
        catch (error) { setMessage((error as Error).message); }
      }}>Повторить с тем же ключом и проверенными полями</button></aside>}
    <div className="columns"><div className="panel">
      <h2>Новое обращение</h2>
      <label>Тема <input value={subject} onChange={e => setSubject(e.target.value)}/></label>
      <label>Текст <textarea value={text} onChange={e => setText(e.target.value)}/></label>
      <p className="hint">Polaris: англоязычное обращение. До 128 / 2048 символов.</p>
      <button disabled={busy || !!pending} onClick={() => perform('create')}>Создать заявку</button>
      <h2>Последние заявки</h2>
      {inbox.error && <p role="alert">{inbox.error.message}</p>}
      <ul className="inbox">{inbox.data?.items.map(t => <li key={t.id}><button disabled={busy || !!pending}
        onClick={() => open(t.id)}>{t.subject}<small>{new Date(t.created_at).toLocaleString()}</small></button></li>)}</ul>
    </div><div className="panel">
      {!id && <p>Создайте заявку или откройте её из списка.</p>}
      {detail.error && <p role="alert">{detail.error.message}</p>}
      {d && <>
        <h2>{d.ticket.subject}</h2><p className="ticket-text">{d.ticket.text}</p><small>№ {d.ticket.id}</small>
        <button disabled={busy || !!pending} onClick={async () => {
          await detail.refetch(); setDraftFor(null); setValues({});
        }}>Обновить карточку и сбросить черновик</button>
        <h3>Последняя рекомендация</h3>
        {d.latest_prediction ? <div><p>{names[d.latest_prediction.department]} · {names[d.latest_prediction.priority]}</p>
          <p className="hint">Подразделение: {score(d.latest_prediction.department_confidence)}<br/>
            Приоритет: {score(d.latest_prediction.priority_confidence)}<br/>
            Версия модели: {d.latest_prediction.model_version}</p>
          <button disabled={busy || !!pending} onClick={apply}>Применить рекомендации</button></div> : <p>Прогноза пока нет.</p>}
        <button disabled={busy || !!pending || !capability.data?.prediction_ready} onClick={() => perform('predict')}>Получить прогноз</button>
        <h3>Решение оператора</h3>
        {capability.data?.tasks.map(task => {
          const current = values[task.task_id] ?? d.current_decision?.[task.task_id as keyof Decision] ?? '';
          const type = values.ticket_type ?? d.current_decision?.ticket_type;
          const restoring = pending?.kind === 'save_decision' && pending.ticketId === id;
          return <label key={task.task_id}>{names[task.task_id]} <select disabled={busy || (!!pending && !restoring) || (task.task_id === 'urgency' && type === '1')}
            value={typeof current === 'string' ? current : ''} onChange={e => setValues(old => ({...old,
              [task.task_id]: e.target.value, ...(task.task_id === 'ticket_type' ? {urgency: null} : {})}))}>
            <option value="">Выберите значение</option>{task.domain_labels.map(value =>
              <option key={value} value={value}>{names[value] ?? value}</option>)}</select></label>;
        })}
        <label className="check"><input type="checkbox" checked={basis === null} disabled={busy || !!pending}
          onChange={e => setBasis(e.target.checked ? null : d.latest_prediction?.id ?? null)}/> Ручное решение без привязки к прогнозу</label>
        <button disabled={busy || !!pending || !capability.data} onClick={() => perform('save_decision')}>Сохранить решение</button>
        {d.current_decision && <div aria-label="Сохранённое решение"><h3>Сохранено на сервере</h3>
          <dl>{capability.data?.tasks.map(task => {
            const value = d.current_decision?.[task.task_id as keyof Decision];
            return <div key={task.task_id}><dt>{names[task.task_id]}</dt><dd>
              {typeof value === 'string' ? names[value] ?? value : 'Не применяется'}</dd></div>;
          })}</dl>
          <p className="hint">Ревизия {d.current_decision.revision}, оператор {d.current_decision.operator_id}<br/>
          {new Date(d.current_decision.created_at).toLocaleString()}<br/>
          Основание: {d.current_decision.prediction_id ?? 'ручное решение'}</p></div>}
        {d.decision_basis_prediction && d.decision_basis_prediction.id !== d.latest_prediction?.id &&
          <p className="hint">Решение связано с прежней рекомендацией: {names[d.decision_basis_prediction.department]}
            {' · '}{names[d.decision_basis_prediction.priority]}. Новый прогноз её не заменяет.</p>}
      </>}
    </div></div>
    <p className="message" role="status" aria-live="polite">{message}</p>
  </section>;
}
