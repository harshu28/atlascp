import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Clock } from 'lucide-react'
import api from '../api/client'

const PRESETS = [
  { label: 'Every minute',      value: '* * * * *' },
  { label: 'Every hour',        value: '0 * * * *' },
  { label: 'Every day (midnight)', value: '0 0 * * *' },
  { label: 'Every Sunday',      value: '0 0 * * 0' },
  { label: 'Every month (1st)', value: '0 0 1 * *' },
]

export default function CronJobs() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ command: '', minute: '0', hour: '0', day_of_month: '*', month: '*', day_of_week: '*', comment: '' })

  const { data: jobs = [] } = useQuery({ queryKey: ['crons'], queryFn: () => api.get('/cron').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/cron', data),
    onSuccess: () => { qc.invalidateQueries(['crons']); setShowAdd(false) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/cron/${id}`),
    onSuccess: () => qc.invalidateQueries(['crons'])
  })

  const applyPreset = preset => {
    const parts = preset.split(' ')
    setForm(f => ({ ...f, minute: parts[0], hour: parts[1], day_of_month: parts[2], month: parts[3], day_of_week: parts[4] }))
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Cron Jobs</h1>
          <p className="text-gray-500 text-sm">Scheduled tasks</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
          <Plus size={16} /> Add Cron Job
        </button>
      </div>

      {showAdd && (
        <div className="card p-5">
          <h2 className="font-semibold mb-3">New Cron Job</h2>
          <div className="flex gap-2 mb-4 flex-wrap">
            {PRESETS.map(p => (
              <button key={p.label} type="button" onClick={() => applyPreset(p.value)}
                className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1 rounded-full">{p.label}</button>
            ))}
          </div>
          <form onSubmit={e => { e.preventDefault(); addMutation.mutate(form) }} className="space-y-3">
            <div className="grid grid-cols-5 gap-2">
              {[['minute','Minute'],['hour','Hour'],['day_of_month','Day'],['month','Month'],['day_of_week','Weekday']].map(([k,l]) => (
                <div key={k}>
                  <label className="text-xs text-gray-500 mb-1 block">{l}</label>
                  <input className="input text-center font-mono" value={form[k]} onChange={e => setForm(f => ({ ...f, [k]: e.target.value }))} />
                </div>
              ))}
            </div>
            <input className="input font-mono" placeholder="/usr/bin/php /var/www/example.com/cron.php" value={form.command}
              onChange={e => setForm(f => ({ ...f, command: e.target.value }))} required />
            <input className="input" placeholder="Comment (optional)" value={form.comment}
              onChange={e => setForm(f => ({ ...f, comment: e.target.value }))} />
            <div className="flex gap-2">
              <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Save</button>
              <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>{['Schedule','Command','Comment',''].map((h,i) => (
              <th key={i} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {jobs.length === 0
              ? <tr><td colSpan={4} className="px-5 py-8 text-center text-gray-400">No cron jobs yet.</td></tr>
              : jobs.map(j => (
                <tr key={j.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3"><span className="font-mono text-xs bg-gray-100 px-2 py-1 rounded">{j.minute} {j.hour} {j.day_of_month} {j.month} {j.day_of_week}</span></td>
                  <td className="px-5 py-3 font-mono text-xs text-gray-700 max-w-xs truncate">{j.command}</td>
                  <td className="px-5 py-3 text-gray-500 text-xs">{j.comment || '—'}</td>
                  <td className="px-5 py-3">
                    <button onClick={() => deleteMutation.mutate(j.id)} className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50"><Trash2 size={14} /></button>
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
