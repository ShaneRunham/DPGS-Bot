import { useEffect, useState } from 'react'
import { toast } from './api'
import { Icon } from './ui'

type Topic = { id: string; label: string }
const b64 = (s: string) => Uint8Array.from(atob((s + '='.repeat((4 - s.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))
const post = async (path: string, body: object) =>
  (await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-HQ': '1' }, body: JSON.stringify(body) })).json().catch(() => ({}))

/** Me › Notifications: today's push system (/api/m/push-*), from the /v2/ service worker. */
export function Notifications({ pushKey, topics }: { pushKey: string; topics: Topic[] }) {
  const [state, setState] = useState<'wait' | 'none' | 'ios' | 'blocked' | 'off' | 'on'>('wait')
  const [on, setOn] = useState<string[]>([])

  const check = async () => {
    if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window))
      return setState(/iphone|ipad|ipod/i.test(navigator.userAgent) ? 'ios' : 'none')
    if (Notification.permission === 'denied') return setState('blocked')
    const sub = await (await navigator.serviceWorker.ready).pushManager.getSubscription()
    if (!sub) return setState('off')
    const j = await post('/api/m/push-topics', { endpoint: sub.endpoint })
    if (!j.topics) { await sub.unsubscribe(); return setState('off') }
    setOn(j.topics); setState('on')
  }
  useEffect(() => { check() }, [])

  const turnOn = async () => {
    if (await Notification.requestPermission() !== 'granted') return check()
    const reg = await navigator.serviceWorker.ready
    const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(pushKey) })
    await post('/api/m/push-sub', { app: 'v2', sub: sub.toJSON(), topics: topics.map(t => t.id) })
    check()
  }
  const flip = async (id: string) => {
    navigator.vibrate?.(10)
    const next = on.includes(id) ? on.filter(x => x !== id) : [...on, id]
    setOn(next)
    const sub = await (await navigator.serviceWorker.ready).pushManager.getSubscription()
    if (!sub) return check()
    await post('/api/m/push-sub', { app: 'v2', sub: sub.toJSON(), topics: next })
  }
  const test = async () => {
    const sub = await (await navigator.serviceWorker.ready).pushManager.getSubscription()
    if (!sub) return check()
    const j = await post('/api/m/push-test', { endpoint: sub.endpoint })
    toast(j.text || 'Something went wrong', String(j.text).startsWith('Sent'))
  }

  const line = { wait: 'Checking…', none: "This browser can't do notifications.", blocked: 'Blocked for this site. Allow them in your browser settings.',
    ios: 'On iPhone, install the app first (Share › Add to Home Screen), then open it from there.', off: 'Off on this device', on: 'On for this device' }[state]
  return (
    <section><div className="sh"><h2>Notifications</h2></div>
      <div className="card pad">
        <div className="row"><div className="iconbox"><Icon name="bell" /></div>
          <div style={{ flex: 1, minWidth: 0 }}><div className="nm">On this device</div><div className="t2 sm">{line}</div></div>
          {state === 'off' && <button className="btn sm" onClick={turnOn}>Turn on</button>}</div>
        {state === 'on' && <div style={{ marginTop: 6 }}>
          {topics.map(t => (
            <label key={t.id} className="sw"><div className="nm" style={{ fontSize: 14 }}>{t.label}</div>
              <input type="checkbox" checked={on.includes(t.id)} onChange={() => flip(t.id)} aria-label={t.label} /></label>))}
          <button className="btn sm sec" onClick={test} style={{ marginTop: 12, width: '100%' }}><Icon name="bell" size={16} />Send me a test</button>
        </div>}
      </div>
    </section>
  )
}
