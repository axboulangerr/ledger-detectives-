const score3 = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 3, maximumFractionDigits: 3 })
const int = new Intl.NumberFormat('fr-FR')
const pct = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 1 })
const dateFmt = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
const longDate = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })

export const fmtScore = (v) => (v == null || Number.isNaN(v) ? '—' : score3.format(v))
export const fmtInt = (v) => (v == null ? '—' : int.format(v))
export const fmtPct = (v) => (v == null ? '—' : pct.format(v))
export const fmtWhen = (iso) => (iso ? dateFmt.format(new Date(iso)) : '—')
export const fmtDocDate = (iso) => {
  if (!iso) return '—'
  const d = new Date(`${iso}T12:00:00`)
  return Number.isNaN(d.getTime()) ? iso : longDate.format(d)
}

// Convention comptable : un écart négatif s'écrit entre parenthèses.
export function fmtDelta(v) {
  if (v == null || Number.isNaN(v)) return { text: '—', negative: false }
  if (Math.abs(v) < 0.0005) return { text: '0,000', negative: false }
  return v < 0 ? { text: `(${score3.format(-v)})`, negative: true } : { text: `+${score3.format(v)}`, negative: false }
}

export const nameOf = (name) => String(name || '').replace(/n° /g, 'n°\u00a0')

export const plural = (n, one, many) => `${fmtInt(n)} ${n > 1 ? many : one}`
