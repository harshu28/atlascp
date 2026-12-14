import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Plus, Trash2, UserX, UserCheck, Users, ChevronDown, ChevronUp,
  Edit2, Eye, Server, Mail, Database, Globe, HardDrive
} from 'lucide-react'
import api from '../api/client'

const DEFAULT_LIMITS = {
  max_accounts: 10,
  max_domains: 20,
  max_disk_mb: 10240,
  max_bandwidth_gb: 100,
  max_email_accounts: 50,
  max_databases: 20,
  max_ftp_accounts: 20,
  max_subdomains: 50,
  allow_overselling: false,
  allow_shell: false,
  allow_ssl: true,
  allow_park_domains: true,
  allow_addon_domains: true,
}

function UsageBar({ used, max, label, color = 'blue' }) {
  const pct = max > 0 ? Math.min(100, Math.round((used / max) * 100)) : 0
  const barColor = pct >= 90 ? 'bg-red-500' : pct >= 70 ? 'bg-yellow-500' : `bg-${color}-500`
  return (
    <div>
      <div className="flex justify-between text-xs text-gray-500 mb-1">
        <span>{label}</span>
        <span>{used} / {max === -1 ? '∞' : max}</span>
      </div>
      <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function CreateModal({ onClose, onSubmit, loading }) {
  const [form, setForm] = useState({
    username: '', email: '', password: '', full_name: '',
    ...DEFAULT_LIMITS,
  })
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b">
          <h2 className="text-lg font-semibold">Create Reseller Account</h2>
        </div>
        <form onSubmit={e => { e.preventDefault(); onSubmit(form) }} className="p-6 space-y-6">
          {/* Account info */}
          <div>
            <h3 className="text-sm font-medium text-gray-700 mb-3">Account Details</h3>
            <div className="grid grid-cols-2 gap-3">
              <input className="input" placeholder="Username" value={form.username} onChange={e => set('username', e.target.value)} required />
              <input className="input" type="email" placeholder="Email" value={form.email} onChange={e => set('email', e.target.value)} required />
              <input className="input" type="password" placeholder="Password" value={form.password} onChange={e => set('password', e.target.value)} required />
              <input className="input" placeholder="Full Name (optional)" value={form.full_name} onChange={e => set('full_name', e.target.value)} />
            </div>
          </div>

          {/* Resource limits */}
          <div>
            <h3 className="text-sm font-medium text-gray-700 mb-3">Resource Limits</h3>
            <div className="grid grid-cols-2 gap-3">
              {[
                ['max_accounts', 'Max Hosting Accounts'],
                ['max_domains', 'Max Domains'],
                ['max_disk_mb', 'Max Disk (MB)'],
                ['max_bandwidth_gb', 'Max Bandwidth (GB)'],
                ['max_email_accounts', 'Max Email Accounts'],
                ['max_databases', 'Max Databases'],
                ['max_ftp_accounts', 'Max FTP Accounts'],
                ['max_subdomains', 'Max Subdomains'],
              ].map(([k, label]) => (
                <div key={k}>
                  <label className="text-xs text-gray-500 block mb-1">{label}</label>
                  <input className="input" type="number" min="0" value={form[k]}
                    onChange={e => set(k, parseInt(e.target.value) || 0)} />
                </div>
              ))}
            </div>
          </div>

          {/* Feature toggles */}
          <div>
            <h3 className="text-sm font-medium text-gray-700 mb-3">Allowed Features</h3>
            <div className="grid grid-cols-2 gap-2">
              {[
                ['allow_ssl', 'SSL Certificates'],
                ['allow_shell', 'Shell / SSH Access'],
                ['allow_park_domains', 'Parked Domains'],
                ['allow_addon_domains', 'Addon Domains'],
                ['allow_overselling', 'Overselling Resources'],
              ].map(([k, label]) => (
                <label key={k} className="flex items-center gap-2 text-sm cursor-pointer">
                  <input type="checkbox" className="rounded" checked={form[k]}
                    onChange={e => set(k, e.target.checked)} />
                  {label}
                </label>
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2 border-t">
            <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? 'Creating…' : 'Create Reseller'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function EditLimitsModal({ reseller, onClose, onSubmit, loading }) {
  const [form, setForm] = useState({ ...reseller.limits })
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-xl max-h-[90vh] overflow-y-auto">
        <div className="p-5 border-b">
          <h2 className="text-lg font-semibold">Edit Limits — {reseller.username}</h2>
        </div>
        <form onSubmit={e => { e.preventDefault(); onSubmit(form) }} className="p-5 space-y-5">
          <div className="grid grid-cols-2 gap-3">
            {[
              ['max_accounts', 'Max Accounts'],
              ['max_domains', 'Max Domains'],
              ['max_disk_mb', 'Max Disk (MB)'],
              ['max_bandwidth_gb', 'Max Bandwidth (GB)'],
              ['max_email_accounts', 'Max Email Accounts'],
              ['max_databases', 'Max Databases'],
              ['max_ftp_accounts', 'Max FTP Accounts'],
              ['max_subdomains', 'Max Subdomains'],
            ].map(([k, label]) => (
              <div key={k}>
                <label className="text-xs text-gray-500 block mb-1">{label}</label>
                <input className="input" type="number" min="0" value={form[k]}
                  onChange={e => set(k, parseInt(e.target.value) || 0)} />
              </div>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {[
              ['allow_ssl', 'SSL Certificates'],
              ['allow_shell', 'Shell / SSH Access'],
              ['allow_park_domains', 'Parked Domains'],
              ['allow_addon_domains', 'Addon Domains'],
              ['allow_overselling', 'Overselling'],
            ].map(([k, label]) => (
              <label key={k} className="flex items-center gap-2 text-sm cursor-pointer">
                <input type="checkbox" className="rounded" checked={form[k]}
                  onChange={e => set(k, e.target.checked)} />
                {label}
              </label>
            ))}
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t">
            <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? 'Saving…' : 'Save Limits'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function ResellerRow({ r, onSuspend, onUnsuspend, onDelete, onEditLimits, onViewAccounts }) {
  const [expanded, setExpanded] = useState(false)
  const { limits, usage } = r

  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden">
      {/* Header row */}
      <div className="flex items-center gap-4 p-4 bg-white hover:bg-gray-50">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-medium text-gray-900">{r.username}</span>
            {r.is_suspended && (
              <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full">Suspended</span>
            )}
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">Reseller</span>
          </div>
          <div className="text-sm text-gray-500">{r.email}</div>
        </div>

        {/* Quick stats */}
        <div className="hidden md:flex items-center gap-6 text-sm text-gray-600">
          <div className="text-center">
            <div className="font-semibold text-gray-900">{usage.accounts}</div>
            <div className="text-xs text-gray-400">Accounts</div>
          </div>
          <div className="text-center">
            <div className="font-semibold text-gray-900">{usage.domains}</div>
            <div className="text-xs text-gray-400">Domains</div>
          </div>
          <div className="text-center">
            <div className="font-semibold text-gray-900">{usage.email_accounts}</div>
            <div className="text-xs text-gray-400">Emails</div>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button className="btn-icon" title="View Accounts" onClick={() => onViewAccounts(r)}>
            <Eye size={15} />
          </button>
          <button className="btn-icon" title="Edit Limits" onClick={() => onEditLimits(r)}>
            <Edit2 size={15} />
          </button>
          {r.is_suspended ? (
            <button className="btn-icon text-green-600" title="Unsuspend" onClick={() => onUnsuspend(r.id)}>
              <UserCheck size={15} />
            </button>
          ) : (
            <button className="btn-icon text-yellow-600" title="Suspend" onClick={() => onSuspend(r.id)}>
              <UserX size={15} />
            </button>
          )}
          <button className="btn-icon text-red-600" title="Delete" onClick={() => {
            if (confirm(`Delete reseller ${r.username}? Sub-accounts will be unlinked.`)) onDelete(r.id)
          }}>
            <Trash2 size={15} />
          </button>
          <button className="btn-icon" onClick={() => setExpanded(x => !x)}>
            {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </button>
        </div>
      </div>

      {/* Expanded usage bars */}
      {expanded && limits && (
        <div className="border-t bg-gray-50 p-4 grid grid-cols-2 md:grid-cols-4 gap-4">
          <UsageBar used={usage.accounts} max={limits.max_accounts} label="Accounts" color="blue" />
          <UsageBar used={usage.domains} max={limits.max_domains} label="Domains" color="purple" />
          <UsageBar used={usage.email_accounts} max={limits.max_email_accounts} label="Emails" color="green" />
          <UsageBar used={usage.databases} max={limits.max_databases} label="Databases" color="orange" />
          <div className="col-span-2 md:col-span-4">
            <div className="flex flex-wrap gap-2 mt-1">
              {[
                ['SSL', limits.allow_ssl],
                ['Shell', limits.allow_shell],
                ['Park Domains', limits.allow_park_domains],
                ['Addon Domains', limits.allow_addon_domains],
                ['Overselling', limits.allow_overselling],
              ].map(([label, val]) => (
                <span key={label} className={`text-xs px-2 py-0.5 rounded-full ${val ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-500'}`}>
                  {val ? '✓' : '✗'} {label}
                </span>
              ))}
              <span className="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700">
                Disk: {limits.max_disk_mb >= 1024 ? `${Math.round(limits.max_disk_mb / 1024)} GB` : `${limits.max_disk_mb} MB`}
              </span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700">
                BW: {limits.max_bandwidth_gb} GB
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function AccountsModal({ reseller, onClose }) {
  const { data: accounts = [], isLoading } = useQuery({
    queryKey: ['reseller-accounts', reseller.id],
    queryFn: () => api.get(`/resellers/${reseller.id}/accounts`).then(r => r.data),
  })

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[80vh] overflow-y-auto">
        <div className="p-5 border-b flex items-center justify-between">
          <h2 className="font-semibold">Accounts under {reseller.username}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none">&times;</button>
        </div>
        <div className="p-4 space-y-2">
          {isLoading && <p className="text-gray-400 text-sm">Loading…</p>}
          {accounts.length === 0 && !isLoading && <p className="text-gray-400 text-sm">No accounts yet.</p>}
          {accounts.map(a => (
            <div key={a.id} className="flex items-center justify-between p-3 rounded-lg border border-gray-100">
              <div>
                <div className="font-medium text-sm">{a.username}</div>
                <div className="text-xs text-gray-400">{a.email}</div>
              </div>
              {a.is_suspended && <span className="text-xs bg-red-100 text-red-600 px-2 py-0.5 rounded-full">Suspended</span>}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export default function ResellersPage() {
  const qc = useQueryClient()
  const [showCreate, setShowCreate] = useState(false)
  const [editingLimits, setEditingLimits] = useState(null)
  const [viewingAccounts, setViewingAccounts] = useState(null)

  const { data: resellers = [], isLoading } = useQuery({
    queryKey: ['resellers'],
    queryFn: () => api.get('/resellers').then(r => r.data),
    refetchInterval: 30000,
  })

  const createMutation = useMutation({
    mutationFn: data => api.post('/resellers', data),
    onSuccess: () => { qc.invalidateQueries(['resellers']); setShowCreate(false) },
  })
  const updateLimitsMutation = useMutation({
    mutationFn: ({ id, data }) => api.put(`/resellers/${id}/limits`, data),
    onSuccess: () => { qc.invalidateQueries(['resellers']); setEditingLimits(null) },
  })
  const suspendMutation = useMutation({
    mutationFn: id => api.post(`/resellers/${id}/suspend`),
    onSuccess: () => qc.invalidateQueries(['resellers']),
  })
  const unsuspendMutation = useMutation({
    mutationFn: id => api.post(`/resellers/${id}/unsuspend`),
    onSuccess: () => qc.invalidateQueries(['resellers']),
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/resellers/${id}`),
    onSuccess: () => qc.invalidateQueries(['resellers']),
  })

  const totalAccounts = resellers.reduce((s, r) => s + r.usage.accounts, 0)
  const totalDomains = resellers.reduce((s, r) => s + r.usage.domains, 0)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Resellers</h1>
          <p className="text-gray-500 text-sm">WHM — Manage reseller accounts and their resource limits</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowCreate(true)}>
          <Plus size={16} /> Create Reseller
        </button>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { icon: Users, label: 'Resellers', value: resellers.length, color: 'blue' },
          { icon: Globe, label: 'Hosting Accounts', value: totalAccounts, color: 'purple' },
          { icon: Server, label: 'Domains', value: totalDomains, color: 'green' },
          { icon: UserX, label: 'Suspended', value: resellers.filter(r => r.is_suspended).length, color: 'red' },
        ].map(({ icon: Icon, label, value, color }) => (
          <div key={label} className="card p-4 flex items-center gap-3">
            <div className={`w-10 h-10 rounded-lg bg-${color}-100 flex items-center justify-center`}>
              <Icon size={18} className={`text-${color}-600`} />
            </div>
            <div>
              <div className="text-xl font-bold text-gray-900">{value}</div>
              <div className="text-xs text-gray-500">{label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Reseller list */}
      <div className="space-y-3">
        {isLoading && (
          <div className="text-center py-8 text-gray-400">Loading resellers…</div>
        )}
        {!isLoading && resellers.length === 0 && (
          <div className="card p-10 text-center text-gray-400">
            <Users size={40} className="mx-auto mb-3 opacity-30" />
            <p className="font-medium">No resellers yet</p>
            <p className="text-sm mt-1">Click "Create Reseller" to add the first one.</p>
          </div>
        )}
        {resellers.map(r => (
          <ResellerRow
            key={r.id}
            r={r}
            onSuspend={id => suspendMutation.mutate(id)}
            onUnsuspend={id => unsuspendMutation.mutate(id)}
            onDelete={id => deleteMutation.mutate(id)}
            onEditLimits={setEditingLimits}
            onViewAccounts={setViewingAccounts}
          />
        ))}
      </div>

      {/* Modals */}
      {showCreate && (
        <CreateModal
          onClose={() => setShowCreate(false)}
          onSubmit={data => createMutation.mutate(data)}
          loading={createMutation.isPending}
        />
      )}
      {editingLimits && (
        <EditLimitsModal
          reseller={editingLimits}
          onClose={() => setEditingLimits(null)}
          onSubmit={data => updateLimitsMutation.mutate({ id: editingLimits.id, data })}
          loading={updateLimitsMutation.isPending}
        />
      )}
      {viewingAccounts && (
        <AccountsModal reseller={viewingAccounts} onClose={() => setViewingAccounts(null)} />
      )}
    </div>
  )
}
