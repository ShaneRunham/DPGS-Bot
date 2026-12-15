import { useEffect, useState } from 'react'

export type Person = { id: string; name: string; av: string; chip: [string, string | null]; level: number }
export type Me = Person & { staff: boolean }

/** GET /api/v2/<what>; refetches every `every` seconds while the page is visible (0 = once). */
export function useApi<T>(what: string, every = 0): T | null {
  const [data, setData] = useState<T | null>(null)
  useEffect(() => {
    let alive = true
    const load = () => {
      if (document.hidden) return
      fetch(`/api/v2/${what}`, { credentials: 'same-origin' })
        .then(r => (r.ok ? r.json() : null))
        .then(d => { if (alive && d) setData(d) })
        .catch(() => {})
    }
    load()
    const t = every ? setInterval(load, every * 1000) : 0
    document.addEventListener('visibilitychange', load)
    return () => { alive = false; clearInterval(t); document.removeEventListener('visibilitychange', load) }
  }, [what, every])
  return data
}
