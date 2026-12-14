import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Database } from 'lucide-react'
import api from '../api/client'

export default function Databases() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ db_name: '', db_user: '', password: '' })

  const { data: dbs = [], isLoading } = useQuery({ queryKey: ['dbs'], queryFn: () => api.get('/databases').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/databases', data),
    onSuccess: () => { qc.invalidateQueries(['dbs']); setShowAdd(false); setForm({ db_name: '', db_user: '', password: '' }) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/databases/${id}`),
    onSuccess: () => qc.invalidateQueries(['dbs'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Databases</h1>
          <p className="text-gray-500 text-sm">MySQL / MariaDB databases</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> New Database
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Create Database</h2>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate(form) }} className="grid grid-cols-3 gap-3">
            <input className="input" placeholder="DB name (suffix)" value={form.db_name}
              onChange={e => setForm(f => ({ ...f, db_name: e.target.value }))} required />
            <input className="input" placeholder="DB user (suffix)" value={form.db_user}
              onChange={e => setForm(f => ({ ...f, db_user: e.target.value }))} required />
            <input className="input" type="password" placeholder="Password" value={form.password}
              onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required />
            <div className="col-span-3 flex gap-2">
              <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Create</button>
              <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
          {addMutation.error && <p className="text-red-600 text-sm mt-2">{addMutation.error.response?.data?.detail}</p>}
        </div>
      )}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>{['Database', 'User', 'Actions'].map(h => (
              <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? <tr><td colSpan={3} className="text-center px-5 py-8 text-gray-400">Loading…</td></tr>
            : dbs.length === 0 ? <tr><td colSpan={3} className="text-center px-5 py-8 text-gray-400">No databases yet.</td></tr>
            : dbs.map(d => (
              <tr key={d.id} className="hover:bg-gray-50">
                <td className="px-5 py-3">
                  <div className="flex items-center gap-2">
                    <Database size={14} className="text-purple-500" />
                    <span className="font-mono font-medium">{d.db_name}</span>
                  </div>
                </td>
                <td className="px-5 py-3 font-mono text-gray-600">{d.db_user}</td>
                <td className="px-5 py-3">
                  <button onClick={() => { if (confirm(`Delete ${d.db_name}?`)) deleteMutation.mutate(d.id) }}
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
