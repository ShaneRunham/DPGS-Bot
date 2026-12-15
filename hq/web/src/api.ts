import { useEffect, useRef, useState } from 'react'

export type Person = { id: string; name: string; av: string; chip: [string, string | null]; level: number }
export type Me = Person & { staff: boolean }

const KEY = (what: string) => `hqv2:${what}`

/** GET /api/v2/<what>. Shows the last copy saved on this device straight away (no loading screen), then the fresh
 *  one; refetches every `every` seconds while the page is visible (0 = once). */
export function useApi<T>(what: string, every = 0): T | null {
  const [data, setData] = useState<T | null>(() => {
    try { return JSON.parse(localStorage.getItem(KEY(what)) ?? 'null') } catch { return null }
  })
  useEffect(() => {
    let alive = true
    const load = () => {
      if (document.hidden) return
      fetch(`/api/v2/${what}`, { credentials: 'same-origin' })
        .then(r => (r.ok ? r.json() : null))
        .then(d => {
          if (!alive || !d) return
          setData(d)
          try { localStorage.setItem(KEY(what), JSON.stringify(d)) } catch { /* storage full: fine */ }
        })
        .catch(() => {})
    }
    load()
    const t = every ? setInterval(load, every * 1000) : 0
    document.addEventListener('visibilitychange', load)
    return () => { alive = false; clearInterval(t); document.removeEventListener('visibilitychange', load) }
  }, [what, every])
  return data
}

const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** A number that rolls to its new value (from 0 the first time). */
export function useCountUp(value: number, ms = 900): number {
  const [shown, setShown] = useState(still() ? value : 0)
  const from = useRef(shown)
  useEffect(() => {
    if (still()) { setShown(value); return }
    const start = performance.now(), a = from.current
    let raf = 0
    const step = (t: number) => {
      const k = Math.min(1, (t - start) / ms), e = 1 - Math.pow(1 - k, 3)
      const v = Math.round(a + (value - a) * e)
      setShown(v); from.current = v
      if (k < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [value, ms])
  return shown
}
