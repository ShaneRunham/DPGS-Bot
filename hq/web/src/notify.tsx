import { useState } from 'react'
import { toast } from './api'
import { Icon } from './ui'

export type NotifyInfo = { devices: number; people: number; mine: number; left: number; pages: { url: string; label: string }[] }

async function send(what: string, body: object): Promise<boolean> {
  let ok = false, text = 'Something went wrong'
  try {
    const r = await fetch(`/api/v2/${what}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-HQ': '1' }, body: JSON.stringify(body) })
    ok = r.ok
    text = (await r.json().catch(() => ({}))).text ?? text
  } catch { text = 'No connection' }
  toast(text, ok)
  return ok
}

/** Staff tab, Shane only: a push notification to everyone with the app (test to his own devices first). */
export function NotifyBox({ n }: { n: NotifyInfo }) {
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [url, setUrl] = useState('/v2/')
  const [tested, setTested] = useState(false)
  const [busy, setBusy] = useState(false)
  const msg = { title, body, url }
  const ready = title.trim() && body.trim()
  const edit = (f: (v: string) => void) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => { f(e.target.value); setTested(false) }
  return (
    <section><div className="sh"><h2>Notify everyone</h2><span className="t3 sm">Only you see this</span></div>
      <div className="card pad notifybox">
        <label className="fl"><span className="mono lblm">Title</span>
          <input value={title} onChange={edit(setTitle)} maxLength={60} placeholder="e.g. Rideout tonight 🏍️" /></label>
        <label className="fl"><span className="mono lblm">Message</span>
          <textarea value={body} onChange={edit(setBody)} maxLength={180} rows={3} placeholder="What it says under the title" />
          <span className="t3 sm cnt">{body.length}/180</span></label>
        <div className="fl"><span className="mono lblm">Tapping it opens</span>
          <div className="pmgrid k-chip">{n.pages.map(p => (
            <button type="button" key={p.url} className={url === p.url ? 'on' : ''} aria-pressed={url === p.url} onClick={() => { setUrl(p.url); setTested(false) }}>
              <span className="lab">{p.label}</span></button>))}</div></div>
        <div className="acts2">
          <button className="obtn" disabled={!ready || busy || !n.mine} onClick={async () => { setBusy(true); setTested(await send('notify-test', msg)); setBusy(false) }}>
            <Icon name="bell" size={18} />Send me a test</button>
          <button className="gbtn" disabled={!ready || busy || !tested || !n.left}
            onClick={async () => {
              if (!confirm(`Send “${title}” to ${n.devices} device${n.devices === 1 ? '' : 's'} (${n.people} ${n.people === 1 ? 'person' : 'people'})?`)) return
              setBusy(true)
              if (await send('notify-all', msg)) { setTitle(''); setBody(''); setTested(false); dispatchEvent(new Event('hq:reload')) }
              setBusy(false)
            }}><Icon name="send" size={18} />Send to everyone</button>
        </div>
        <div className="t3 sm">{!n.mine ? 'Turn notifications on (Me tab) to send yourself a test first. '
          : !tested ? 'Send yourself a test first, then Send to everyone unlocks. ' : ''}
          Reaches {n.devices} device{n.devices === 1 ? '' : 's'} · {n.left} of 3 sends left today · logged in the Mod log.</div>
      </div>
    </section>
  )
}
