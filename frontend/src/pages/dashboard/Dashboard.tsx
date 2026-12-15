import { useQuery } from '@tanstack/react-query';
import { api } from '../../shared/api';
import { names } from '../../entities/ticket';
import { endavaLabel } from '../../entities/endava';
import type { Capability, Identity, Overview, Profile } from '../../entities/ticket';

interface Props { identity: Identity; profile: Profile; teamOnly: boolean; demo: boolean; onOpen: (id: string) => void; onQueue: () => void }
const number = (value: number) => value.toLocaleString('ru-RU');

function Distribution({items, label}: {items: {label: string; count: number}[]; label: (value: string) => string}) {
  const max = Math.max(1, ...items.map(x => x.count));
  return items.length ? <div className="distribution">{items.map(item => <div key={item.label}>
    <div className="distribution-label"><span>{label(item.label)}</span><strong>{number(item.count)}</strong></div>
    <div className="bar-track"><span style={{width: `${item.count / max * 100}%`}}/></div>
  </div>)}</div> : <div className="empty"><span>◌</span><p>Пока нет сохранённых решений</p></div>;
}

export function Dashboard({identity, profile, teamOnly, demo, onOpen, onQueue}: Props) {
  const query = useQuery({queryKey: ['operations', identity.user.id, identity.session.recovery_epoch, profile],
    queryFn: () => api<Overview>('/api/v2/operations/overview?profile_id=' + profile)});
  const capability = useQuery({queryKey: ['capability', identity.user.id, identity.session.recovery_epoch, profile],
    queryFn: () => api<Capability>('/api/v2/workspaces/' + profile + '/capabilities')});
  const manager = identity.user.role === 'manager';
  const endava = profile === 'endava-native-v1';
  const title = (field: string) => (value: string) => endava ? endavaLabel(field, value)
    : names[value] ?? (value === 'not_applicable' ? 'Не применяется' : value);
  if (query.isPending) return <div className="panel" role="status">Загружаем сводку…</div>;
  if (query.error) return <div className="panel error" role="alert">{query.error.message}<button onClick={() => query.refetch()}>Повторить</button></div>;
  const data = query.data;
  const max = Math.max(1, ...data.daily.map(x => x.count));
  const team = <section className="panel"><div className="panel-heading"><div><h2>Участники пространства</h2><p className="hint">Текущие решения по выбранному профилю</p></div><span className="pill">{data.team.length} аккаунта</span></div>
    <div className="table-scroll"><table><thead><tr><th>Участник</th><th>Роль</th><th>Статус</th><th>Решений</th><th>Последний вход</th></tr></thead>
      <tbody>{data.team.map(user => <tr key={user.id}><td><strong>{user.display_name}</strong><small>@{user.username}</small></td>
        <td>{user.role === 'manager' ? 'Руководитель' : 'Оператор'}</td><td><span className={'status-pill ' + (user.active ? 'success' : '')}>{user.active ? 'Активен' : 'Отключён'}</span></td>
        <td>{number(user.decisions)}</td><td>{user.last_login_at ? new Date(user.last_login_at).toLocaleString('ru-RU') : 'Входов пока нет'}</td></tr>)}</tbody></table></div>
    <p className="hint">Активен: аккаунт разрешён к использованию. Это не статус присутствия. Исторические авторы не переименованы в новые аккаунты.</p>
  </section>;
  return <div className="dashboard"><div className="overview-toolbar"><span className={'status-pill ' + (capability.data?.prediction_ready ? 'success' : 'waiting')}>
    {capability.isPending ? 'Проверяем готовность' : capability.error ? 'Готовность не подтверждена' :
      capability.data?.prediction_ready ? 'Модель доступна' : endava && demo ? 'Экспериментальный ML-прогноз' : 'Ручная обработка'}</span>
    <span className="hint">Обновлено {new Date(data.as_of).toLocaleTimeString('ru-RU')}</span>
    <button className="quiet" disabled={query.isFetching || capability.isFetching}
      onClick={() => { query.refetch(); capability.refetch(); }}>↻ Обновить сводку</button></div>
    {teamOnly ? team : <>
      <div className="stats-grid">{[
        ['Все обращения', data.totals.total, 'В выбранном профиле', 'navy'],
        ['Ожидают решения', data.totals.waiting, 'Без сохранённого решения', 'gold'],
        [manager ? 'Решение сохранено' : 'Мои решения', manager ? data.totals.decided : data.totals.my_decisions,
          manager ? 'Текущие решения команды' : 'Текущее решение за вашим аккаунтом', 'green'],
        ['Новые за 24 часа', data.totals.new_today, 'По времени создания', 'amethyst']
      ].map(([title, value, description, color]) => <article className={'stat-card ' + color} key={String(title)}>
        <div className="stat-label">{title}<span aria-hidden="true">↗</span></div><strong>{number(value as number)}</strong><small>{description}</small></article>)}</div>
      <div className="dashboard-grid"><section className="panel volume"><div className="panel-heading"><div><h2>Поток обращений</h2>
        <p className="hint">Последние 7 дней · календарные дни UTC</p></div><span className="pill">7 дней</span></div>
        <div className="chart" role="img" aria-label={data.daily.map(d => `${d.day}: ${d.count}`).join('; ')}>
          {data.daily.map(day => <div className="chart-column" key={day.day}><strong>{number(day.count)}</strong>
            <div className="chart-bar-space"><div style={{height: `${Math.max(day.count ? 3 : 0, day.count / max * 100)}%`}}/></div><small>{day.day}</small></div>)}
        </div></section>
        <section className="panel"><div className="panel-heading"><div><h2>{endava ? 'Категории обращений' : 'Маршруты решений'}</h2>
          <p className="hint">Сохранённый выбор команды</p></div></div><Distribution items={data.distribution} label={title('category')}/></section></div>
      <div className="dashboard-grid"><section className="panel"><div className="panel-heading"><div><h2>Последние обращения</h2><p className="hint">Общая очередь команды</p></div>
        <button className="quiet" onClick={onQueue}>Все обращения →</button></div>
        {data.recent.length ? <div className="recent-list">{data.recent.map(ticket => <button key={ticket.id} onClick={() => onOpen(ticket.id)}>
          <span className="ticket-icon" aria-hidden="true">▤</span><span><strong>{ticket.subject}</strong><small>{new Date(ticket.created_at).toLocaleString('ru-RU')}
            {ticket.decision_id ? ' · ' + ticket.operator_name : ''}</small></span><span className={'status-pill ' + (ticket.decision_id ? 'success' : 'waiting')}>
              {ticket.decision_id ? 'Решение сохранено' : 'Ожидает решения'}</span></button>)}</div> : <div className="empty"><p>Очередь пока пуста</p><button onClick={onQueue}>Открыть рабочее место</button></div>}
      </section><section className="panel"><div className="panel-heading"><div><h2>{endava ? 'Срочность обращений' : 'Приоритеты решений'}</h2>
        <p className="hint">{number(data.totals.manual)} решений без привязки к прогнозу</p></div></div><Distribution items={data.priorities} label={title('urgency')}/>
        <p className="hint">Эти показатели описывают работу очереди, а не точность модели.</p></section></div>
      {manager && team}
    </>}
  </div>;
}
