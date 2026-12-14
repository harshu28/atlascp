import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, UserX, UserCheck, Users } from 'lucide-react'
import api from '../api/client'

export default function Accounts() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ username: '', email: '', password: '', full_name: '', role: 'user' })

  const { data: accounts = [], isLoading } = useQuery({ queryKey: ['accounts'], queryFn: () => api.get('/accounts').then(r => r.data) })
  const { data: packages = [] } = useQuery({ queryKey: ['packages'], queryFn: () => api.get('/packages').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/accounts', data),
    onSuccess: () => { qc.invalidateQueries(['accounts']); setShowAdd(false) }
  })
  const suspendMutation = useMutation({
    mutationFn: id => api.post(`/accounts/${id}/suspend`),
    onSuccess: () => qc.invalidateQueries(['accounts'])
  })
  const unsuspendMutation = useMutation({
    mutationFn: id => api.post(`/accounts/${id}/unsuspend`),
    onSuccess: () => qc.invalidateQueries(['accounts'])
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/accounts/${id}`),
    onSuccess: () => qc.invalidateQueries(['accounts'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Accounts</h1>
          <p className="text-gray-500 text-sm">Manage hosting accounts</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> New Account
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Create Account</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate(form) }} className="grid grid-cols-2 gap-3">
            <input className="input" placeholder="Username" value={form.username} onChange={e => setForm(f => ({ ...f, username: e.target.value }))} required />
            <input className="input" type="email" placeholder="Email" value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))} required />
            <input className="input" type="password" placeholder="Password" value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required />
            <input className="input" placeholder="Full Name (optional)" value={form.full_name} onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
            <select className="input" value={form.role} onChange={e => setForm(f => ({ ...f, role: e.target.value }))}>
              <option value="user">User</option>
              <option value="reseller">Reseller</option>
              <option value="admin">Admin</option>
            </select>
            <select className="input" value={form.package_id || ''} onChange={e => setForm(f => ({ ...f, package_id: e.target.value || null }))}>
              <option value="">No package</option>
              {packages.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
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
            <tr>{['Username','Email','Role','Status','Actions'].map(h => (
              <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">Loading…</td></tr>
            : accounts.map(a => (
              <tr key={a.id} className="hover:bg-gray-50">
                <td className="px-5 py-3 font-medium">{a.username}</td>
                <td className="px-5 py-3 text-gray-500">{a.email}</td>
                <td className="px-5 py-3"><span className="bg-atlas-50 text-atlas-700 text-xs px-2 py-0.5 rounded capitalize">{a.role}</span></td>
                <td className="px-5 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded ${a.is_suspended ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}`}>
                    {a.is_suspended ? 'Suspended' : 'Active'}
                  </span>
                </td>
                <td className="px-5 py-3 flex gap-1">
                  {a.is_suspended
                    ? <button onClick={() => unsuspendMutation.mutate(a.id)} className="p-1 text-green-600 hover:bg-green-50 rounded" title="Unsuspend"><UserCheck size={14} /></button>
                    : <button onClick={() => suspendMutation.mutate(a.id)} className="p-1 text-orange-500 hover:bg-orange-50 rounded" title="Suspend"><UserX size={14} /></button>}
                  <button onClick={() => { if (confirm('Delete account?')) deleteMutation.mutate(a.id) }}
                    className="p-1 text-red-500 hover:bg-red-50 rounded"><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
