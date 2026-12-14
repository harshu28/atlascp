import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Mail } from 'lucide-react'
import api from '../api/client'

export default function Email() {
  const qc = useQueryClient()
  const [tab, setTab] = useState('accounts')
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ domain_id: '', local_part: '', password: '', quota_mb: 500 })

  const { data: accounts = [] } = useQuery({ queryKey: ['emails'], queryFn: () => api.get('/email/accounts').then(r => r.data) })
  const { data: forwarders = [] } = useQuery({ queryKey: ['forwarders'], queryFn: () => api.get('/email/forwarders').then(r => r.data) })
  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/email/accounts', data),
    onSuccess: () => { qc.invalidateQueries(['emails']); setShowAdd(false) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/email/accounts/${id}`),
    onSuccess: () => qc.invalidateQueries(['emails'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Email</h1>
          <p className="text-gray-500 text-sm">Manage email accounts and forwarders</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> Add Account
        </button>
      </div>

      <div className="flex gap-2 border-b border-gray-200">
        {['accounts', 'forwarders'].map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium capitalize border-b-2 -mb-px transition-colors ${
              tab === t ? 'border-atlas-500 text-atlas-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
            {t}
          </button>
        ))}
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Create Email Account</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate({ ...form, domain_id: parseInt(form.domain_id), quota_mb: parseInt(form.quota_mb) }) }}
            className="grid grid-cols-2 gap-3">
            <select className="input" value={form.domain_id} onChange={e => setForm(f => ({ ...f, domain_id: e.target.value }))} required>
              <option value="">Select domain…</option>
              {domains.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
            </select>
            <input className="input" placeholder="username" value={form.local_part} onChange={e => setForm(f => ({ ...f, local_part: e.target.value }))} required />
            <input className="input" type="password" placeholder="Password" value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required />
            <input className="input" type="number" placeholder="Quota (MB)" value={form.quota_mb} onChange={e => setForm(f => ({ ...f, quota_mb: e.target.value }))} />
            <div className="col-span-2 flex gap-2">
              <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Create</button>
              <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      {tab === 'accounts' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>{['Email Address', 'Quota', 'Status', 'Actions'].map(h => (
                <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
              ))}</tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {accounts.length === 0 ? (
                <tr><td colSpan={4} className="px-5 py-8 text-center text-gray-400">No email accounts yet.</td></tr>
              ) : accounts.map(a => {
                const domain = domains.find(d => d.id === a.domain_id)
                return (
                  <tr key={a.id} className="hover:bg-gray-50">
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <Mail size={14} className="text-green-500" />
                        <span className="font-medium">{a.local_part}@{domain?.domain_name}</span>
                      </div>
                    </td>
                    <td className="px-5 py-3 text-gray-500">{a.quota_mb} MB</td>
                    <td className="px-5 py-3">
                      <span className="bg-green-50 text-green-700 text-xs px-2 py-0.5 rounded">Active</span>
                    </td>
                    <td className="px-5 py-3">
                      <button onClick={() => deleteMutation.mutate(a.id)} className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'forwarders' && (
        <div className="card p-5">
          {forwarders.length === 0 ? (
            <p className="text-gray-400 text-sm text-center py-4">No forwarders configured.</p>
          ) : forwarders.map(f => (
            <div key={f.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
              <span className="text-sm">{f.source_email} → {f.destination_email}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
