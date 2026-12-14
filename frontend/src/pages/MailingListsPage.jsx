import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function MailingListsPage() {
  const qc = useQueryClient()
  const [domainId, setDomainId] = useState('')
  const [listName, setListName] = useState('')
  const [adminEmail, setAdminEmail] = useState('')
  const [selected, setSelected] = useState(null)
  const [memberEmail, setMemberEmail] = useState('')

  const { data: domains } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: lists } = useQuery({ queryKey: ['mailing-lists'], queryFn: () => api.get('/mailing-lists').then(r => r.data) })
  const { data: members } = useQuery({
    queryKey: ['ml-members', selected],
    queryFn: () => api.get(`/mailing-lists/${selected}/members`).then(r => r.data),
    enabled: !!selected
  })

  const create = useMutation({
    mutationFn: () => api.post('/mailing-lists', { domain_id: parseInt(domainId), list_name: listName, admin_email: adminEmail }),
    onSuccess: () => { qc.invalidateQueries(['mailing-lists']); setListName(''); setAdminEmail('') }
  })
  const del = useMutation({
    mutationFn: (id) => api.delete(`/mailing-lists/${id}`),
    onSuccess: () => { qc.invalidateQueries(['mailing-lists']); setSelected(null) }
  })
  const addMember = useMutation({
    mutationFn: () => api.post(`/mailing-lists/${selected}/members`, { email: memberEmail }),
    onSuccess: () => { qc.invalidateQueries(['ml-members', selected]); setMemberEmail('') }
  })
  const removeMember = useMutation({
    mutationFn: (email) => api.delete(`/mailing-lists/${selected}/members/${encodeURIComponent(email)}`),
    onSuccess: () => qc.invalidateQueries(['ml-members', selected])
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">Mailing Lists</h1>

      <div className="bg-gray-800 rounded-lg p-4 flex gap-2 flex-wrap">
        <select value={domainId} onChange={e => setDomainId(e.target.value)}
          className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
          <option value="">Select domain</option>
          {domains?.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
        </select>
        <input value={listName} onChange={e => setListName(e.target.value)} placeholder="List name"
          className="flex-1 bg-gray-700 text-white rounded px-3 py-2 text-sm" />
        <input value={adminEmail} onChange={e => setAdminEmail(e.target.value)} placeholder="Admin email"
          className="flex-1 bg-gray-700 text-white rounded px-3 py-2 text-sm" />
        <button onClick={() => create.mutate()} disabled={!domainId || !listName || !adminEmail}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 text-sm disabled:opacity-50">
          Create List
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-gray-800 rounded-lg overflow-hidden">
          <div className="p-3 bg-gray-700 text-xs font-semibold text-gray-300 uppercase">Lists</div>
          {lists?.map(l => (
            <div key={l.id} onClick={() => setSelected(l.id)}
              className={`p-3 border-t border-gray-700 cursor-pointer flex justify-between ${selected === l.id ? 'bg-indigo-900/30' : 'hover:bg-gray-700'}`}>
              <div>
                <p className="text-white text-sm">{l.list_email}</p>
                <p className="text-gray-500 text-xs">{l.policy}</p>
              </div>
              <button onClick={e => { e.stopPropagation(); del.mutate(l.id) }} className="text-red-400 text-xs">Delete</button>
            </div>
          ))}
        </div>

        {selected && (
          <div className="bg-gray-800 rounded-lg overflow-hidden">
            <div className="p-3 bg-gray-700 text-xs font-semibold text-gray-300 uppercase">Members</div>
            <div className="p-3 flex gap-2 border-b border-gray-700">
              <input value={memberEmail} onChange={e => setMemberEmail(e.target.value)} placeholder="Add email"
                className="flex-1 bg-gray-700 text-white rounded px-3 py-1.5 text-sm" />
              <button onClick={() => addMember.mutate()} className="bg-indigo-600 text-white px-3 py-1.5 rounded text-sm">Add</button>
            </div>
            {members?.map(m => (
              <div key={m} className="p-3 border-t border-gray-700 flex justify-between text-sm">
                <span className="text-gray-300">{m}</span>
                <button onClick={() => removeMember.mutate(m)} className="text-red-400 text-xs">Remove</button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
