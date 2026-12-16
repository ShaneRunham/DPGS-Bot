import { useEffect, useRef, useState, useSyncExternalStore } from 'react'

export type Person = { id: string; name: string; av: string; chip: [string, string | null]; level: number; on?: 'online' | 'idle' | 'dnd' }
export type Me = Person & { staff: boolean; hasPlate?: boolean }

const KEY = (what: string) => `hqv2:${what}`

/** Can the app reach HQ? False after a request fails (offline, or the bot restarting: 5xx) until one works again. */
let reachable = true
const subs = new Set<() => void>()
const setReachable = (v: boolean) => { if (v !== reachable) { reachable = v; subs.forEach(f => f()) } }
export const useReachable = () => useSyncExternalStore(f => { subs.add(f); return () => subs.delete(f) }, () => reachable)

/** GET /api/v2/<what>. Shows the last copy saved on this device straight away (no loading screen), then the fresh
 *  one; refetches every `every` seconds while the page is visible (0 = once). */
export function useApi<T>(what: string, every = 0): T | null {
  const [data, setData] = useState<T | null>(() => {
    try { return JSON.parse(localStorage.getItem(KEY(what)) ?? 'null') } catch { return null }
  })
  useEffect(() => {
    let alive = true, retry = 0
    const load = () => {
      if (document.hidden) return
      clearTimeout(retry)
      const failed = () => { setReachable(false); if (alive) retry = setTimeout(load, 5000) }   // try again every 5 s
      fetch(`/api/v2/${what}`, { credentials: 'same-origin' })
        .then(r => { if (r.status >= 500) { failed(); return null } setReachable(true); return r.ok ? r.json() : null })
        .then(d => {
          if (!alive || !d) return
          setData(d)
          try { localStorage.setItem(KEY(what), JSON.stringify(d)) } catch { /* storage full: fine */ }
        })
        .catch(failed)
    }
    load()
    const t = every ? setInterval(load, every * 1000) : 0
    document.addEventListener('visibilitychange', load)
    addEventListener('hq:reload', load)
    return () => { alive = false; clearInterval(t); clearTimeout(retry); document.removeEventListener('visibilitychange', load); removeEventListener('hq:reload', load) }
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

/** A staff action: POST /api/<action> (today's endpoints, same checks and #staff-log lines). Confirms first if asked,
 *  shows the answer as a toast, then reloads the page's data. */
export async function act(action: string, body: object, confirmText?: string): Promise<boolean> {
  if (confirmText && !confirm(confirmText)) return false
  let ok = false, text = 'Something went wrong'
  try {
    const r = await fetch(`/api/${action}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-HQ': '1' }, body: JSON.stringify(body) })
    ok = r.ok
    text = (await r.json().catch(() => ({}))).text ?? text
  } catch { text = 'No connection' }
  toast(text, ok)
  dispatchEvent(new Event('hq:reload'))
  return ok
}

export function toast(text: string, ok = true) {
  const t = document.createElement('div')
  t.className = `toast2${ok ? '' : ' bad'}`
  t.textContent = text
  document.body.append(t)
  setTimeout(() => t.classList.add('out'), 2600)
  setTimeout(() => t.remove(), 3000)
}
