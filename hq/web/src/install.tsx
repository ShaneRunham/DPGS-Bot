import { useEffect, useState } from 'react'

type Prompt = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> }
let saved: Prompt | null = null
addEventListener('beforeinstallprompt', e => { e.preventDefault(); saved = e as Prompt; dispatchEvent(new Event('hq:installable')) })

const KEY = 'hqv2:install-later'
export const installable = () => !!saved
export async function promptInstall() { if (!saved) return false; await saved.prompt(); const r = await saved.userChoice; saved = null; return r.outcome === 'accepted' }
export const standalone = () => matchMedia('(display-mode: standalone)').matches || (navigator as Navigator & { standalone?: boolean }).standalone === true
export const ios = () => /iphone|ipad|ipod/i.test(navigator.userAgent)

/** "Get the DPGS HQ app" on Home: Install (Android/PC, the browser's own prompt) or the Add to Home Screen steps (iPhone).
 *  Hidden once installed, or for a week after Not now. */
export function InstallCard() {
  const [can, setCan] = useState(!!saved)
  const [later, setLater] = useState(() => Date.now() < +(localStorage.getItem(KEY) ?? 0))
  useEffect(() => {
    const on = () => setCan(true)
    addEventListener('hq:installable', on)
    return () => removeEventListener('hq:installable', on)
  }, [])
  if (standalone() || later || (!can && !ios())) return null
  const notNow = () => { localStorage.setItem(KEY, String(Date.now() + 7 * 86400e3)); setLater(true) }
  const install = async () => { if (!saved) return; await saved.prompt(); await saved.userChoice; saved = null; setCan(false) }
  return (
    <div className="card installc rise">
      <img src="/static/icon-192.png" alt="" />
      <div style={{ flex: 1, minWidth: 0 }}><div className="nm">Get the DPGS HQ app</div>
        <div className="t2 sm">{ios() && !can ? 'Tap Share, then Add to Home Screen.' : 'Opens straight from your home screen.'}</div></div>
      <div className="col"><button className="later" onClick={notNow}>Not now</button>
        {can && <button className="btn sm" onClick={install}>Install</button>}</div>
    </div>
  )
}
