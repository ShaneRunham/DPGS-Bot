import { useEffect, useRef, useState } from 'react'
import { toast, useApi } from '../api'
import { go, Icon, Link } from '../ui'

type Item = { k: string; label: string; desc: string }
type Group = {
  key: string; title: string; cur: string; curLabel: string; note: string; kind: 'thumb' | 'swatch' | 'chip'
  sections: { name: string; items: Item[] }[]
}
type PlateData = {
  state: 'closed' | 'unearned' | 'impounded' | 'ok'; until?: string
  have?: boolean; maxLen?: number; text?: string; img?: string | null; nextText?: string | null; groups?: Group[]
}

const picksOf = (gs: Group[]) => Object.fromEntries(gs.map(g => [g.key, g.cur]))
const post = (action: string, body: object, signal?: AbortSignal) =>
  fetch(`/api/m/${action}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-HQ': '1' }, body: JSON.stringify(body), signal })
    .then(r => r.json()).catch(e => (e?.name === 'AbortError' ? null : { error: 'No connection' }))
const tidy = (s: string) => s.replace(/ \((yours only|your role)\)$/, '')

// letter colours as dots (the plate draws the real thing; these only need to read as the right colour)
const C: Record<string, string> = {
  white: '#f4f4f5', black: '#0b0b0d', gold: '#d9b25a', red: '#e5393b', pink: '#ff2d6f', cyan: '#22d3ee', lime: '#a3e635',
  orange: '#fb923c', purple: '#a855f7', blue: '#3b82f6', teal: '#14b8a6', silver: '#a1a1aa', green: '#4ade80', aqua: '#2dd4bf', violet: '#8b5cf6',
}
const TWO: Record<string, string[]> = {
  pinkpurple: ['pink', 'purple'], goldorange: ['gold', 'orange'], cyanblue: ['cyan', 'blue'], redorange: ['red', 'orange'],
  limeteal: ['lime', 'teal'], blackred: ['black', 'red'], whitesilver: ['white', 'silver'], sunset: ['gold', 'pink', 'purple'],
}
function swatch(k: string): { bg: string; cls: string } {
  if (k === 'default') return { bg: 'conic-gradient(from 45deg, #3f3f46 0 25%, #18181b 0 50%, #3f3f46 0 75%, #18181b 0)', cls: 'own' }
  if (k === 'chrome') return { bg: 'linear-gradient(140deg, #fff 0%, #8b9099 38%, #f4f6f8 55%, #5d626b 100%)', cls: '' }
  const [kind, name] = k.includes('-') ? k.split('-') : ['', k]
  if (kind === 'two') return { bg: `linear-gradient(180deg, ${TWO[name].map(c => C[c]).join(', ')})`, cls: '' }
  return { bg: C[name] ?? '#71717a', cls: kind === 'neon' ? 'neon' : kind === 'glow' ? 'glow' : '' }
}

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

function Options({ g, cur, pick }: { g: Group; cur: string; pick: (k: string, label: string) => void }) {
  return (
    <>
      {g.sections.map((s, i) => (
        <div key={i} className="pmsec">
          {s.name && <div className="mono lblm">{s.name}</div>}
          <div className={`pmgrid k-${g.kind}`}>
            {s.items.map(it => {
              const on = cur === it.k
              const body = g.kind === 'thumb'
                ? <span className="th"><img src={`/v2/sw/${g.key}-${it.k.replace(':', '_')}.webp`} alt="" loading="lazy" decoding="async"
                    onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></span>
                : g.kind === 'swatch' ? (() => { const s = swatch(it.k); return <span className={`dot ${s.cls}`} style={{ '--sw': s.bg } as React.CSSProperties} /> })()
                : null
              return (
                <button type="button" key={it.k} className={on ? 'on' : ''} aria-pressed={on} title={it.desc} onClick={() => !on && pick(it.k, it.label)}>
                  {body}<span className="lab">{tidy(it.label)}</span>
                </button>
              )
            })}
          </div>
        </div>))}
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
  const [tab, setTab] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const start = useRef<string | null>(null)
  const touched = useRef(false)
  const timer = useRef(0)
  const ctl = useRef<AbortController | null>(null)
  const top = useRef<HTMLDivElement>(null)
  const panel = useRef<HTMLDivElement>(null)
  useEffect(() => {   // .stuck once the preview is pinned to the top: solid background only then
    const on = () => { const el = top.current; if (el) el.classList.toggle('stuck', el.getBoundingClientRect().top <= 1 && scrollY > 0) }
    on(); addEventListener('scroll', on, { passive: true })
    return () => removeEventListener('scroll', on)
  }, [])

  // fill the form from the server (the saved copy first, then the fresh one), unless they've started changing it
  useEffect(() => {
    if (!d || d.state !== 'ok' || touched.current) return
    const p = picksOf(d.groups!)
    setText(d.text ?? ''); setGroups(d.groups!); setPicks(p); setImg(d.img ?? null)
    setTab(t => t ?? (d.have ? 'style' : 'text'))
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
  const open = (k: string) => {
    setTab(k)
    // keep the new tab's options starting just under the pinned plate
    requestAnimationFrame(() => {
      const h = top.current?.getBoundingClientRect().bottom ?? 0, p = panel.current?.getBoundingClientRect().top ?? 0
      if (p < h) scrollBy({ top: p - h - 4, behavior: 'smooth' })
    })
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
  const g = groups.find(x => x.key === tab)
  const tabs = [{ key: 'text', title: 'Text', cur: text }, ...groups.map(x => ({ key: x.key, title: x.title, cur: x.curLabel }))]

  return (
    <>
      <div className="phead rise">
        <h1>{d.have ? <>Your <em>plate.</em></> : <>Make your <em>plate.</em></>}</h1>
      </div>
      <main>
        <form className="pm3" autoComplete="off" onSubmit={e => { e.preventDefault(); if (dirty && !saving) save() }}>
          <div className="pmtop" ref={top}>
            <div className={`pmprev rise${busy ? ' busy' : ''}`} style={{ '--n': 1 } as React.CSSProperties}>
              {img ? <img src={img} alt="Your plate" /> : <div className="pm-blank" />}
              <div className="spin" />
            </div>
            <div className="pmtabs rise" role="tablist" style={{ '--n': 2 } as React.CSSProperties}>
              {tabs.map(t => (
                <button type="button" role="tab" key={t.key} aria-selected={tab === t.key} className={tab === t.key ? 'on' : ''} onClick={() => open(t.key)}>
                  <span className="t">{t.title}</span><span className="c">{t.cur || '–'}</span>
                </button>))}
            </div>
          </div>
          {err && <div className="err pmerr" role="alert">{err}</div>}
          <div className="pmpanel rise" ref={panel} key={tab} style={{ '--n': 3 } as React.CSSProperties}>
            {tab === 'text' ? (
              <div className="field">
                <input type="text" value={text} maxLength={d.maxLen ?? 8} placeholder="YOUR NAME" required enterKeyHint="done" aria-label="Plate text"
                  onChange={e => { setText(e.target.value); later(e.target.value, picks, 700) }} />
                <div className="note">{d.nextText
                  ? `You can change the text once a week (next: ${d.nextText}). Everything else, any time.`
                  : `Up to ${d.maxLen ?? 8} letters, numbers or spaces. Nobody else can have the same text, and you can change it once a week.`}</div>
              </div>
            ) : g && (
              <>
                {g.note && <div className="note">{g.note}</div>}
                <Options g={g} cur={picks[g.key]} pick={(k, label) => {
                  const p = { ...picks, [g.key]: k }
                  setPicks(p)
                  setGroups(gs => gs.map(x => x.key === g.key ? { ...x, cur: k, curLabel: tidy(label) } : x))
                  later(text, p, 200)
                }} />
              </>
            )}
          </div>
          {(dirty || !d.have) && <button className="gbtn pm-save" type="submit" disabled={saving}>{saving ? 'Saving…' : d.have ? 'Save plate' : 'Make my plate'}</button>}
        </form>
      </main>
    </>
  )
}
