import { createRoot } from 'react-dom/client';
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { api, ApiError, appBase, resetAccessGeneration } from '../shared/api';
import type { Identity, Profile } from '../entities/ticket';
import { Workspace } from '../pages/workspace/Workspace';
import { Dashboard } from '../pages/dashboard/Dashboard';
import { CustomerPortal } from '../pages/customer/CustomerPortal';
import './style.css';

const client = new QueryClient({defaultOptions: {
  queries: {retry: false, refetchOnWindowFocus: false}, mutations: {retry: false}
}});
const demoMode = location.origin === 'http://127.0.0.1:8012' || appBase === '/projeler/risk/demo/';
type View = 'overview' | 'tickets' | 'team';
type DemoRole = Identity['user']['role'];
type DemoAccount = {role: DemoRole; display_name: string};
const demoDescriptions: Record<DemoRole, {title: string; description: string}> = {
  customer: {title: 'Клиент', description: 'Создаёт обращение и следит за его статусом'},
  operator: {title: 'Оператор', description: 'Обрабатывает очередь и сохраняет решение'},
  manager: {title: 'Руководитель', description: 'Просматривает сводку и уточняет решение'}
};
function Mark() { return <span className="brand-mark" aria-hidden="true">✦</span>; }

function Login({onLogin}: {onLogin: (value: Identity) => void}) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const demo = useQuery({queryKey: ['demo-roles'], queryFn: () => api<DemoAccount[]>('/api/v2/auth/demo-roles'),
    enabled: demoMode});
  async function signIn(path: string, credentials: {username: string; password: string} | {role: DemoRole}) {
    setBusy(true); setError('');
    try {
      const challenge = await api<{csrf_token: string}>('/api/v2/auth/challenge');
      const value = await api<Identity>(path, {method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': challenge.csrf_token},
        body: JSON.stringify(credentials)});
      setPassword(''); onLogin(value);
    } catch (e) {
      setPassword('');
      setError(e instanceof ApiError && e.status === 401 ? 'Неверное имя пользователя или пароль.' :
        e instanceof ApiError ? e.problem.detail : 'Не удалось подключиться. Проверьте соединение.');
    } finally { setBusy(false); }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void signIn('/api/v2/auth/login', {username, password});
  }
  return <main className="login-layout">
    <section className="login-story"><a className="brand" href={appBase}><Mark/>POLARIS<span>WORKSPACE</span></a>
      <div className="orbit" aria-hidden="true"><i/><i/><i/><span>✦</span></div>
      <div><p className="eyebrow">ЕДИНОЕ РАБОЧЕЕ ПРОСТРАНСТВО</p><h1>Каждое обращение.<br/>На своём месте.</h1>
        <p>Рекомендации помогают выбрать маршрут.<br/>Люди принимают решения.</p></div>
      <small>Поддержка · Операции · Контроль</small>
    </section>
    <section className="login-form"><div className="login-card">{demoMode ? <>
      <span className="pill">Демо Polaris</span><h2>Выберите роль</h2>
      <p className="hint">Войдите в учебный кабинет. Для смены роли выйдите из текущего аккаунта.</p>
      {demo.isPending ? <p className="hint" role="status">Загружаем роли…</p> : demo.data?.length ?
        <div className="demo-roles">{demo.data.map(account => <button key={account.role} type="button" disabled={busy}
        onClick={() => void signIn('/api/v2/auth/demo-login', {role: account.role})}>
        <strong>{demoDescriptions[account.role].title} <span>{account.display_name}</span></strong>
        <small>{demoDescriptions[account.role].description}</small>
      </button>)}</div> : <>
        <p className="error" role="alert">Не удалось загрузить роли демо.</p>
        <button type="button" className="quiet" disabled={demo.isFetching} onClick={() => void demo.refetch()}>Повторить</button>
      </>}
      {error && <p className="error" role="alert">{error}</p>}
    </> : <><span className="pill">Вход в Polaris</span>
      <h2>С возвращением</h2><p className="hint">Войдите, чтобы открыть свой кабинет.</p>
      <form onSubmit={submit}>
        <label htmlFor="username">Имя пользователя</label><input id="username" name="username" autoComplete="username"
          autoFocus required minLength={3} maxLength={32} value={username} disabled={busy} onChange={e => setUsername(e.target.value)}/>
        <label htmlFor="password">Пароль</label><input id="password" name="password" autoComplete="current-password"
          type={visible ? 'text' : 'password'} required maxLength={128} value={password} disabled={busy} onChange={e => setPassword(e.target.value)}/>
        <label className="check"><input type="checkbox" checked={visible} onChange={e => setVisible(e.target.checked)}/>Показать пароль</label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary login-submit" disabled={busy} type="submit">{busy ? 'Входим…' : 'Войти'}<span>→</span></button>
      </form><p className="login-note">Для клиентов и команды поддержки.</p></>}
    </div><small>Polaris Ticket Dispatcher</small></section>
  </main>;
}

