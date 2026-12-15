import { useState } from 'react'
import { useApi, type Person } from '../api'
import { Av, Icon, Link } from '../ui'

type Section = { title: string; rules: { title: string; text: string }[]; ladder: string[]; note: string; foot: string }
type RulesData = { sections: Section[]; staff: { role: string; people: Person[] }[] }

const LABEL = ['Server rules', 'On rideouts']
const ROLE_COLOR: Record<string, string> = { Founder: '#ef4444', Owner: '#22d3ee', 'Co-Owner': '#f5c542', 'Higher Ups': '#a3e635', Staff: '#a855f7' }

export default function Rules() {
  const d = useApi<RulesData>('rules', 600)
  const [tab, setTab] = useState(new URLSearchParams(location.search).get('ride') ? 1 : 0)
  if (!d) return <div className="phead"><h1>&nbsp;</h1></div>
  return (
    <>
      <div className="phead rise">
        <h1>The <em>rules.</em></h1>
        <p>Straight from #rules. Stuck on something? The people to ask are at the bottom.</p>
      </div>
      <main>
        {d.sections.length > 1 && <div className="seg2 rise" style={{ '--n': 1 } as React.CSSProperties}>
          <span className="knob" style={{ transform: `translateX(${tab * 100}%)` }} />
          {d.sections.slice(0, 2).map((_, i) => <button key={i} className={tab === i ? 'on' : ''} onClick={() => setTab(i)}>{LABEL[i]}</button>)}
        </div>}
        {d.sections.filter((_, i) => i === tab).map(s => (
          <div key={tab} className="card rulecard enter">
              <div className="rhead">{s.title}</div>
              <ol>{s.rules.map((r, j) => (
                <li key={j}><span className="num mono">{String(j + 1).padStart(2, '0')}</span>
                  <div><div className="nm">{r.title}</div>{r.text && <div className="t2 sm">{r.text}</div>}</div></li>))}</ol>
              {s.ladder.length > 0 && <div className="ladder">
                <div className="mono lblm">If you break them</div>
                <div className="steps">{s.ladder.map((x, j) => <span key={j} className="stepw"><span className="step">{x}</span>{j < s.ladder.length - 1 && <Icon name="chev" size={14} />}</span>)}</div>
                {s.note && <div className="t3 sm">{s.note}</div>}
              </div>}
              {s.foot && <div className="foot mono">{s.foot}</div>}
          </div>))}
        {!d.sections.length && <div className="card empty"><div className="iconbox"><Icon name="shield" /></div>
          <div><div className="nm">Couldn't load the rules</div><div className="t2 sm" style={{ marginTop: 2 }}>They're always in #rules on Discord.</div></div></div>}

        <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h2>Who to ask</h2></div>
          <div className="card list ranklist asklist">
            {([['users', 'Want a tryout?', 'Hop in Main VC and ask any staff.'],
               ['shield', 'Problem with someone?', "Take it to staff, not the chat. DM one of them below."],
               ['key', 'Think a call was unfair?', 'Message a Higher Up.']] as const).map(([ic, q, a]) => (
              <div key={q} className="row crow"><div className="iconbox"><Icon name={ic} /></div><div><div className="nm">{q}</div><div className="t2 sm">{a}</div></div></div>))}
          </div>
          <div className="card cgrid staffgrid">{d.staff.flatMap(g => g.people.map(p => (
            <Link key={p.id} className="cface" to={`/v2/u/${p.id}`}>
              <span className="ring2" style={{ '--c': ROLE_COLOR[g.role] ?? '#52525b' } as React.CSSProperties}><Av p={p} size={52} /></span>
              <span className="n">{p.name}</span><span className="l mono" style={{ color: ROLE_COLOR[g.role] }}>{g.role}</span>
            </Link>)))}</div>
        </section>
      </main>
    </>
  )
}
