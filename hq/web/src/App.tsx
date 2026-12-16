import { useEffect, useState } from 'react'
import { flushSync } from 'react-dom'
import { useApi, useReachable, type Me } from './api'
import { Icon, Link, type IconName } from './ui'
import Home from './pages/Home'
import Ranks from './pages/Ranks'
import Crew from './pages/Crew'
import Rider from './pages/Rider'
import Clips from './pages/Clips'
import Staff from './pages/Staff'
import ModLog from './pages/ModLog'
import Plate from './pages/Plate'
import Plates from './pages/Plates'
import Rules from './pages/Rules'
import News from './pages/News'

const TABS: [string, IconName, string][] = [
  ['/v2/', 'home', 'Home'], ['/v2/clips', 'film', 'Clips'], ['/v2/ranks', 'trophy', 'Ranks'],
  ['/v2/crew', 'users', 'Crew'], ['/v2/me', 'user', 'Me'],
]

function usePath() {
  const [path, setPath] = useState(location.pathname)
  useEffect(() => {
    const on = () => flushSync(() => setPath(location.pathname))
    addEventListener('popstate', on)
    return () => removeEventListener('popstate', on)
  }, [])
  return path.replace(/^\/v2$/, '/v2/')
}

/** Pages not moved over yet: say so, and link to today's version. */
function NotYet({ title, old }: { title: string; old: string }) {
  return (
    <>
      <div className="title">{title}</div>
      <main>
        <div className="card empty"><div className="iconbox"><Icon name="clock" /></div>
          <div><div className="nm">Not moved over yet</div>
            <div className="t2 sm" style={{ marginTop: 2 }}>This page is still being rebuilt. <a href={old} style={{ color: 'var(--acc)' }}>Open today's version</a></div></div></div>
      </main>
    </>
  )
}

export default function App() {
  const path = usePath()
  const me = useApi<Me>('me')
  const up = useReachable()
  const tabs = me?.staff ? [...TABS, ['/v2/staff', 'shield', 'Staff'] as [string, IconName, string]] : TABS
  const page = path === '/v2/' ? <Home /> : path === '/v2/ranks' ? <Ranks /> : path === '/v2/crew' ? <Crew /> : path === '/v2/clips' ? <Clips /> : path === '/v2/staff' && me?.staff ? <Staff /> : path === '/v2/staff/log' && me?.staff ? <ModLog /> : path === '/v2/me' ? <Rider key="me" id="me" /> : path === '/v2/plate' ? <Plate /> : path === '/v2/plates' ? <Plates /> : path === '/v2/rules' ? <Rules /> : path === '/v2/news' ? <News /> : path.startsWith('/v2/u/') ? <Rider key={path} id={path.slice(6)} /> : (() => {
    const t = tabs.find(([h]) => h === path)
    return <NotYet title={t ? t[2] : 'Not found'} old={t ? path.replace('/v2', '') : '/'} />
  })()

  return (
    <>
      <div className="top">
        <img className="logo" src="/static/icon.png" alt="" />
        <div className="brand">DPGS <b>HQ</b></div>
        <Link to="/v2/me" className="r" label="Me">{me && <img className="me" src={me.av} alt="" />}</Link>
      </div>
      <div className="page">{page}</div>
      {!up && <div className="offline" role="status"><i />Can't reach HQ right now · trying again</div>}
      <nav>
        <Link to="/v2/" className="side-brand"><img src="/static/icon.png" alt="" /><span>DPGS <b>HQ</b></span></Link>
        {tabs.map(([h, i, l]) => (
          <Link key={h} to={h} className={h === (path.startsWith('/v2/u/') || path === '/v2/plates' ? '/v2/crew' : path.startsWith('/v2/staff') ? '/v2/staff' : path === '/v2/plate' ? '/v2/me' : path) ? 'on' : ''}><span className="pill"><Icon name={i} size={22} /></span>{l}</Link>
        ))}
        {me && <div className="side-me"><img src={me.av} alt="" />
          <div style={{ minWidth: 0 }}><div className="nm">{me.name}</div><a href="/logout">Log out</a></div></div>}
      </nav>
    </>
  )
}
