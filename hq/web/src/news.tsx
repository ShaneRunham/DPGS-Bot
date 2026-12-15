import { useState } from 'react'
import type { Person } from './api'
import { Av, Icon } from './ui'

export type Post = {
  id: string; when: string; t: number; by: Person | null; html: string; img: string | null; jump: string
  poll: { q: string; answers: { text: string; votes: number; pct: number }[]; total: number; done: boolean } | null
}

/** One #announcements post. html comes from hqv2.discord_html, which escapes the post and adds only its own tags. */
export function NewsCard({ p, compact }: { p: Post; compact?: boolean }) {
  const [zoom, setZoom] = useState(false)
  const [more, setMore] = useState(false)
  const long = !compact && p.html.length > 700
  const fresh = Date.now() / 1000 - p.t < 2 * 86400
  return (
    <article className={`card newscard${compact ? ' compact' : ''}`}>
      <header>
        {p.by ? <Av p={p.by} size={28} /> : <img className="srv" src="/static/icon.png" alt="" />}
        <span className="nm ell">{p.by ? p.by.name : 'DPGS'}</span>
        <span className="t3 sm when">{fresh && <i className="new" />}{p.when}</span>
      </header>
      {p.html && <div className={`md${long && !more ? ' clamp' : ''}`} dangerouslySetInnerHTML={{ __html: p.html }} />}
      {long && <button className="readmore" onClick={() => setMore(!more)}>{more ? 'Show less' : 'Read more'}</button>}
      {p.poll && (
        <div className="poll">
          <div className="nm">{p.poll.q}</div>
          {p.poll.answers.map((a, i) => (
            <div key={i} className="pa"><span className="bar" style={{ width: `${a.pct}%` }} />
              <span className="pt">{a.text}</span><span className="pp mono">{a.pct}%</span></div>))}
          <div className="t3 sm">{p.poll.total} vote{p.poll.total === 1 ? '' : 's'}{p.poll.done ? ' · closed' : ' · vote in Discord'}</div>
        </div>
      )}
      {p.img && compact && <span className="nimg"><img src={p.img} alt="" loading="lazy" /></span>}
      {p.img && !compact && <button className="nimg" onClick={() => setZoom(!zoom)} aria-label="Show the picture bigger">
        <img src={p.img} alt="" loading="lazy" className={zoom ? 'big' : ''} /></button>}
      {!compact && <a className="njump" href={p.jump}>Open in Discord<Icon name="chev" size={14} /></a>}
    </article>
  )
}
