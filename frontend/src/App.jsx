import { useState, useEffect, useCallback } from 'react'

const API = '/api'
const TIER_COLORS = { GREEN: 'bg-green-500', AMBER: 'bg-amber-500', RED: 'bg-red-500', BLACK: 'bg-gray-900' }
const TIER_TEXT = { GREEN: 'text-green-400', AMBER: 'text-amber-400', RED: 'text-red-400', BLACK: 'text-gray-400' }

function useFetch(url, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch(url)
      setData(await res.json())
    } catch (e) { console.error(e) }
    setLoading(false)
  }, [url])
  useEffect(() => { refresh() }, [...deps, refresh])
  return [data, loading, refresh]
}

// ── Flag Counter ──
function FlagCounter({ stats }) {
  if (!stats) return null
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
      {[
        { label: 'Total Bans', value: stats.total_bans, color: 'text-red-400' },
        { label: 'Attempts Today', value: stats.attempts_today, color: 'text-amber-400' },
        { label: 'Emails Sent', value: stats.total_emails, color: 'text-blue-400' },
        { label: 'Active Threats', value: Object.values(stats.tier_counts || {}).reduce((a, b) => a + b, 0), color: 'text-purple-400' },
      ].map((s, i) => (
        <div key={i} className="bg-dark-700 rounded-lg p-4 border border-dark-600">
          <div className={`text-3xl font-bold ${s.color}`}>{s.value}</div>
          <div className="text-xs text-gray-500 uppercase tracking-wider mt-1">{s.label}</div>
        </div>
      ))}
    </div>
  )
}

