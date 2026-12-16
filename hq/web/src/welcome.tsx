import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { useApi, type Me } from './api'
import { installable, ios, promptInstall, standalone } from './install'
import { Icon, Link } from './ui'

const KEY = 'hqv2:welcomed'

/** First visit only (Shane 15 Dec, for launch night): three things worth doing, each ticked off when done. */
export function Welcome() {
  const me = useApi<Me>('me')
  const [open, setOpen] = useState(() => !localStorage.getItem(KEY))
  const [inst, setInst] = useState(standalone())
  const [can, setCan] = useState(installable())
  useEffect(() => {
    const on = () => setCan(true)
    addEventListener('hq:installable', on)
    return () => removeEventListener('hq:installable', on)
  }, [])
  useEffect(() => { if (open) localStorage.setItem(KEY, String(Date.now())) }, [open])   // shown once, even if they leave via a link
  if (!open || !me) return null
  const close = () => { localStorage.setItem(KEY, String(Date.now())); setOpen(false) }
  const notif = 'Notification' in window && Notification.permission === 'granted'
  const iosBrowser = ios() && !inst
  if (inst && notif && me.hasPlate) return null   // nothing left to sort: don't show it (Shane's phone, 16 Dec)
  const rows = [
    { done: inst, icon: '📲', title: 'Get the app', text: iosBrowser ? 'Tap Share, then Add to Home Screen' : 'Opens straight from your home screen',
      act: !inst && can ? <button className="btn sm" onClick={async () => setInst(await promptInstall())}>Install</button> : null },
    { done: notif, icon: '🔔', title: 'Turn on notifications', text: iosBrowser ? 'Once it\'s on your home screen, on Me' : 'Rideouts, the weekly leaderboard, your milestones',
      act: !notif && !iosBrowser ? <Link to="/v2/me" className="btn sm sec">Set up</Link> : null },
    { done: !!me.hasPlate, icon: '🪪', title: me.hasPlate ? 'Your plate is on the wall' : 'Make your plate', text: 'Pick a design, font and slogan',
      act: !me.hasPlate ? <Link to="/v2/plate" className="btn sm sec">Make it</Link> : null },
  ]
  return createPortal(
    <div className="welcome" role="dialog" aria-modal="true" aria-label="Welcome to DPGS HQ">
      <div className="wsheet">
        <div className="whead"><img src="/static/icon-192.png" alt="" /><div><div className="nm">Welcome to DPGS HQ</div>
          <div className="t2 sm">Three things to sort first</div></div></div>
        {rows.map(r => (
          <div key={r.title} className={`wrow ${r.done ? 'done' : ''}`}>
            <span className="wic" aria-hidden="true">{r.done ? <Icon name="check" size={16} /> : r.icon}</span>
            <div style={{ flex: 1, minWidth: 0 }}><div className="nm">{r.title}</div><div className="t2 sm">{r.done ? 'Done' : r.text}</div></div>
            {!r.done && r.act}
          </div>))}
        <button className="btn wgo" onClick={close}>Let's go</button>
      </div>
    </div>, document.body)
}
