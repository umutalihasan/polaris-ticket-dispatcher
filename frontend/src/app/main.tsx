import { createRoot } from 'react-dom/client';
import { useState } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { api } from '../shared/api';
import type { Profile, Session } from '../entities/ticket';
import { Workspace } from '../pages/workspace/Workspace';
import './style.css';

const client = new QueryClient({defaultOptions: {
  queries: {retry: false, refetchOnWindowFocus: false}, mutations: {retry: false}
}});

function App() {
  const session = useQuery({queryKey: ['session'], queryFn: () => api<Session>('/api/v1/session')});
  const allowed = useQuery({queryKey: ['workspaces', session.data?.principal_id, session.data?.recovery_epoch],
    queryFn: () => api<{profiles: Profile[]}>('/api/v2/workspaces'), enabled: !!session.data});
  const initial = new URLSearchParams(location.search).get('profile');
  const [profile, setProfile] = useState<Profile>(initial === 'endava-native-v1' ? initial : 'polaris-support-v1');
  const [dark, setDark] = useState(false);
  if (session.isPending) return <main><p>Подключение к рабочему месту…</p></main>;
  if (session.error) return <main><h1>Рабочее место недоступно</h1><p>{session.error.message}</p>
    <button onClick={() => location.reload()}>Повторить подключение</button></main>;
  return <div data-theme={dark ? 'dark' : 'light'}>
    <header><strong>POLARIS</strong><span>Рабочее место оператора</span>
      <button onClick={() => setDark(!dark)}>{dark ? 'Светлая тема' : 'Тёмная тема'}</button></header>
    <main><nav aria-label="Профили">{allowed.data?.profiles.map(id => <button key={id} aria-pressed={id === profile}
      onClick={() => {setProfile(id); history.replaceState(null, '', '?profile=' + id);}}>
      {id === 'polaris-support-v1' ? 'Polaris' : 'Endava'}</button>)}</nav>
      {allowed.error && <p role="alert">{allowed.error.message}</p>}
      {session.data && allowed.data?.profiles.includes(profile) && <Workspace
        key={session.data.principal_id + session.data.recovery_epoch + profile} session={session.data} profile={profile}/>}
    </main>
  </div>;
}

createRoot(document.getElementById('root')!).render(<QueryClientProvider client={client}><App/></QueryClientProvider>);
