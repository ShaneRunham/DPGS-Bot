import { useState } from 'react'
import icons from './icons.json'
import type { Person } from './api'

export type IconName = keyof typeof icons

export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg className="i" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}
      strokeLinecap="round" strokeLinejoin="round" dangerouslySetInnerHTML={{ __html: icons[name] }} />
  )
}

export function Av({ p, size = 40 }: { p: Person; size?: number }) {
  return <img className="av" alt="" style={{ width: size, height: size }} src={p.av} />
}

export function Chip({ p }: { p: Person }) {
  const [label, c] = p.chip
  if (!c) return <span className="chip">{label}</span>
  return <span className="chip" style={{ '--c': c } as React.CSSProperties}><i />{label}</span>
}

const ORDER = ['/v2/', '/v2/clips', '/v2/ranks', '/v2/crew', '/v2/me', '/v2/staff']
const rank = (p: string) => { if (p.startsWith('/v2/u/') || p === '/v2/plates') return 3.5; if (p === '/v2/plate') return 4.5; const i = ORDER.findIndex(o => o !== '/v2/' && p.startsWith(o)); return i < 0 ? 0 : i }

/** Change page without a reload; tabs slide left or right (View Transitions where the browser has them). */
export function go(to: string) {
  const swap = () => { history.pushState(null, '', to); dispatchEvent(new PopStateEvent('popstate')); scrollTo(0, 0) }
  document.documentElement.style.setProperty('--dir', rank(to) < rank(location.pathname) ? '-1' : '1')
  const d = document as Document & { startViewTransition?: (f: () => void) => unknown }
  if (d.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) d.startViewTransition(swap)
  else swap()
}

export function Link({ to, className, children, label }: { to: string; className?: string; children: React.ReactNode; label?: string }) {
  return (
    <a href={to} className={className} aria-label={label} onClick={e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || !to.startsWith('/v2')) return
      e.preventDefault()
      if (to !== location.pathname) go(to)
    }}>{children}</a>
  )
}

/** Top 3 as a podium: 1st raised in the middle (gold), 2nd left, 3rd right. */
export function Podium({ top, me }: { top: (Person & { xp: number })[]; me?: string }) {
  return (
    <div className="podium">{[1, 0, 2].filter(i => top[i]).map(i => {
      const p = top[i]
      return (
        <Link key={p.id} to={`/v2/u/${p.id}`} className={`step s${i + 1}${p.id === me ? ' me' : ''}`}>
          <span className="pa"><Av p={p} size={i ? 48 : 64} /><span className="pn mono">{i + 1}</span></span>
          <span className="pname">{p.name}</span>{p.id === me && <span className="youtag mono">You</span>}
          <span className="pxp mono">{p.xp.toLocaleString('en-GB')} XP</span>
          <span className="block"><span className="bn">{i + 1}</span></span>
        </Link>)
    })}</div>
  )
}

/** An image that holds its space with a pink shimmer while it loads, then fades in (rider cards are drawn on request). */
export function Pic({ src, alt, className, ratio }: { src: string; alt: string; className?: string; ratio: string }) {
  const [state, setState] = useState<'wait' | 'ok' | 'bad'>('wait')
  return (
    <span className={`pic ${state} ${className ?? ''}`} style={{ aspectRatio: ratio }}>
      {state === 'bad' ? <span className="t3 sm">Couldn't load this right now.</span>
        : <img src={src} alt={alt} onLoad={() => setState('ok')} onError={() => setState('bad')} />}
    </span>
  )
}
