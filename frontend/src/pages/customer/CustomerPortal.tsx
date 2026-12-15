import { useEffect, useRef, useState } from 'react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, ApiError, appBase } from '../../shared/api';
import type { CustomerTicket, Identity } from '../../entities/ticket';

interface Props { identity: Identity; dark: boolean; onTheme: () => void; onLogout: () => void; logoutBusy: boolean; logoutError: string }
interface Pending { key: string; principal: string; epoch: string }
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const statusName = (ticket: CustomerTicket) => ticket.status === 'routed' ? 'Маршрут определён' : 'Получено поддержкой';

export function CustomerPortal({identity, dark, onTheme, onLogout, logoutBusy, logoutError}: Props) {
  const active = useRef(true);
  useEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const query = useQueryClient();
  const storageKey = 'polaris-customer-command:' + identity.user.id;
  const [pending, setPending] = useState<Pending | null>(() => {
    try {
      const value = JSON.parse(sessionStorage.getItem(storageKey) || 'null') as Pending | null;
      return value && value.principal === identity.user.id && uuid.test(value.key) && uuid.test(value.epoch) ? value : null;
    } catch { return null; }
  });
  const [id, setId] = useState<string | null>(() => new URLSearchParams(location.search).get('request'));
  const [composing, setComposing] = useState(!id);
  const [subject, setSubject] = useState('');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const scope = [identity.user.id, identity.session.recovery_epoch];
  const list = useInfiniteQuery({queryKey: ['customer-inbox', ...scope], initialPageParam: null as string | null,
    queryFn: ({pageParam}) => api<{items: CustomerTicket[]; next_cursor: string | null}>('/api/v2/customer/tickets'
      + (pageParam ? '?cursor=' + encodeURIComponent(pageParam) : '')),
    getNextPageParam: page => page.next_cursor ?? undefined,
    refetchInterval: query => (query.state.data?.pages.length ?? 1) === 1 ? 15000 : false});
  const detail = useQuery({queryKey: ['customer-ticket', ...scope, id], queryFn: () => api<CustomerTicket>('/api/v2/customer/tickets/' + id),
    enabled: !!id && !composing, refetchInterval: 15000});
  const items = Array.from(new Map(list.data?.pages.flatMap(page => page.items).map(t => [t.id, t]) ?? []).values());

  function remember(value: Pending | null) {
    if (value) sessionStorage.setItem(storageKey, JSON.stringify(value)); else sessionStorage.removeItem(storageKey);
    if (active.current) setPending(value);
  }
  function open(ticket: string) {
    if (!active.current) return;
    setId(ticket); setComposing(false);
    history.replaceState(null, '', '?request=' + encodeURIComponent(ticket));
  }
  async function refresh() {
    await query.invalidateQueries({queryKey: ['customer-inbox', ...scope]});
    await query.invalidateQueries({queryKey: ['customer-ticket', ...scope]});
  }
  function created(ticketId: string) {
    remember(null);
    if (!active.current) return;
    setSubject(''); setText(''); open(ticketId); setMessage('Обращение принято. Номер и текст сохранены в вашем кабинете.');
  }
  async function submit() {
    if (busy) return;
    try {
      const blank = (s: string) => !s.replace(/[\s\u001c-\u001f\u0085\ufeff]/gu, '');
      if (blank(subject) || blank(text) || Array.from(subject).length > 128 || Array.from(text).length > 2048
          || /[\u0000\ud800-\udfff]/u.test(subject + text))
        throw Error('Заполните тему до 128 и описание до 2048 символов.');
      const envelope = pending ?? {key: crypto.randomUUID(), principal: identity.user.id, epoch: identity.session.recovery_epoch};
      if (envelope.epoch !== identity.session.recovery_epoch) throw Error('Состояние сервера изменилось. Сообщите поддержке ключ предыдущей отправки.');
      const body = {subject, text};
      remember(envelope); setBusy(true); setMessage('Отправляем обращение…');
      const result = await api<{ticket_id: string}>('/api/v2/customer/tickets', {method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': identity.session.csrf_token,
          'X-Recovery-Epoch': envelope.epoch, 'Idempotency-Key': envelope.key}, body: JSON.stringify(body)});
      created(result.ticket_id);
    } catch (e) {
      if (e instanceof ApiError && e.problem.command_status === 'failed') remember(null);
      if (active.current) setMessage((e as Error).message);
    } finally {
      if (active.current) setBusy(false);
      await refresh();
    }
  }
  async function reconcile() {
    if (!pending || busy) return;
    if (pending.epoch !== identity.session.recovery_epoch) { setMessage('Состояние сервера изменилось. Сохраните ключ отправки и обратитесь в поддержку.'); return; }
    setBusy(true);
    try {
      const result = await api<{status: string; result: {ticket_id?: string; detail?: string} | null}>
        ('/api/v2/customer/commands/' + pending.key, {headers: {'X-Recovery-Epoch': pending.epoch}});
      if (result.status === 'succeeded' && result.result?.ticket_id) created(result.result.ticket_id);
      else if (result.status === 'failed') { remember(null); if (active.current) setMessage(result.result?.detail ?? 'Отправка отклонена. Проверьте поля.'); }
      else if (active.current) setMessage('Отправка ещё выполняется. Повторите проверку позже.');
      await refresh();
    } catch (e) { if (active.current) setMessage((e as Error).message + '. Новое обращение автоматически не отправлено.'); }
    finally { if (active.current) setBusy(false); }
  }
  const ticket = detail.data;
  return <div className="customer-shell"><header className="customer-header"><a className="brand" href={appBase}><span className="brand-mark" aria-hidden="true">✦</span>
    POLARIS<span>ПОДДЕРЖКА</span></a><div className="customer-account"><span>{identity.user.display_name}</span>
      <button className="theme-button" onClick={onTheme}>{dark ? '☀ Светлая тема' : '☾ Тёмная тема'}</button>
      <button disabled={logoutBusy} onClick={onLogout}>Выйти</button></div></header>
    <main className="customer-content"><section className="customer-welcome"><div><p className="eyebrow">ЛИЧНЫЙ КАБИНЕТ</p>
      <h1>Поддержка рядом.</h1><p>Расскажите, что случилось. Здесь сохраняются ваши обращения и их текущий статус.</p></div>
      <button className="primary" disabled={busy || !!pending} onClick={() => {setComposing(true); history.replaceState(null, '', appBase);}}>＋ Новое обращение</button></section>
      {logoutError && <p role="alert" className="error">{logoutError}</p>}
      {pending && <aside className="customer-recovery" role="alert"><h2>Уточните результат предыдущей отправки</h2>
        <p>При потере соединения обращение могло сохраниться. Сначала проверьте отправку, чтобы не создать повтор.</p>
        <button disabled={busy} onClick={reconcile}>Проверить отправку</button>
        <button disabled={busy || pending.epoch !== identity.session.recovery_epoch} onClick={() => setComposing(true)}>Восстановить поля для повтора</button>
        <details><summary>Ключ отправки</summary><small>{pending.key}</small><p className="hint">Текст обращения не сохраняется в браузере после перезагрузки.</p></details>
      </aside>}
      <p className="message" role="status" aria-live="polite">{message}</p>
      <div className="customer-columns"><section className="panel"><div className="panel-heading"><h2>Мои обращения</h2>
        <button className="quiet" disabled={list.isFetching || busy} onClick={refresh}>↻ Обновить</button></div>
        {list.isPending && <p className="hint" role="status">Загружаем ваши обращения…</p>}
        {list.error && <p role="alert" className="error">{list.error.message}</p>}
        {!list.isPending && !list.error && !items.length && <div className="empty"><span>▤</span><p>Пока нет обращений.<br/>Отправьте первое через форму рядом.</p></div>}
        <ul className="inbox customer-list">{items.map(item => <li key={item.id}><button aria-pressed={!composing && id === item.id} disabled={busy}
          onClick={() => open(item.id)}><strong>{item.subject}</strong><small>{new Date(item.created_at).toLocaleString('ru-RU')}</small>
          <span className={'status-pill ' + (item.status === 'routed' ? 'success' : 'waiting')}>{statusName(item)}</span></button></li>)}</ul>
        {list.hasNextPage && <button className="quiet" disabled={list.isFetchingNextPage || busy} onClick={() => list.fetchNextPage()}>Показать ещё</button>}
      </section><section className="panel customer-ticket">{composing ? <>
        <span className="pill">Новое обращение</span><h2>Чем можем помочь?</h2><p className="hint">Краткая тема и подробное описание помогут команде разобраться в ситуации.</p>
        <form onSubmit={e => {e.preventDefault(); void submit();}}>
          <label htmlFor="customer-subject">Тема обращения</label><input id="customer-subject" required value={subject} disabled={busy}
            onChange={e => setSubject(e.target.value)} placeholder="Например, не удаётся войти в аккаунт"/><small>{Array.from(subject).length}/128</small>
          <label htmlFor="customer-text">Что произошло?</label><textarea id="customer-text" required value={text} disabled={busy}
            onChange={e => setText(e.target.value)} placeholder="Опишите проблему и что вы уже попробовали."/><small>{Array.from(text).length}/2048</small>
          <p className="hint">В этой версии Polaris ориентирован на обращения на английском языке. Не указывайте пароли и платёжные реквизиты.</p>
          <button className="primary" type="submit" disabled={busy || (!!pending && pending.epoch !== identity.session.recovery_epoch)}>
            {busy ? 'Отправляем…' : pending ? 'Повторить прежнюю отправку с этими полями' : 'Отправить обращение'}</button>
        </form>
      </> : <>{detail.isPending && <p role="status">Загружаем обращение…</p>}{detail.error && <p className="error" role="alert">{detail.error.message}</p>}
        {ticket && <><span className={'status-pill ' + (ticket.status === 'routed' ? 'success' : 'waiting')}>{statusName(ticket)}</span>
          <h2>{ticket.subject}</h2><p className="ticket-text">{ticket.text}</p><dl><div><dt>Отправлено</dt><dd>{new Date(ticket.created_at).toLocaleString('ru-RU')}</dd></div>
            {ticket.routed_at && <div><dt>Назначение обновлено</dt><dd>{new Date(ticket.routed_at).toLocaleString('ru-RU')}</dd></div>}</dl>
          <p className="hint">{ticket.status === 'routed' ? 'Команда определила маршрут обработки. Этот статус не означает, что проблема уже решена.' : 'Обращение сохранено и доступно команде поддержки.'}</p>
          <details className="audit-details"><summary>Номер обращения</summary><small>{ticket.id}</small></details>
          <button className="quiet" disabled={detail.isFetching} onClick={() => detail.refetch()}>↻ Обновить статус</button></>}
      </>}</section></div>
    </main><footer className="customer-footer">Polaris Support<span>Ваши обращения доступны только вам и команде поддержки.</span></footer>
  </div>;
}
