import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Globe, ChevronDown } from 'lucide-react'
import api from '../api/client'

export default function Domains() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ domain_name: '', php_version: '8.1', auto_ssl: false })

  const { data: domains = [], isLoading } = useQuery({
    queryKey: ['domains'],
    queryFn: () => api.get('/domains').then(r => r.data)
  })

  const addMutation = useMutation({
    mutationFn: data => api.post('/domains', data),
    onSuccess: () => { qc.invalidateQueries(['domains']); setShowAdd(false); setForm({ domain_name: '', php_version: '8.1', auto_ssl: false }) }
  })

  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/domains/${id}`),
    onSuccess: () => qc.invalidateQueries(['domains'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Domains</h1>
          <p className="text-gray-500 text-sm mt-1">Manage your hosted domains</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> Add Domain
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Add New Domain</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate(form) }} className="flex gap-3">
            <input className="input flex-1" placeholder="example.com" value={form.domain_name}
              onChange={e => setForm(f => ({ ...f, domain_name: e.target.value }))} required />
            <select className="input w-36" value={form.php_version}
              onChange={e => setForm(f => ({ ...f, php_version: e.target.value }))}>
              {['7.4','8.0','8.1','8.2','8.3'].map(v => <option key={v}>{v}</option>)}
            </select>
            <button className="btn-primary" type="submit" disabled={addMutation.isPending}>
              {addMutation.isPending ? 'Adding…' : 'Add'}
            </button>
            <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
          </form>
          {addMutation.error && <p className="text-red-600 text-sm mt-2">{addMutation.error.response?.data?.detail}</p>}
        </div>
      )}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {['Domain', 'Document Root', 'PHP', 'SSL', 'Actions'].map(h => (
                <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase tracking-wide">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? (
              <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">Loading…</td></tr>
            ) : domains.length === 0 ? (
              <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">No domains yet. Add your first domain.</td></tr>
            ) : domains.map(d => (
              <tr key={d.id} className="hover:bg-gray-50">
                <td className="px-5 py-3">
                  <div className="flex items-center gap-2">
                    <Globe size={14} className="text-atlas-500" />
                    <span className="font-medium text-gray-800">{d.domain_name}</span>
                  </div>
                </td>
                <td className="px-5 py-3 text-gray-500 font-mono text-xs">{d.document_root}</td>
                <td className="px-5 py-3"><span className="bg-blue-50 text-blue-700 text-xs px-2 py-0.5 rounded">PHP {d.php_version}</span></td>
                <td className="px-5 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded ${d.ssl_certificate?.is_active ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                    {d.ssl_certificate?.is_active ? '✓ SSL' : 'No SSL'}
                  </span>
                </td>
                <td className="px-5 py-3">
                  <button onClick={() => { if (confirm(`Delete ${d.domain_name}?`)) deleteMutation.mutate(d.id) }}
                    className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50">
                    <Trash2 size={14} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
