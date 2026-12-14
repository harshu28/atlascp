import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Server, Cpu, HardDrive, MemoryStick, Activity, Play, Square, RotateCcw,
  RefreshCw, AlertCircle, CheckCircle, XCircle, FileText, Globe, Database,
  Mail, Shield, Terminal as TerminalIcon, Clock
} from 'lucide-react'
import api from '../api/client'

function bytes(n) {
  if (n > 1e9) return (n / 1e9).toFixed(1) + ' GB'
  if (n > 1e6) return (n / 1e6).toFixed(1) + ' MB'
  return (n / 1e3).toFixed(0) + ' KB'
}

function GaugeBar({ label, pct, color = 'atlas' }) {
  const c = {
    atlas: 'bg-atlas-500',
    green: 'bg-green-500',
    yellow: 'bg-yellow-500',
    red: 'bg-red-500',
  }[pct > 90 ? 'red' : pct > 70 ? 'yellow' : 'green']
  return (
    <div>
      <div className="flex justify-between text-xs text-gray-500 mb-1">
        <span>{label}</span><span>{pct.toFixed(1)}%</span>
      </div>
      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full ${c} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function StatusBadge({ active, state }) {
  if (active) return <span className="inline-flex items-center gap-1 text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full font-medium"><CheckCircle size={10} />running</span>
  if (state === 'inactive') return <span className="inline-flex items-center gap-1 text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded-full"><XCircle size={10} />stopped</span>
  return <span className="inline-flex items-center gap-1 text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full"><AlertCircle size={10} />{state}</span>
}

export default function ServerPage() {
  const qc = useQueryClient()
  const [activeTab, setActiveTab] = useState('overview')
  const [logType, setLogType] = useState('nginx-error')

  const { data: info } = useQuery({ queryKey: ['srv-info'], queryFn: () => api.get('/server/info').then(r => r.data), refetchInterval: 60000 })
  const { data: stats } = useQuery({ queryKey: ['srv-stats'], queryFn: () => api.get('/server/stats').then(r => r.data), refetchInterval: 5000 })
  const { data: services = [] } = useQuery({ queryKey: ['srv-services'], queryFn: () => api.get('/server/services').then(r => r.data), refetchInterval: 10000 })
  const { data: accounts = [] } = useQuery({ queryKey: ['srv-accounts'], queryFn: () => api.get('/server/accounts').then(r => r.data) })
  const { data: phpInfo } = useQuery({ queryKey: ['srv-php'], queryFn: () => api.get('/server/php-info').then(r => r.data) })
  const { data: diskUsage = [] } = useQuery({ queryKey: ['srv-disk'], queryFn: () => api.get('/server/disk-usage').then(r => r.data) })
  const { data: logData } = useQuery({
    queryKey: ['srv-log', logType],
    queryFn: () => api.get(`/server/logs/${logType}?lines=300`).then(r => r.data),
    enabled: activeTab === 'logs',
  })

  const svcMutation = useMutation({
    mutationFn: ({ name, action }) => api.post(`/server/services/${name}`, { action }),
    onSuccess: () => qc.invalidateQueries(['srv-services']),
  })

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'services', label: 'Services' },
    { id: 'accounts', label: 'Accounts' },
    { id: 'php', label: 'PHP' },
    { id: 'disk', label: 'Disk Usage' },
    { id: 'logs', label: 'Logs' },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Server size={24} className="text-atlas-600" /> Server Management
          </h1>
          <p className="text-gray-500 text-sm">WHM — {info?.hostname || 'Loading…'} · {info?.os}</p>
        </div>
        <button className="btn-secondary flex items-center gap-2 text-sm" onClick={() => qc.invalidateQueries()}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Quick stat cards */}
      {stats && (
        <div className="grid grid-cols-4 gap-4">
          <div className="card p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-600"><Cpu size={16} className="text-atlas-500" />CPU</div>
            <GaugeBar label="Usage" pct={stats.cpu_percent} />
            <p className="text-xs text-gray-400">Load: {stats.cpu_load['1m']} / {stats.cpu_load['5m']} / {stats.cpu_load['15m']}</p>
          </div>
          <div className="card p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-600"><MemoryStick size={16} className="text-purple-500" />RAM</div>
            <GaugeBar label="Usage" pct={stats.memory.percent} />
            <p className="text-xs text-gray-400">{bytes(stats.memory.used)} / {bytes(stats.memory.total)}</p>
          </div>
          <div className="card p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-600"><HardDrive size={16} className="text-orange-500" />Disk</div>
            <GaugeBar label="Usage" pct={stats.disk.percent} />
            <p className="text-xs text-gray-400">{bytes(stats.disk.used)} / {bytes(stats.disk.total)}</p>
          </div>
          <div className="card p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-medium text-gray-600"><Activity size={16} className="text-green-500" />Uptime</div>
            <p className="text-lg font-semibold text-gray-800">{info?.uptime || '—'}</p>
            <p className="text-xs text-gray-400">{info?.cpu_count} CPU cores</p>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-gray-200 flex gap-1">
        {tabs.map(t => (
          <button key={t.id} onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
              activeTab === t.id ? 'border-atlas-500 text-atlas-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
            {t.label}
          </button>
        ))}
      </div>

      {/* Overview */}
      {activeTab === 'overview' && info && (
        <div className="grid grid-cols-2 gap-6">
          <div className="card p-5">
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Globe size={16} />Server Information</h3>
            <dl className="space-y-2 text-sm">
              {[
                ['Hostname', info.hostname],
                ['IP Addresses', info.ips?.join(', ')],
                ['Operating System', info.os],
                ['Kernel', info.kernel],
                ['Uptime', info.uptime],
                ['CPU Cores', info.cpu_count],
                ['AtlasCP Version', info.panel_version],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between py-1 border-b border-gray-100 last:border-0">
                  <dt className="text-gray-500">{k}</dt>
                  <dd className="font-medium text-gray-800 text-right">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="card p-5">
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Activity size={16} />Service Quick Status</h3>
            <div className="space-y-2">
              {services.filter(s => s.state !== 'unknown').map(s => (
                <div key={s.name} className="flex items-center justify-between py-1.5 border-b border-gray-100 last:border-0">
                  <span className="text-sm font-mono text-gray-700">{s.name}</span>
                  <StatusBadge active={s.active} state={s.state} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Services */}
      {activeTab === 'services' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['Service', 'Status', 'Enabled', 'Actions'].map(h => (
                  <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {services.map(svc => (
                <tr key={svc.name} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-mono font-medium text-gray-800">{svc.name}</td>
                  <td className="px-5 py-3"><StatusBadge active={svc.active} state={svc.state} /></td>
                  <td className="px-5 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded ${svc.enabled ? 'bg-blue-50 text-blue-700' : 'bg-gray-100 text-gray-500'}`}>
                      {svc.enabled ? 'enabled' : 'disabled'}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-1">
                      <button onClick={() => svcMutation.mutate({ name: svc.name, action: 'start' })}
                        disabled={svc.active} title="Start"
                        className="p-1.5 rounded hover:bg-green-50 text-green-600 disabled:opacity-30">
                        <Play size={13} />
                      </button>
                      <button onClick={() => svcMutation.mutate({ name: svc.name, action: 'stop' })}
                        disabled={!svc.active} title="Stop"
                        className="p-1.5 rounded hover:bg-red-50 text-red-600 disabled:opacity-30">
                        <Square size={13} />
                      </button>
                      <button onClick={() => svcMutation.mutate({ name: svc.name, action: 'restart' })}
                        title="Restart"
                        className="p-1.5 rounded hover:bg-orange-50 text-orange-600">
                        <RotateCcw size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Accounts */}
      {activeTab === 'accounts' && (
        <div className="card overflow-hidden">
          <div className="px-5 py-3 bg-gray-50 border-b border-gray-200 text-xs uppercase font-medium text-gray-500">
            {accounts.length} accounts
          </div>
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['Username', 'Email', 'Role', 'Status'].map(h => (
                  <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {accounts.map(a => (
                <tr key={a.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-medium text-gray-800">{a.username}</td>
                  <td className="px-5 py-3 text-gray-600">{a.email}</td>
                  <td className="px-5 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded font-medium ${a.role === 'admin' ? 'bg-purple-100 text-purple-700' : a.role === 'reseller' ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-600'}`}>
                      {a.role}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    {a.is_suspended
                      ? <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded">Suspended</span>
                      : <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">Active</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* PHP */}
      {activeTab === 'php' && phpInfo && (
        <div className="grid grid-cols-3 gap-4">
          {Object.entries(phpInfo).map(([ver, info]) => (
            <div key={ver} className={`card p-5 ${!info.installed ? 'opacity-50' : ''}`}>
              <div className="flex items-center justify-between mb-3">
                <span className="font-semibold text-gray-800">PHP {ver}</span>
                {info.installed
                  ? <span className={`text-xs px-2 py-0.5 rounded font-medium ${info.fpm_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                      {info.fpm_active ? 'FPM running' : 'FPM stopped'}
                    </span>
                  : <span className="text-xs bg-gray-100 text-gray-400 px-2 py-0.5 rounded">Not installed</span>
                }
              </div>
              {info.installed && (
                <div className="text-xs text-gray-500 space-y-1">
                  <p>Version: {info.version}</p>
                  <p className="font-mono truncate">Socket: {info.socket}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Disk Usage */}
      {activeTab === 'disk' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['Domain / Directory', 'Size'].map(h => (
                  <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {diskUsage.map(d => (
                <tr key={d.path} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-mono text-gray-800">{d.name}</td>
                  <td className="px-5 py-3 text-gray-600">{bytes(d.bytes)}</td>
                </tr>
              ))}
              {diskUsage.length === 0 && (
                <tr><td colSpan={2} className="px-5 py-8 text-center text-gray-400">No data</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Logs */}
      {activeTab === 'logs' && (
        <div className="space-y-3">
          <div className="flex items-center gap-3">
            <select className="input w-auto" value={logType} onChange={e => setLogType(e.target.value)}>
              <option value="nginx-error">Nginx Error Log</option>
              <option value="nginx-access">Nginx Access Log</option>
              <option value="mail">Mail Log</option>
              <option value="auth">Auth Log</option>
              <option value="syslog">Syslog</option>
              <option value="atlascp">AtlasCP Panel</option>
            </select>
            <button className="btn-secondary text-sm flex items-center gap-1" onClick={() => qc.invalidateQueries(['srv-log', logType])}>
              <RefreshCw size={13} /> Refresh
            </button>
          </div>
          <div className="card bg-gray-950 p-4 rounded-lg overflow-auto max-h-[500px]">
            <pre className="text-xs text-green-400 font-mono whitespace-pre-wrap leading-5">
              {logData?.lines?.join('\n') || 'Loading…'}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
