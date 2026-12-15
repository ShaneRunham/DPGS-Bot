import { useEffect } from 'react'
import type { Person } from './api'
import { Av, Icon } from './ui'

export type Clip = { kind: 'video' | 'image' | 'link'; src: string; thumb: string | null; site: string | null; jump: string
  cap: string; fires: number; ago: string; t?: number; by: Person }

/** One clip. Videos and photos open in the in-app viewer (onOpen); links open the site. */
export function ClipTile({ c, onOpen, big }: { c: Clip; onOpen?: (c: Clip) => void; big?: boolean }) {
  const badge = (label: string) => <span className="badge"><Icon name="play" size={12} />{label}</span>
  const open = (e: React.MouseEvent) => { if (onOpen && c.kind !== 'link') { e.preventDefault(); onOpen(c) } }
  const media = c.kind === 'link' ? (
    <a className="media" href={c.src} target="_blank" rel="noopener" aria-label={`Watch ${c.by.name}'s clip on ${c.site ?? 'the web'}`}>
      {c.thumb ? <><img src={c.thumb} alt="" loading="lazy" />{badge(c.site ?? 'Clip')}</> : <>
        <img className="sitebg" src={c.by.av} alt="" loading="lazy" />
        <span className="site"><span className="playc"><Icon name="play" size={22} /></span><b>{c.site}</b><span className="t3 sm">Tap to watch</span></span>
      </>}
    </a>
  ) : c.kind === 'video' ? (
    <a className="media" href={c.jump} onClick={open} aria-label={`Play ${c.by.name}'s video`}><img src={c.thumb ?? ''} alt="" loading="lazy" />{badge('Video')}</a>
  ) : (
    <a className="media" href={c.src} onClick={open} aria-label={`Open ${c.by.name}'s photo`}><img src={c.thumb ?? ''} alt={c.cap} loading="lazy" /></a>
  )
  return (
    <div className={`tile${big ? ' big' : ''}`}>{media}
      <div className="by"><Av p={c.by} size={20} /><span className="nm">{c.by.name}</span>
        <span className="r t3" style={{ whiteSpace: 'nowrap' }}>{c.fires ? `🔥 ${c.fires} · ` : ''}{c.ago}</span></div>
      {c.cap && <div className="cap">{c.cap}</div>}
    </div>
  )
}

/** Full-screen viewer for a photo or video; tap outside or Back to close. */
export function Viewer({ c, onClose }: { c: Clip; onClose: () => void }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    addEventListener('keydown', k)
    return () => removeEventListener('keydown', k)
  }, [onClose])
  return (
    <div className="lightbox" onClick={onClose}>
      {c.kind === 'video'
        ? <video src={c.src} poster={c.thumb ?? undefined} controls autoPlay playsInline onClick={e => e.stopPropagation()} />
        : <img src={c.src} alt={c.cap} />}
      <span>{c.by.name}{c.cap ? ` · ${c.cap}` : ''}</span>
      <a className="obtn vjump" href={c.jump} onClick={e => e.stopPropagation()}>Open in Discord</a>
    </div>
  )
}
