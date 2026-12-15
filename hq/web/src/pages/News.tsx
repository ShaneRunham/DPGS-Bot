import { useState } from 'react'
import { useApi } from '../api'
import { Icon } from '../ui'
import { NewsCard, type Post } from '../news'

export default function News() {
  const d = useApi<{ posts: Post[] }>('news', 120)
  const [n, setN] = useState(5)
  return (
    <>
      <div className="phead rise">
        <h1>The <em>news.</em></h1>
        <p>The latest from #announcements.</p>
      </div>
      <main>
        {d?.posts.slice(0, n).map((p, i) => <div key={p.id} className="rise" style={{ '--n': Math.min(i + 1, 6) } as React.CSSProperties}><NewsCard p={p} /></div>)}
        {d && d.posts.length > n && <button className="obtn" onClick={() => setN(n + 5)}>Show more<Icon name="chev" size={16} /></button>}
        {d && !d.posts.length && <div className="card pad t2">Nothing posted yet.</div>}
      </main>
    </>
  )
}
