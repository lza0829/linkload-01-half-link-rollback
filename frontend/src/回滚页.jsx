import React from 'react'

function 徽章({ 色, 字 }) {
  return <span className={`pill ${色 || ''}`}>{字}</span>
}

function 证行({ c, 聚焦 }) {
  return (
    <li className={`证${聚焦 ? ' focus' : ''}`}>
      <span className="证号">{c.证号}</span>
      <span className="符">{c.符号}</span>
      <span className="代">世代 {c.砍半世代}</span>
      <span className="并">{c.归并号 || '—'}</span>
      <span className="态">{c.态}</span>
    </li>
  )
}

export default function 回滚页({ 眉, 核, 证, 自检, 事, act }) {
  const 根 = 自检?.链装中 || 核?.半截根 || 眉?.半截根 || ''
  const 聚焦件 = 根.includes('/') ? 根.split('/')[0] : 根
  const 悬 = 自检?.悬笺?.length ?? 核?.悬笺?.length ?? 0
  const 残 = 自检?.残 ?? Boolean(核?.无证定符?.length || 悬)

  return (
    <>
      <div className="row">
        <div className="row-label">链眉栏</div>
        <div className={`banner-txt ${眉?.色 || ''}`}>
          <徽章 色={眉?.色} 字={眉?.链眉态 || '—'} />
          <span>{眉?.可并 ? '可并' : '不可并（无证不得画绿）'}</span>
          <span>半截根 {眉?.半截根 || 根 || '—'}</span>
          <span>无证定符 {眉?.无证定符数 ?? 自检?.无证定符?.length ?? 0}</span>
          <span>悬笺 {眉?.悬笺数 ?? 悬}</span>
          <span>残 {残 ? '有' : '无'}</span>
        </div>
      </div>

      <div className="acts">
        <button className="act" onClick={() => act('/api/链面清匣')}>链面清匣</button>
        <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'half_link_ok.o' })}>
          纳入 half_link_ok
        </button>
        <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'half_link_torn.o' })}>
          纳入 half_link_torn
        </button>
        <button className="act" onClick={() => act('/api/归并符号')}>归并符号</button>
        <button className="act warn" onClick={() => act('/api/归并写中断')}>归并写中断</button>
        <button className="act danger" onClick={() => act('/api/回滚半截链装')}>回滚半截链装</button>
        <button className="act" onClick={() => act('/api/半写清残')}>半写清残</button>
      </div>

      <div className="grid2">
        <section className="box">
          <h3>砍半证</h3>
          {证?.证?.length ? (
            <ul className="证单">
              {证.证.map((c) => <证行 key={c.证号} c={c} 聚焦={c.件号 === 聚焦件} />)}
            </ul>
          ) : <p className="empty">尚无砍半证。画“可并”前须先有证。</p>}
        </section>

        <section className="box">
          <h3>链核位（件号·证·符定·笺态同屏）</h3>
          {核?.列?.length ? (
            <table>
              <thead>
                <tr>
                  <th>件号</th><th>砍半证</th><th>砍半世代</th><th>符定</th><th>笺态</th>
                </tr>
              </thead>
              <tbody>
                {核.列.map((r) => (
                  <tr key={r.件号}>
                    <td>{r.件号}<span className="dim"> · {r.件名}</span></td>
                    <td className={r.砍半证有无 === '有' ? 'good' : 'bad'}>{r.砍半证有无}</td>
                    <td>{r.砍半世代}</td>
                    <td>{r.符定}</td>
                    <td className={r.笺态 === '待' ? 'bad' : r.笺态 === '写' ? 'good' : ''}>{r.笺态}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="empty">尚无件。</p>}
        </section>
      </div>

      <div className="grid2">
        <section className="box">
          <h3>无证定符（符号簿当家）</h3>
          {核?.无证定符?.length ? (
            <ul className="残单">
              {核.无证定符.map((x) => (
                <li key={x.符号}><b>{x.符号}</b><span>{x.件号}</span><span>世代 {x.砍半世代}</span></li>
              ))}
            </ul>
          ) : <p className="empty good">无无证定符。</p>}
        </section>

        <section className="box">
          <h3>悬笺（重定位笺未写侧，旁听）</h3>
          <p className="empty">悬笺 {悬} 条；未写侧不杀，水位可回翻。</p>
        </section>
      </div>

      <section className="box">
        <h3>半截事件（中断留档 / 回滚留档）</h3>
        {事?.length ? (
          <ul className="事单">
            {事.map((e) => (
              <li key={e.事件号} className={e.态 === '半截' ? 'bad' : 'good'}>
                <span className="证号">{e.事件号}</span>
                <span>{e.态}</span>
                <span>件 {e.件号 || '—'}</span>
                <span>并 {e.归并号 || '—'}</span>
                <span>世代 {e.砍半世代}</span>
                <span>符 {e.符号数}</span>
                <span className="dim">{e.决断文}</span>
              </li>
            ))}
          </ul>
        ) : <p className="empty">尚无半截事件。</p>}
      </section>

      <div className="acts">
        <button className="act" onClick={() => act('/api/写重定位')}>写重定位</button>
        <button className="act" onClick={() => act('/api/落盘映像')}>落盘映像</button>
        <button className="act" onClick={() => act('/api/断点自检')}>断点自检</button>
      </div>
    </>
  )
}