// ── Competitor Map ──
function CompetitorMap({ competitors, bans }) {
  const banMap = {}
  bans.forEach(b => { if (b.is_active) banMap[b.competitor_id] = b.ban_tier })
  return (
    <div className="bg-dark-700 rounded-lg border border-dark-600 p-4 mb-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">🗺️ Competitor Threat Map</h2>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-2">
        {competitors.map(c => {
          const tier = banMap[c.id] || 'GREEN'
          return (
            <div key={c.id} className={`rounded-lg p-2 text-center border ${
              tier === 'BLACK' ? 'border-gray-500 bg-gray-800' :
              tier === 'RED' ? 'border-red-500 bg-red-900/30' :
              tier === 'AMBER' ? 'border-amber-500 bg-amber-900/20' :
              'border-green-500/30 bg-green-900/10'
            }`}>
              <div className={`text-[10px] font-bold ${TIER_TEXT[tier]}`}>{tier}</div>
              <div className="text-xs text-gray-300 leading-tight mt-1">{c.name.length > 20 ? c.name.slice(0, 20) + '…' : c.name}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ── Shadowban Registry ──
function ShadowbanRegistry({ bans, onRefresh }) {
  return (
    <div className="bg-dark-700 rounded-lg border border-dark-600 p-4 mb-6 overflow-x-auto">
      <div className="flex justify-between items-center mb-3">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">🛡️ Shadowban Registry</h2>
        <button onClick={onRefresh} className="text-xs text-blue-400 hover:text-blue-300">↻ Refresh</button>
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-gray-500 border-b border-dark-600">
            <th className="pb-2 pr-4">Name</th>
            <th className="pb-2 pr-4">Competitor</th>
            <th className="pb-2 pr-4">IP</th>
            <th className="pb-2 pr-4">Tier</th>
            <th className="pb-2 pr-4">Ban Date</th>
            <th className="pb-2 pr-4">Attempts</th>
            <th className="pb-2">Reason</th>
          </tr>
        </thead>
        <tbody>
          {bans.map(b => (
            <tr key={b.id} className="border-b border-dark-600/50 hover:bg-dark-600/50">
              <td className="py-2 pr-4 text-gray-300">{b.email || b.ip_address || '—'}</td>
              <td className="py-2 pr-4">{b.competitor_name}</td>
              <td className="py-2 pr-4 text-gray-500 font-mono text-xs">{b.ip_address || '—'}</td>
              <td className="py-2 pr-4">
                <span className={`inline-block px-2 py-0.5 rounded text-xs font-bold text-white ${TIER_COLORS[b.ban_tier]}`}>{b.ban_tier}</span>
              </td>
              <td className="py-2 pr-4 text-gray-500 text-xs">{b.banned_at ? new Date(b.banned_at).toLocaleDateString() : '—'}</td>
              <td className="py-2 pr-4 text-center">{b.attempt_count}</td>
              <td className="py-2 text-gray-400 text-xs max-w-[200px] truncate">{b.reason}</td>
            </tr>
          ))}
          {bans.length === 0 && <tr><td colSpan={7} className="py-4 text-center text-gray-600">No active bans</td></tr>}
        </tbody>
      </table>
    </div>
  )
}

// ── Activity Feed ──
function ActivityFeed({ events }) {
  const icons = { BAN_CREATED: '🚫', ACCESS_ATTEMPT: '🔴', OTA_INTERCEPT: '📡', BAN_REMOVED: '✅', TIER_UPGRADE: '⬆️' }
  return (
    <div className="bg-dark-700 rounded-lg border border-dark-600 p-4 mb-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">📋 Activity Feed</h2>
      <div className="space-y-2 max-h-80 overflow-y-auto">
        {events.map(e => (
          <div key={e.id} className="flex items-start gap-3 p-2 rounded bg-dark-800/50">
            <span className="text-lg">{icons[e.event_type] || '📌'}</span>
            <div className="flex-1 min-w-0">
              <div className="text-sm">
                <span className="font-semibold text-gray-200">{e.competitor_name || 'System'}</span>
                <span className="text-gray-500 mx-1">·</span>
                <span className={`text-xs font-medium ${
                  e.event_type === 'ACCESS_ATTEMPT' ? 'text-red-400' :
                  e.event_type === 'OTA_INTERCEPT' ? 'text-amber-400' :
                  e.event_type === 'BAN_CREATED' ? 'text-purple-400' : 'text-gray-400'
                }`}>{e.event_type.replace(/_/g, ' ')}</span>
              </div>
              {e.ip_used && <div className="text-xs text-gray-600 font-mono">IP: {e.ip_used}</div>}
              {e.details && <div className="text-xs text-gray-600">{JSON.stringify(e.details).slice(0, 100)}</div>}
            </div>
            <div className="text-xs text-gray-600 whitespace-nowrap">{e.created_at ? new Date(e.created_at).toLocaleString() : ''}</div>
          </div>
        ))}
        {events.length === 0 && <div className="text-center text-gray-600 py-4">No events yet</div>}
      </div>
    </div>
  )
}

// ── Add Ban Form ──
function AddBanForm({ competitors, onCreated }) {
  const [form, setForm] = useState({ competitor_id: '', ip_address: '', email: '', reason: '', ban_tier: 'AMBER' })
  const [submitting, setSubmitting] = useState(false)
  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    await fetch(`${API}/shadowbans`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...form, competitor_id: parseInt(form.competitor_id) }),
    })
    setForm({ competitor_id: '', ip_address: '', email: '', reason: '', ban_tier: 'AMBER' })
    setSubmitting(false)
    onCreated()
  }
  return (
    <div className="bg-dark-700 rounded-lg border border-dark-600 p-4 mb-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">➕ Add Ban</h2>
      <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        <select value={form.competitor_id} onChange={e => setForm({ ...form, competitor_id: e.target.value })} required
          className="bg-dark-800 border border-dark-600 rounded px-3 py-2 text-sm text-gray-200">
          <option value="">Select competitor...</option>
          {competitors.map(c => <option key={c.id} value={c.id}>{c.number}. {c.name}</option>)}
        </select>
        <input placeholder="IP Address" value={form.ip_address} onChange={e => setForm({ ...form, ip_address: e.target.value })}
          className="bg-dark-800 border border-dark-600 rounded px-3 py-2 text-sm text-gray-200" />
        <input placeholder="Email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })}
          className="bg-dark-800 border border-dark-600 rounded px-3 py-2 text-sm text-gray-200" />
        <select value={form.ban_tier} onChange={e => setForm({ ...form, ban_tier: e.target.value })}
          className="bg-dark-800 border border-dark-600 rounded px-3 py-2 text-sm text-gray-200">
          <option value="GREEN">GREEN</option>
          <option value="AMBER">AMBER</option>
          <option value="RED">RED</option>
          <option value="BLACK">BLACK</option>
        </select>
        <input placeholder="Reason" value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} required
          className="bg-dark-800 border border-dark-600 rounded px-3 py-2 text-sm text-gray-200 md:col-span-2" />
        <button type="submit" disabled={submitting}
          className="bg-purple-600 hover:bg-purple-700 text-white rounded px-4 py-2 text-sm font-semibold disabled:opacity-50">
          {submitting ? 'Adding...' : 'Add Ban'}
        </button>
      </form>
    </div>
  )
}

// ── Notification Log ──
function NotificationLog({ notifications }) {
  return (
    <div className="bg-dark-700 rounded-lg border border-dark-600 p-4">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">📧 Notification Log</h2>
      <div className="space-y-1 max-h-60 overflow-y-auto">
        {notifications.map(n => (
          <div key={n.id} className="flex items-center gap-3 p-2 rounded bg-dark-800/50 text-xs">
            <span className={n.status === 'SENT' ? 'text-green-400' : 'text-red-400'}>{n.status === 'SENT' ? '✓' : '✗'}</span>
            <span className="text-gray-400 flex-1 truncate">{n.subject}</span>
            <span className="text-gray-600">{n.sent_at ? new Date(n.sent_at).toLocaleString() : ''}</span>
          </div>
        ))}
        {notifications.length === 0 && <div className="text-center text-gray-600 py-2">No notifications</div>}
      </div>
    </div>
  )
}

// ── Main App ──
export default function App() {
  const [competitors, compLoading, refreshComps] = useFetch(`${API}/competitors`)
  const [bans, bansLoading, refreshBans] = useFetch(`${API}/shadowbans`)
  const [events, eventsLoading, refreshEvents] = useFetch(`${API}/events`)
  const [stats, statsLoading, refreshStats] = useFetch(`${API}/stats`)
  const [notifications, notifsLoading, refreshNotifs] = useFetch(`${API}/notifications`)
  const [wsConnected, setWsConnected] = useState(false)

  // WebSocket
  useEffect(() => {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const ws = new WebSocket(`${protocol}//${location.host}/ws`)
    ws.onopen = () => setWsConnected(true)
    ws.onclose = () => setWsConnected(false)
    ws.onmessage = () => {
      refreshBans()
      refreshEvents()
      refreshStats()
      refreshNotifs()
    }
    return () => ws.close()
  }, [])

  // Auto-refresh every 30s
  useEffect(() => {
    const interval = setInterval(() => {
      refreshBans()
      refreshEvents()
      refreshStats()
      refreshNotifs()
    }, 30000)
    return () => clearInterval(interval)
  }, [])

  const refreshAll = () => {
    refreshBans()
    refreshEvents()
    refreshStats()
    refreshNotifs()
  }

  return (
    <div className="min-h-screen bg-dark-900 p-4 md:p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">🛡️ Shadowban Dashboard</h1>
          <p className="text-sm text-gray-500">Shiori Tamano — Competitive Intelligence & Threat Mitigation</p>
        </div>
        <div className="flex items-center gap-3">
          <span className={`inline-flex items-center gap-1.5 text-xs ${wsConnected ? 'text-green-400' : 'text-gray-600'}`}>
            <span className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-green-400 animate-pulse' : 'bg-gray-600'}`}></span>
            {wsConnected ? 'LIVE' : 'OFFLINE'}
          </span>
          <span className="text-xs text-gray-600">{new Date().toLocaleString()}</span>
        </div>
      </div>

      {/* Flag Counter */}
      <FlagCounter stats={stats} />

      {/* Competitor Map */}
      <CompetitorMap competitors={competitors || []} bans={bans || []} />

      {/* Add Ban Form */}
      <AddBanForm competitors={competitors || []} onCreated={refreshAll} />

      {/* Shadowban Registry */}
      <ShadowbanRegistry bans={bans || []} onRefresh={refreshBans} />

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ActivityFeed events={events || []} />
        <NotificationLog notifications={notifications || []} />
      </div>
    </div>
  )
}