function App() {
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [logoutBusy, setLogoutBusy] = useState(false);
  const initial = new URLSearchParams(location.search).get('profile');
  const [profile, setProfile] = useState<Profile>(initial === 'endava-native-v1' ? initial : 'polaris-support-v1');
  const [view, setView] = useState<View>(new URLSearchParams(location.search).has('ticket') ? 'tickets' : 'overview');
  const [ticketSeed, setTicketSeed] = useState(() => new URLSearchParams(location.search).get('ticket'));
  const [dark, setDark] = useState(() => localStorage.getItem('polaris-theme') === 'dark');
  useEffect(() => { localStorage.setItem('polaris-theme', dark ? 'dark' : 'light'); }, [dark]);
  useEffect(() => {
    let active = true;
    api<Identity | undefined>('/api/v2/auth/me').then(value => { if (active) setIdentity(value ?? null); }).catch(e => {
      if (active && !(e instanceof ApiError && e.status === 401)) setError('Сервис недоступен. Проверьте запуск приложения.');
    }).finally(() => { if (active) setLoading(false); });
    function expired() { resetAccessGeneration(); client.clear(); setIdentity(null); setError(''); }
    window.addEventListener('polaris:unauthorized', expired);
    return () => { active = false; window.removeEventListener('polaris:unauthorized', expired); };
  }, []);
  const allowed = useQuery({queryKey: ['workspaces', identity?.user.id, identity?.session.recovery_epoch],
    queryFn: () => api<{profiles: Profile[]}>('/api/v2/workspaces'), enabled: !!identity && identity.user.role !== 'customer'});
  function openTicket(id: string) {
    history.replaceState(null, '', '?profile=' + profile + '&ticket=' + encodeURIComponent(id)); setTicketSeed(id); setView('tickets');
  }
  async function logout() {
    if (!identity) return;
    setLogoutBusy(true); setError('');
    try {
      await api('/api/v1/session/logout', {method: 'POST', headers: {'X-CSRF-Token': identity.session.csrf_token}});
      resetAccessGeneration(); client.clear(); setIdentity(null); setView('overview');
      setProfile('polaris-support-v1'); setTicketSeed(null); history.replaceState(null, '', appBase);
    } catch (e) { setError((e as Error).message); } finally { setLogoutBusy(false); }
  }
  const manager = identity?.user.role === 'manager';
  return <div data-theme={dark ? 'dark' : 'light'}>
    {loading ? <main className="connection"><Mark/><p>Подключаем рабочий кабинет…</p></main> : !identity ?
      <>{error && <p role="alert" className="connection-error">{error}</p>}<Login onLogin={value => {
        resetAccessGeneration(); client.clear(); setIdentity(value); setError('');
      }}/></> : identity.user.role === 'customer' ? <CustomerPortal key={identity.user.id + identity.session.recovery_epoch}
        identity={identity} dark={dark} onTheme={() => setDark(!dark)} onLogout={logout} logoutBusy={logoutBusy} logoutError={error}/>
        : <div className="app-shell">
      <aside className="sidebar"><a href={appBase} className="brand"><Mark/>POLARIS<span>WORKSPACE</span></a>
        <p className="sidebar-label">РАБОЧЕЕ ПРОСТРАНСТВО</p><nav aria-label="Основная навигация">
          {([['overview', '◫', 'Обзор'], ['tickets', '▤', 'Обращения'], ...(manager ? [['team', '♧', 'Команда']] : [])] as string[][])
            .map(([id, icon, title]) => <button key={id} aria-current={view === id ? 'page' : undefined}
              onClick={() => setView(id as View)}><span aria-hidden="true">{icon}</span>{title}</button>)}
        </nav><div className="sidebar-bottom"><span className="role-label">{manager ? 'Руководитель операций' : 'Оператор поддержки'}</span>
          <p>Решения под вашим контролем.</p><button className="theme-button" onClick={() => setDark(!dark)}>
            {dark ? '☀ Светлая тема' : '☾ Тёмная тема'}</button></div></aside>
      <div className="app-body"><header className="topbar"><div className="breadcrumb">Рабочий кабинет <span>/</span>
        <strong>{view === 'overview' ? 'Обзор' : view === 'team' ? 'Команда' : 'Обращения'}</strong></div>
        <div className="account"><span className="avatar">{identity.user.display_name.slice(0, 1)}</span><div>
          <strong>{identity.user.display_name}</strong><small>{identity.user.username}</small></div>
          <button className="quiet" disabled={logoutBusy} onClick={logout}>Выйти</button></div></header>
        <main className="content"><div className="page-heading"><div><p className="eyebrow">{manager ? 'ОПЕРАЦИОННЫЙ КОНТРОЛЬ' : 'ПОДДЕРЖКА КЛИЕНТОВ'}</p>
          <h1>{view === 'overview' ? (manager ? 'Операции в одном окне' : 'Ваш рабочий день') : view === 'team' ? 'Команда и участие' : 'Работа с обращениями'}</h1>
          <p className="hint">{manager ? 'Следите за очередью и уточняйте решения команды.' : 'От обращения к решению, шаг за шагом.'}</p></div>
          <div className="profile-switch" role="group" aria-label="Профиль данных">{allowed.data?.profiles.map(id =>
            <button key={id} aria-pressed={profile === id} onClick={() => {
              setProfile(id); history.replaceState(null, '', '?profile=' + id);
            }}>{id === 'polaris-support-v1' ? 'Polaris' : 'Endava'}</button>)}</div></div>
          {(error || allowed.error) && <p className="error" role="alert">{error || allowed.error?.message}</p>}
          {allowed.isPending && <p role="status">Загружаем доступные профили…</p>}
          {allowed.data?.profiles.includes(profile) && (view === 'tickets' ? <Workspace
            key={identity.user.id + identity.session.recovery_epoch + profile + ticketSeed}
            session={identity.session} profile={profile} demo={demoMode}/> : <Dashboard identity={identity} profile={profile} demo={demoMode}
              teamOnly={view === 'team'} onOpen={openTicket} onQueue={() => setView('tickets')}/>)}
        </main><footer className="app-footer">Polaris Workspace<span>Рекомендация модели и решение человека хранятся отдельно</span></footer>
      </div></div>}
  </div>;
}

createRoot(document.getElementById('root')!).render(<QueryClientProvider client={client}><App/></QueryClientProvider>);
