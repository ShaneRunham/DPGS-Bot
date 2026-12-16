import { useState } from 'react'
import { act, useApi, useCountUp, type Person } from '../api'
import { Av, Chip, Icon, Link } from '../ui'
import { NotifyBox, type NotifyInfo } from '../notify'

type Quiet = Person & { days: number | null; nudged: boolean }
type Inbox = { who: Person | null; uid: string; when: string; text: string; done: string | null }
type StaffData = { count: number; max: number; tryouts: Person[]; quiet: Quiet[]; never: number; since: string | null
  watch: { label: string; color: string; text: string; canAct: boolean }; inbox: Inbox[]; notify: NotifyInfo | null
  app?: { opened: number; crew: number; missing: Person[] } }

export default function Staff() {
  const d = useApi<StaffData>('staff', 30)
  const [allQuiet, setAllQuiet] = useState(false)
  const count = useCountUp(d?.count ?? 0, 600)
  if (!d) return <div className="phead"><h1>&nbsp;</h1></div>
  return (
    <>
      <div className="phead rise">
        <span className="pillx mono"><span className="dot" /><b>{d.tryouts.length}</b>{d.tryouts.length === 1 ? 'tryout' : 'tryouts'} waiting</span>
        <h1>Staff <em>room.</em></h1>
        <p>Only staff see this tab. Every change is logged in #staff-log.</p>
      </div>
      <main>
        <div className="card pad crewcount rise" style={{ '--n': 1 } as React.CSSProperties}>
          <div className="row"><div><div className="mono lblm">In-game crew</div>
            <div className="big">{count}<span>/ {d.max}</span></div></div>
            <div className="r row" style={{ gap: 8 }}>
              <button className="round" aria-label="One fewer in the in-game crew" onClick={() => act('count', { delta: -1 })}>−</button>
              <button className="round" aria-label="One more in the in-game crew" onClick={() => act('count', { delta: 1 })}>+</button></div></div>
          <div className="bar grow"><i style={{ width: `${Math.min(100, 100 * d.count / d.max)}%` }} /></div>
          <div className="t3 sm">{Math.max(0, d.max - d.count)} spots left · goes up by itself when someone passes a tryout</div>
        </div>

        <section className="rise" style={{ '--n': 2 } as React.CSSProperties}><div className="sh"><h2>Tryouts to do</h2></div>
          {d.tryouts.length ? <div className="card list ranklist">{d.tryouts.map(p => (
            <Link key={p.id} className="row crow" to={`/v2/u/${p.id}`}><Av p={p} size={36} /><div className="nm ell" style={{ flex: 1 }}>{p.name}</div><span className="ibtn">Set rank</span></Link>))}</div>
            : <div className="card slim"><Icon name="users" size={18} /><span>Nobody waiting. New members show up here when they verify.</span></div>}
        </section>

        <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h2>Night watch</h2>
          <span className="live" style={{ color: d.watch.color }}><i style={{ background: d.watch.color }} />{d.watch.label}</span></div>
          <div className="card list ranklist inbox2">
            <div className="row crow"><div className="iconbox"><Icon name="moon" /></div><div className="t2 sm" style={{ flex: 1 }}>{d.watch.text} Alerts go to Shane's DMs and show here.</div></div>
            {d.inbox.map((it, i) => (
              <div key={i} className="row crow" style={{ alignItems: 'flex-start' }}>
                {it.who ? <Av p={it.who} size={32} /> : <div className="iconbox" style={{ width: 32, height: 32 }}><Icon name="moon" size={16} /></div>}
                <div style={{ flex: 1, minWidth: 0 }}><div className="t3 mono" style={{ fontSize: 11 }}>{it.when}</div>
                  <div className="txt">{it.text}</div>
                  {it.done ? <div className="acts"><span className="chip" style={{ '--c': '#34d399' } as React.CSSProperties}><i />{it.done}</span></div>
                    : it.uid && d.watch.canAct && <div className="acts">{([['ban', 'Ban'], ['kick', 'Kick'], ['mute', 'Time out 1 day'], ['off', 'Let off']] as const).map(([k, l]) => (
                      <button key={k} className="ibtn" onClick={() => act('watch', { uid: it.uid, do: k }, `${l}: ${it.who?.name ?? 'them'}?`)}>{l}</button>))}</div>}
                </div>
              </div>))}
            {!d.inbox.length && <div className="row crow t3 sm">Nothing flagged yet. Alerts from the watch and /report land here.</div>}
          </div>
        </section>

        <Link to="/v2/staff/log" className="card empty rise" ><div className="iconbox"><Icon name="shield" /></div>
          <div style={{ flex: 1, minWidth: 0 }}><div className="nm">Mod log</div><div className="t2 sm" style={{ marginTop: 2 }}>Staff actions, deleted messages, leaves · searchable</div></div><Icon name="chev" /></Link>

        {d.notify && <div className="rise" style={{ '--n': 4 } as React.CSSProperties}><NotifyBox n={d.notify} /></div>}

        {d.app && d.app.crew > 0 && (
          <section className="rise" style={{ '--n': 4 } as React.CSSProperties}><div className="sh"><h2>Using the app</h2></div>
            <div className="card appusers">
              <div className="row" style={{ alignItems: 'baseline', gap: 8 }}><b className="big">{d.app.opened}</b><span className="t2">of {d.app.crew} crew have opened it</span></div>
              <div className="bar"><i style={{ width: `${100 * d.app.opened / d.app.crew}%` }} /></div>
              {d.app.missing.length > 0 ? <>
                <div className="t3 sm">Not yet{d.app.missing.length > 12 ? `, ${d.app.missing.length} riders (most XP first)` : ''}</div>
                <div className="faces2">{d.app.missing.slice(0, 12).map(m => <Link key={m.id} to={`/v2/u/${m.id}`} label={m.name}><Av p={m} size={34} /></Link>)}
                  {d.app.missing.length > 12 && <span className="more mono">+{d.app.missing.length - 12}</span>}</div>
              </> : <div className="t2 sm">The whole crew is on it 🔥</div>}
            </div>
          </section>
        )}

        <section className="rise" style={{ '--n': 4 } as React.CSSProperties}><div className="sh"><h2>Quiet · {d.quiet.length}</h2></div>
          <div className="t2 sm" style={{ padding: '0 4px' }}>{d.never && d.since ? `${d.never} not seen since tracking began on ${d.since}. ` : ''}Nudge sends a friendly DM (once a week each).</div>
          <div className="card list ranklist">{d.quiet.length ? d.quiet.slice(0, allQuiet ? undefined : 5).map(m => (
            <div key={m.id} className="row crow">
              <Link to={`/v2/u/${m.id}`} className="row" ><Av p={m} size={36} /><div style={{ minWidth: 0 }}><div className="nm ell">{m.name}</div>
                <div className="meta"><Chip p={m} />{m.days != null && <span>{m.days} days</span>}</div></div></Link>
              {m.nudged ? <span className="t3 sm r">Nudged</span>
                : <button className="ibtn r" onClick={() => act('nudge', { uid: m.id }, `Send ${m.name} a friendly DM?`)}><Icon name="send" size={14} />Nudge</button>}
            </div>)) : <div className="row crow t2">Everyone has been around lately</div>}</div>
          {!allQuiet && d.quiet.length > 5 && <button className="morebtn" style={{ marginTop: 0 }} onClick={() => setAllQuiet(true)}>Show all {d.quiet.length}<Icon name="chev" size={16} /></button>}
        </section>
      </main>
    </>
  )
}
