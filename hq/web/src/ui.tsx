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

/** In-app link: changes the page without a reload. */
export function Link({ to, className, children }: { to: string; className?: string; children: React.ReactNode }) {
  return (
    <a href={to} className={className} onClick={e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || !to.startsWith('/v2')) return
      e.preventDefault()
      history.pushState(null, '', to)
      dispatchEvent(new PopStateEvent('popstate'))
      scrollTo(0, 0)
    }}>{children}</a>
  )
}
