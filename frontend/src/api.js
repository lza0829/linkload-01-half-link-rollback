export async function api(path, opts) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export function 读错(err) {
  let raw = err?.message || String(err || '')
  if (raw.startsWith('Error: ')) raw = raw.slice(7)
  try {
    const j = JSON.parse(raw)
    const d = j.detail
    if (typeof d === 'string') {
      if (d === 'Not Found') return '接口不存在或路径写错了'
      return d
    }
    if (Array.isArray(d) && d[0]?.msg) return d.map((x) => x.msg).join('；')
    if (j.错码) return String(j.错码)
  } catch (_) { /* 非 JSON */ }
  if (/not found/i.test(raw)) return '接口不存在或路径写错了'
  return raw || '请求失败'
}

export function 回执文案(path, r) {
  if (!r || typeof r !== 'object') return String(r)
  if (r.ok === false) return `未成：${r.错码 || '未知原因'}`
  if (path.includes('链面清匣')) return '链面已清匣。目标与映像归空，砍半证一并撤。'
  if (path.includes('纳入目标件')) return `目标件 ${r.件名 || ''} 已入（${r.件号 || ''}）。`
  if (path.includes('归并写中断')) return `归并中被掐断（${r.件号 || ''}/${r.归并号 || ''}）。${r.残项 ? '残项：' + r.残项 : ''}`
  if (path.includes('归并符号')) return `归并 ${r.归并数 ?? 0} 个符号，砍半世代 ${r.砍半世代 ?? '—'}。`
  if (path.includes('回滚半截链装')) return `回滚成，砍链世代 ${r.砍链世代 ?? '—'}，清残 ${r.清残数 ?? 0}。`
  if (path.includes('半写清残')) return `半写已清残 ${r.清残数 ?? 0}，待笺余 ${r.待笺余 ?? 0}。`
  if (path.includes('写重定位')) return `重定位笺 ${r.笺号 || ''} 已写 → ${r.址值 || '—'}`
  if (path.includes('落盘映像')) return `映像 ${r.像号 || ''} 已落，入口 ${r.入口址 || '—'}`
  if (path.includes('钉段映轨')) return `段映轨 ${r.轨号 || ''} 已钉。`
  if (path.includes('抽装载谱')) return `装载谱 ${r.谱号 || ''} 已抽。`
  if (path.includes('打半截链票')) return '已打半截链票，链核位会未齐。'
  if (path.includes('维护冻链')) return r.维护锁 === '1' ? `维护冻链已开（${r.维护主 || ''}）。` : '维护冻链已解。'
  return '操作完成。'
}

export const 表列 = ['目标匣', '符号簿', '重定位笺', '映像本', '段映轨', '装载谱', '砍半证', '半截事件']
