import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Package } from 'lucide-react'
import api from '../api/client'

const defaults = { name: '', description: '', max_domains: 1, max_subdomains: 5, max_email_accounts: 5, max_databases: 2, max_ftp_accounts: 2, max_cron_jobs: 5, disk_quota_mb: 1024, bandwidth_quota_gb: 10, allow_shell: false, allow_ssl: true }

export default function Packages() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState(defaults)

  const { data: packages = [] } = useQuery({ queryKey: ['packages'], queryFn: () => api.get('/packages').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/packages', data),
    onSuccess: () => { qc.invalidateQueries(['packages']); setShowAdd(false); setForm(defaults) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/packages/${id}`),
    onSuccess: () => qc.invalidateQueries(['packages'])
  })

  const Field = ({ label, field, type = 'number' }) => (
    <div>
      <label className="text-xs text-gray-500 mb-1 block">{label}</label>
      <input className="input" type={type} value={form[field]}
        onChange={e => setForm(f => ({ ...f, [field]: type === 'number' ? parseInt(e.target.value) : e.target.value }))} />
    </div>
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Packages</h1>
          <p className="text-gray-500 text-sm">Hosting packages and resource limits</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> New Package
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Create Package</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate(form) }} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-gray-500 mb-1 block">Package Name</label>
                <input className="input" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required /></div>
              <div><label className="text-xs text-gray-500 mb-1 block">Description</label>
                <input className="input" value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} /></div>
            </div>
            <div className="grid grid-cols-4 gap-3">
              <Field label="Max Domains" field="max_domains" />
              <Field label="Max Subdomains" field="max_subdomains" />
              <Field label="Max Emails" field="max_email_accounts" />
              <Field label="Max Databases" field="max_databases" />
              <Field label="Max FTP" field="max_ftp_accounts" />
              <Field label="Max Cron Jobs" field="max_cron_jobs" />
              <Field label="Disk (MB)" field="disk_quota_mb" />
              <Field label="Bandwidth (GB)" field="bandwidth_quota_gb" />
            </div>
            <div className="flex gap-4">
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.allow_ssl} onChange={e => setForm(f => ({ ...f, allow_ssl: e.target.checked }))} /> Allow SSL</label>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.allow_shell} onChange={e => setForm(f => ({ ...f, allow_shell: e.target.checked }))} /> Allow Shell</label>
            </div>
            <div className="flex gap-2">
              <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Save Package</button>
              <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {packages.map(p => (
          <div key={p.id} className="card p-5">
            <div className="flex items-start justify-between mb-3">
              <div>
                <h3 className="font-semibold text-gray-800">{p.name}</h3>
                {p.description && <p className="text-xs text-gray-500 mt-0.5">{p.description}</p>}
              </div>
              <button onClick={() => deleteMutation.mutate(p.id)} className="text-red-400 hover:text-red-600 p-1"><Trash2 size={14} /></button>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-xs text-gray-600">
              {[['Domains', p.max_domains], ['Subdomains', p.max_subdomains], ['Emails', p.max_email_accounts], ['Databases', p.max_databases], ['Disk', `${p.disk_quota_mb} MB`], ['Bandwidth', `${p.bandwidth_quota_gb} GB`]].map(([k, v]) => (
                <div key={k} className="flex justify-between bg-gray-50 rounded px-2 py-1">
                  <span className="text-gray-400">{k}</span><span className="font-medium">{v}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
