import type { Person } from './api'
import { Av, Chip, Icon, Link } from './ui'

export type Feed = { kind: 'level' | 'rank' | 'plate' | 'anniv'; label?: string; who: Person; ago: string; level?: number; badge?: string | null
  joined?: boolean; rank?: string | null; plate?: string; text?: string | null }

export function FeedRow({ e, own }: { e: Feed; own?: boolean }) {
  const what = e.kind === 'anniv' ? `hit ${e.label?.toLowerCase()} in the crew` : e.kind === 'level' ? 'levelled up' : e.kind === 'rank' ? (e.joined ? 'joined the crew' : `made ${e.rank}`)
    : e.text ? 'made a new plate' : 'updated their plate'
  return (
    <Link className="row frow" to={`/v2/u/${e.who.id}`}>
      <span className="fav"><Av p={e.who} size={36} /><span className={`fk k-${e.kind}`}>
        <Icon name={e.kind === 'level' ? 'trophy' : e.kind === 'rank' ? 'shield' : e.kind === 'anniv' ? 'cal' : 'pen'} size={11} /></span></span>
      <div className="ftxt"><div className="fl1">{own ? <b>{what[0].toUpperCase() + what.slice(1)}</b> : <><b>{e.who.name}</b> {what}</>}</div>
        <div className="t3 mono">{e.ago} ago{e.badge && <> · <span className="acc">{e.badge}</span></>}</div></div>
      {e.kind === 'level' && <span className="flv"><small className="mono">Lvl</small>{e.level}</span>}
      {e.kind === 'rank' && e.who.chip[1] && <Chip p={e.who} />}
      {e.kind === 'anniv' && <span className="fanniv" aria-hidden="true">🎉</span>}
      {e.kind === 'plate' && e.plate && <img className="plate" src={e.plate} alt="" loading="lazy" />}
    </Link>
  )
}
