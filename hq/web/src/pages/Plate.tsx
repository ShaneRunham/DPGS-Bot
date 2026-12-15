import { useEffect, useRef, useState } from 'react'
import { toast, useApi } from '../api'
import { go, Icon, Link } from '../ui'

type Item = { k: string; label: string; desc: string }
type Group = { key: string; title: string; cur: string; curLabel: string; note: string; sections: { name: string; items: Item[] }[] }
type PlateData = {
  state: 'closed' | 'unearned' | 'impounded' | 'ok'; until?: string
  have?: boolean; text?: string; img?: string | null; nextText?: string | null; groups?: Group[]
}

const picksOf = (gs: Group[]) => Object.fromEntries(gs.map(g => [g.key, g.cur]))
const post = (action: string, body: object, signal?: AbortSignal) =>
  fetch(`/api/m/${action}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-HQ': '1' }, body: JSON.stringify(body), signal })
    .then(r => r.json()).catch(e => (e?.name === 'AbortError' ? null : { error: 'No connection' }))

function Shut({ icon, title, text }: { icon: string; title: string; text: string }) {
  return (
    <>
      <div className="phead rise"><h1>Your <em>plate.</em></h1></div>
      <main><div className="card empty rise"><div className="iconbox">{icon}</div>
        <div><div className="nm">{title}</div><div className="t2 sm" style={{ marginTop: 2 }}>{text}</div></div></div>
        <Link className="obtn" to="/v2/me"><Icon name="back" size={18} />Back to Me</Link></main>
    </>
  )
}

export default function Plate() {
  const d = useApi<PlateData>('plate')
  const [text, setText] = useState('')
  const [groups, setGroups] = useState<Group[]>([])
  const [picks, setPicks] = useState<Record<string, string>>({})
  const [img, setImg] = useState<string | null>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [open, setOpen] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const start = useRef<string | null>(null)
  const touched = useRef(false)
  const timer = useRef(0)
  const ctl = useRef<AbortController | null>(null)

  // fill the form from the server (the saved copy first, then the fresh one), unless they've started changing it
  useEffect(() => {
    if (!d || d.state !== 'ok' || touched.current) return
    const p = picksOf(d.groups!)
    setText(d.text ?? ''); setGroups(d.groups!); setPicks(p); setImg(d.img ?? null)
    start.current = JSON.stringify({ text: d.text ?? '', ...p })
    if (!d.img) preview(d.text || 'DPGS', p)
  }, [d])   // eslint-disable-line react-hooks/exhaustive-deps

  async function preview(t: string, p: Record<string, string>) {
    ctl.current?.abort()
    const c = ctl.current = new AbortController()
    setBusy(true)
    const j = await post('plate-preview', { text: t, ...p }, c.signal)
    if (!j || c !== ctl.current) return
    setBusy(false)
    setErr(j.error || '')
    if (j.img) setImg(j.img)
    if (j.groups) { setGroups(j.groups); setPicks(picksOf(j.groups)) }   // a new design can change which letters fit it
  }
  const later = (t: string, p: Record<string, string>, ms: number) => {
    touched.current = true
    clearTimeout(timer.current)
    timer.current = setTimeout(() => preview(t, p), ms)
  }

  if (!d) return <div className="phead"><h1>&nbsp;</h1></div>
  if (d.state === 'closed') return <Shut icon="🔒" title="Plates aren't open yet" text="Keep an eye on announcements." />
  if (d.state === 'unearned') return <Shut icon="🪪" title="Plates are earned" text="Pass your DPGS tryout to unlock yours: hop in Main VC and ask staff for a tryout." />
  if (d.state === 'impounded') return <Shut icon="🚨" title="Your plate is impounded" text={`You can change it after ${d.until}.`} />

  const dirty = JSON.stringify({ text, ...picks }) !== start.current
  const save = async () => {
    setSaving(true)
    const j = await post('plate-save', { text, ...picks })
    setSaving(false)
    if (!j || j.error) { setErr(j?.error ?? 'Something went wrong'); return }
    toast(j.text ?? 'Plate saved')
    dispatchEvent(new Event('hq:reload'))
    go('/v2/me')
  }

  return (
    <>
      <div className="phead rise">
        <span className="pillx mono pink"><span className="dot" />{d.have ? 'Changes show live' : 'One of a kind'}</span>
        <h1>{d.have ? <>Your <em>plate.</em></> : <>Make your <em>plate.</em></>}</h1>
      </div>
      <main>
        <form className="pm-top pm2" autoComplete="off" onSubmit={e => { e.preventDefault(); if (dirty && !saving) save() }}>
          <div className={`card pm-prev rise${busy ? ' busy' : ''}`} style={{ '--n': 1 } as React.CSSProperties}>
            {img ? <img src={img} alt="Your plate" /> : <div className="pm-blank" />}
            <div className="spin" />
          </div>
          <div className="field rise" style={{ '--n': 2 } as React.CSSProperties}>
            <div className="mono lblm">Plate text</div>
            <input type="text" value={text} maxLength={12} placeholder="YOUR NAME" required enterKeyHint="done"
              onChange={e => { setText(e.target.value); later(e.target.value, picks, 700) }} />
            <div className="note">{d.nextText
              ? `You can change the text once a week (next: ${d.nextText}). Everything else, any time.`
              : 'Nobody else can have the same text. You can change it once a week.'}</div>
            {err && <div className="err" role="alert">{err}</div>}
          </div>
          <div className="card accs rise" style={{ '--n': 3 } as React.CSSProperties}>
            {groups.map(g => (
              <details key={g.key} className="acc" open={open === g.key}>
                <summary onClick={e => { e.preventDefault(); setOpen(open === g.key ? null : g.key) }}>
                  <span className="nm">{g.title}</span><span className="cur">{g.curLabel}</span><Icon name="chev" size={16} />
                </summary>
                <div className="accb">
                  {g.note && <div className="note">{g.note}</div>}
                  {g.sections.map((s, i) => (
                    <div key={i}>
                      {s.name && <div className="grp">{s.name}</div>}
                      <div className="chips">{s.items.map(it => (
                        <label key={it.k} title={it.desc}>
                          <input type="radio" name={g.key} value={it.k} checked={picks[g.key] === it.k}
                            onChange={() => {
                              const p = { ...picks, [g.key]: it.k }
                              setPicks(p)
                              setGroups(gs => gs.map(x => x.key === g.key ? { ...x, cur: it.k, curLabel: it.label.replace(/ \((yours only|your role)\)$/, '') } : x))
                              later(text, p, 250)
                            }} />
                          <span>{it.label}</span>
                        </label>))}</div>
                    </div>))}
                </div>
              </details>))}
          </div>
          {(dirty || !d.have) && <button className="gbtn pm-save" type="submit" disabled={saving}>{saving ? 'Saving…' : d.have ? 'Save plate' : 'Make my plate'}</button>}
        </form>
      </main>
    </>
  )
}
