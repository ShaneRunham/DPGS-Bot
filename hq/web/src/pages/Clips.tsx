import { useState } from 'react'
import { useApi } from '../api'
import { ClipTile, Viewer, type Clip } from '../clips'
import { Icon } from '../ui'

type ClipsData = { clips: Clip[]; post: string | null }
const KINDS = [['', 'All'], ['video', 'Videos'], ['image', 'Photos'], ['link', 'Links']] as const

export default function Clips() {
  const [f, setF] = useState(new URLSearchParams(location.search).get('f') ?? '')
  const [n, setN] = useState(8)
  const [open, setOpen] = useState<Clip | null>(null)
  const d = useApi<ClipsData>('clips', 120)
  const pick = (k: string) => { setF(k); setN(8); history.replaceState(null, '', k ? `/v2/clips?f=${k}` : '/v2/clips') }
  const all = d?.clips ?? []
  const items = all.filter(c => !f || c.kind === f)
  const day = Date.now() / 1000 - 86400
  const today = all.filter(c => (c.t ?? 0) > day).length
  // the top clip: most 🔥 in the latest posts (only on All, and only if it has any)
  const top = !f ? [...items].sort((a, b) => b.fires - a.fires)[0] : undefined
  const featured = top && top.fires > 0 ? top : undefined
  const rest = items.filter(c => c !== featured)
  const i = Math.max(0, KINDS.findIndex(([k]) => k === f))

  return (
    <>
      <div className="phead rise">
        <span className="pillx mono"><span className="dot" /><b>{d ? today : '–'}</b>posted today</span>
        <h1>The <em>clips.</em></h1>
        <p>The latest from #media. Posting earns XP.</p>
      </div>
      <main>
        <div className="seg4 rise" style={{ '--n': 1 } as React.CSSProperties}>
          <span className="knob" style={{ transform: `translateX(${i * 100}%)` }} />
          {KINDS.map(([k, l]) => <button key={k} className={k === f ? 'on' : ''} onClick={() => pick(k)}>{l}</button>)}
        </div>
        {featured && (
          <section className="rise" style={{ '--n': 2 } as React.CSSProperties}><div className="sh"><h2>Top clip</h2></div>
            <ClipTile c={featured} onOpen={setOpen} big /></section>
        )}
        {d && (rest.length ? (
          <div className="clips rise" style={{ '--n': 3 } as React.CSSProperties}>{rest.slice(0, n).map(c => <ClipTile key={c.jump} c={c} onOpen={setOpen} />)}</div>
        ) : !featured && (
          <div className="card empty"><div className="iconbox"><Icon name="film" /></div><div><div className="nm">No clips yet</div>
            <div className="t2 sm" style={{ marginTop: 2 }}>{f ? 'Nothing like that in the latest posts.' : 'Photos, videos and clip links posted in #media show up here.'}</div></div></div>
        ))}
        {rest.length > n && <button className="morebtn" onClick={() => setN(n + 8)}>Show more<Icon name="chev" size={16} /></button>}
        {d?.post && <a className="gbtn" href={d.post}><Icon name="film" size={18} />Post yours in #media</a>}
      </main>
      {open && <Viewer c={open} onClose={() => setOpen(null)} />}
    </>
  )
}
