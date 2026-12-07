import React, { useCallback, useEffect, useState } from 'react'

import { api, 读错, 回执文案 } from './api'
import 回滚页 from './回滚页'

const PAGES = ['链眉栏', '回滚', '目标匣', '符号簿', '重定位笺', '映像本', '段映轨', '装载谱', '砍半证', '半截事件', '链核位']
const LIST_MAP = {
  目标匣: '目标匣',
  符号簿: '符号簿',
  重定位笺: '重定位笺',
  映像本: '映像本',
  段映轨: '段映轨',
  装载谱: '装载谱',
  砍半证: '砍半证',
  半截事件: '半截事件',
  链核位: null,
  链眉栏: null,
  回滚: null,
}

export default function App() {
  const [page, setPage] = useState('链眉栏')
  const [概, set概] = useState(null)
  const [眉, set眉] = useState(null)
  const [核, set核] = useState(null)
  const [证, set证] = useState(null)
  const [自检, set自检] = useState(null)
  const [事, set事] = useState([])
  const [rows, setRows] = useState([])
  const [msg, setMsg] = useState('')
  const [bad, setBad] = useState(false)

  const refresh = useCallback(async () => {
    const g = await api('/api/链况览')
    set概(g)
    set眉(await api('/api/链眉栏'))
    if (page === '链核位' || page === '回滚') {
      set核(await api('/api/链核位'))
      set自检(await api('/api/半截自检'))
      set证(await api('/api/读砍半证'))
      set事(await api('/api/半截事件'))
      setRows([])
    } else if (LIST_MAP[page]) {
      setRows(await api('/api/列表/' + LIST_MAP[page]))
      set核(null)
    } else {
      setRows([])
      set核(null)
    }
  }, [page])

  useEffect(() => {
    refresh()
      .then(() => { setBad(false) })
      .catch((e) => { setBad(true); setMsg(读错(e)) })
  }, [refresh])

  async function act(path, body) {
    setMsg('')
    setBad(false)
    try {
      const r = await api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined })
      setMsg(回执文案(path, r))
      setBad(r?.ok === false)
      await refresh()
    } catch (e) {
      setBad(true)
      setMsg(读错(e))
    }
  }

  const cols = rows[0] ? Object.keys(rows[0]) : []

  return (
    <div className="shell">
      <aside className="rail" aria-label="主链导航">
        <div className="rail-brand">
          <div className="mark">链</div>
          <div>
            <div className="brand">链装</div>
            <div className="sub">linkload</div>
          </div>
        </div>
        <nav className="rail-nav">
          {PAGES.map((p) => (
            <button key={p} className={`rail-item${page === p ? ' active' : ''}`} onClick={() => setPage(p)}>
              {p}
            </button>
          ))}
        </nav>
      </aside>

      <div className="stage">
        <header className="top">
          <h1 className="headline">链装</h1>
          <p className="tagline">
            目标入匣、符号归并、重定位写址、映像落盘；归并与砍半证同成败，残态按符号簿定行收口。
          </p>
        </header>

        <main className="main">
          <section className="panel">
            <div className="stats">
              <div className="stat"><b>{概?.件入 ?? '—'}</b><span>件入</span></div>
              <div className="stat"><b>{概?.符定 ?? '—'}</b><span>符定</span></div>
              <div className={`stat${概?.无证定符 ? ' bad' : ''}`}>
                <b>{概?.无证定符 ?? '—'}</b><span>无证定符</span>
              </div>
              <div className="stat"><b>{概?.笺写 ?? '—'}</b><span>笺写</span></div>
              <div className="stat"><b>{概?.像落 ?? '—'}</b><span>像落</span></div>
              <div className="stat"><b>{概?.砍链世代 ?? '—'}</b><span>砍链世代</span></div>
            </div>
          </section>

          <section className="panel">
            <h2>{page}</h2>
            <div className="actions">
              <button className="act" onClick={() => act('/api/链面清匣')}>链面清匣</button>
              <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'boot.o' })}>纳入目标件</button>
              <button className="act" onClick={() => act('/api/归并符号')}>归并符号</button>
              <button className="act" onClick={() => act('/api/写重定位')}>写重定位</button>
              <button className="act" onClick={() => act('/api/落盘映像')}>落盘映像</button>
              <button className="act" onClick={() => act('/api/钉段映轨')}>钉段映轨</button>
              <button className="act" onClick={() => act('/api/抽装载谱')}>抽装载谱</button>
              <button className="act warn" onClick={() => act('/api/打半截链票')}>打半截链票</button>
            </div>
            {msg ? <div className={`msg${bad ? ' bad' : ' ok'}`}>{msg}</div> : null}

            {page === '回滚' ? (
              <回滚页 眉={眉} 核={核} 证={证} 自检={自检} 事={事} act={act} />
            ) : null}

            {page === '链核位' && 核 ? (
              <div className="核格">
                <div className="cell">核对位 <strong>{核.核对位}</strong></div>
                <div className="cell">件入 <strong>{核.件入}</strong></div>
                <div className="cell">符定 <strong>{核.符定}</strong></div>
                <div className="cell">笺待 <strong>{核.笺待}</strong></div>
                <div className="cell">像落 <strong>{核.像落}</strong></div>
                <div className="cell">半截脏 <strong>{核.半截脏 ? '是' : '否'}</strong></div>
                <div className="cell">砍链世代 <strong>{核.砍链世代}</strong></div>
              </div>
            ) : null}

            {page === '链眉栏' ? (
              <p className="empty">
                从纳入目标件开始，再归并符号（自动立砍半证）、写重定位、落盘映像；链核位看同票是否齐。
                归并中断后去“回滚”页读残并回滚。
              </p>
            ) : null}

            {LIST_MAP[page] ? (
              rows.length ? (
                <table>
                  <thead>
                    <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>{cols.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              ) : <p className="empty">尚无行。</p>
            ) : null}
          </section>
        </main>
      </div>
    </div>
  )
}
