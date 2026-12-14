import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, UserX, UserCheck, Users, LogIn } from 'lucide-react'
import api from '../api/client'
import { useAuthStore } from '../store/authStore'
import { useNavigate } from 'react-router-dom'

export default function Accounts() {
  const qc = useQueryClient()
  const navigate = useNavigate()
  const setAuth = useAuthStore(s => s.setAuth)
  const currentUser = useAuthStore(s => s.user)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ username: '', email: '', password: '', full_name: '', role: 'user' })

  const { data: accounts = [], isLoading } = useQuery({ queryKey: ['accounts'], queryFn: () => api.get('/accounts').then(r => r.data) })
  const { data: packages = [] } = useQuery({ queryKey: ['packages'], queryFn: () => api.get('/packages').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/accounts', data),
    onSuccess: () => { qc.invalidateQueries(['accounts']); setShowAdd(false); setForm({ username: '', email: '', password: '', full_name: '', role: 'user' }) }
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
  const loginAsMutation = useMutation({
    mutationFn: id => api.post(`/accounts/${id}/login-as`),
    onSuccess: (res) => {
      const { access_token, username, role } = res.data
      // Store original admin session so we can return
      sessionStorage.setItem('admin_token', api.defaults.headers.common['Authorization']?.replace('Bearer ', '') || '')
      sessionStorage.setItem('admin_user', JSON.stringify(currentUser))
      // Switch to impersonated user
      setAuth(access_token, { username, role })
      api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
      navigate('/dashboard')
    }
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Accounts</h1>
          <p className="text-gray-500 text-sm">Manage hosting accounts — click <LogIn size={12} className="inline" /> to login as any user</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> New Account
        </button>
      </div>

      {/* Return-to-admin banner */}
      {sessionStorage.getItem('admin_token') && (
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-3 flex items-center justify-between">
          <span className="text-sm text-amber-800">You are viewing this panel as another user.</span>
          <button className="btn-primary text-xs py-1 px-3" onClick={() => {
            const tok = sessionStorage.getItem('admin_token')
            const user = JSON.parse(sessionStorage.getItem('admin_user') || '{}')
            setAuth(tok, user)
            api.defaults.headers.common['Authorization'] = `Bearer ${tok}`
            sessionStorage.removeItem('admin_token')
            sessionStorage.removeItem('admin_user')
            navigate('/accounts')
          }}>Return to Admin</button>
        </div>
      )}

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
            <tr>{['Username', 'Email', 'Role', 'Status', 'Actions'].map(h => (
              <th key={h} className="text-left px-4 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">Loading…</td></tr>
            ) : accounts.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">No accounts yet. Click "New Account" to create one.</td></tr>
            ) : accounts.map(a => (
              <tr key={a.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 font-medium">{a.username}</td>
                <td className="px-4 py-3 text-gray-500">{a.email}</td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded capitalize font-medium ${
                    a.role === 'admin' ? 'bg-red-100 text-red-700' :
                    a.role === 'reseller' ? 'bg-purple-100 text-purple-700' :
                    'bg-blue-50 text-blue-700'}`}>{a.role}</span>
                </td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded ${a.is_suspended ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}`}>
                    {a.is_suspended ? 'Suspended' : 'Active'}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-1">
                    {a.id !== currentUser?.id && (
                      <button onClick={() => { if (confirm(`Login as "${a.username}"?`)) loginAsMutation.mutate(a.id) }}
                        className="p-1 text-blue-500 hover:bg-blue-50 rounded" title="Login as this user">
                        <LogIn size={14} />
                      </button>
                    )}
                    {a.is_suspended
                      ? <button onClick={() => unsuspendMutation.mutate(a.id)} className="p-1 text-green-600 hover:bg-green-50 rounded" title="Unsuspend"><UserCheck size={14} /></button>
                      : <button onClick={() => suspendMutation.mutate(a.id)} className="p-1 text-orange-500 hover:bg-orange-50 rounded" title="Suspend"><UserX size={14} /></button>}
                    <button onClick={() => { if (confirm(`Delete account "${a.username}"?`)) deleteMutation.mutate(a.id) }}
                      className="p-1 text-red-500 hover:bg-red-50 rounded" title="Delete"><Trash2 size={14} /></button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
