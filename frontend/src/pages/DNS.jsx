import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Server } from 'lucide-react'
import api from '../api/client'

export default function DNS() {
  const qc = useQueryClient()
  const [selectedDomain, setSelectedDomain] = useState(null)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ name: '', record_type: 'A', content: '', ttl: 3600, priority: '' })

  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: records = [] } = useQuery({
    queryKey: ['dns', selectedDomain],
    queryFn: () => api.get(`/dns/${selectedDomain}/records`).then(r => r.data),
    enabled: !!selectedDomain,
  })

  const addMutation = useMutation({
    mutationFn: data => api.post(`/dns/${selectedDomain}/records`, data),
    onSuccess: () => { qc.invalidateQueries(['dns', selectedDomain]); setShowAdd(false) }
  })
  const deleteMutation = useMutation({
    mutationFn: rid => api.delete(`/dns/${selectedDomain}/records/${rid}`),
    onSuccess: () => qc.invalidateQueries(['dns', selectedDomain])
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">DNS Manager</h1>
        <p className="text-gray-500 text-sm">Manage DNS records via PowerDNS</p>
      </div>

      <div className="card p-5">
        <label className="block text-sm font-medium text-gray-700 mb-2">Select Domain</label>
        <select className="input max-w-xs" value={selectedDomain || ''} onChange={e => setSelectedDomain(e.target.value || null)}>
          <option value="">Choose a domain…</option>
          {domains.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
        </select>
      </div>

      {selectedDomain && (
        <>
          <div className="flex justify-end">
            <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
              <Plus size={16} /> Add Record
            </button>
          </div>

          {showAdd && (
            <div className="card p-5">
              <h2 className="font-semibold mb-4">Add DNS Record</h2>
              <form onSubmit={e => { e.preventDefault(); addMutation.mutate({ ...form, ttl: parseInt(form.ttl), priority: form.priority ? parseInt(form.priority) : null }) }}
                className="grid grid-cols-2 gap-3">
                <input className="input" placeholder="Name (@ for root)" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required />
                <select className="input" value={form.record_type} onChange={e => setForm(f => ({ ...f, record_type: e.target.value }))}>
                  {['A','AAAA','CNAME','MX','TXT','NS','SRV','CAA'].map(t => <option key={t}>{t}</option>)}
                </select>
                <input className="input col-span-2" placeholder="Content / Value" value={form.content} onChange={e => setForm(f => ({ ...f, content: e.target.value }))} required />
                <input className="input" type="number" placeholder="TTL (seconds)" value={form.ttl} onChange={e => setForm(f => ({ ...f, ttl: e.target.value }))} />
                <input className="input" type="number" placeholder="Priority (MX only)" value={form.priority} onChange={e => setForm(f => ({ ...f, priority: e.target.value }))} />
                <div className="col-span-2 flex gap-2">
                  <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Add Record</button>
                  <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
                </div>
              </form>
            </div>
          )}

          <div className="card overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>{['Name','Type','Content','TTL',''].map((h,i) => (
                  <th key={i} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
                ))}</tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {records.length === 0 ? (
                  <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">No DNS records. Add your first record.</td></tr>
                ) : records.map(r => (
                  <tr key={r.id} className="hover:bg-gray-50">
                    <td className="px-5 py-3 font-mono text-gray-700">{r.name}</td>
                    <td className="px-5 py-3"><span className="bg-blue-50 text-blue-700 text-xs px-2 py-0.5 rounded font-mono">{r.record_type}</span></td>
                    <td className="px-5 py-3 font-mono text-gray-600 max-w-xs truncate">{r.content}</td>
                    <td className="px-5 py-3 text-gray-500">{r.ttl}s</td>
                    <td className="px-5 py-3">
                      <button onClick={() => deleteMutation.mutate(r.id)} className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
