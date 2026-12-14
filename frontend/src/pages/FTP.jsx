import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Terminal } from 'lucide-react'
import api from '../api/client'

export default function FTP() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ domain_id: '', ftp_username: '', password: '', directory: '/' })

  const { data: accounts = [] } = useQuery({ queryKey: ['ftps'], queryFn: () => api.get('/ftp').then(r => r.data) })
  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/ftp', data),
    onSuccess: () => { qc.invalidateQueries(['ftps']); setShowAdd(false) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/ftp/${id}`),
    onSuccess: () => qc.invalidateQueries(['ftps'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">FTP Accounts</h1>
          <p className="text-gray-500 text-sm">Manage FTP / SFTP access</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> Add FTP Account
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Create FTP Account</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate({ ...form, domain_id: parseInt(form.domain_id) }) }}
            className="grid grid-cols-2 gap-3">
            <select className="input" value={form.domain_id} onChange={e => setForm(f => ({ ...f, domain_id: e.target.value }))} required>
              <option value="">Select domain…</option>
              {domains.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
            </select>
            <input className="input" placeholder="FTP username" value={form.ftp_username} onChange={e => setForm(f => ({ ...f, ftp_username: e.target.value }))} required />
            <input className="input" type="password" placeholder="Password" value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required />
            <input className="input" placeholder="Directory (/ for root)" value={form.directory} onChange={e => setForm(f => ({ ...f, directory: e.target.value }))} />
            <div className="col-span-2 flex gap-2">
              <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Create</button>
              <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>{['Username','Directory','Status','Actions'].map(h => (
              <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {accounts.length === 0
              ? <tr><td colSpan={4} className="px-5 py-8 text-center text-gray-400">No FTP accounts yet.</td></tr>
              : accounts.map(a => (
                <tr key={a.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3"><div className="flex items-center gap-2"><Terminal size={14} className="text-orange-500" /><span className="font-mono">{a.ftp_username}</span></div></td>
                  <td className="px-5 py-3 font-mono text-xs text-gray-500">{a.directory}</td>
                  <td className="px-5 py-3"><span className="bg-green-50 text-green-700 text-xs px-2 py-0.5 rounded">Active</span></td>
                  <td className="px-5 py-3">
                    <button onClick={() => deleteMutation.mutate(a.id)} className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50"><Trash2 size={14} /></button>
                  </td>
                </tr>
              ))
            }
          </tbody>
        </table>
      </div>
    </div>
  )
}
