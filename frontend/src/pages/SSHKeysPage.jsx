import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function SSHKeysPage() {
  const qc = useQueryClient()
  const [name, setName] = useState('')
  const [pubKey, setPubKey] = useState('')

  const { data: keys } = useQuery({
    queryKey: ['ssh-keys'],
    queryFn: () => api.get('/ssh-keys').then(r => r.data)
  })

  const add = useMutation({
    mutationFn: () => api.post('/ssh-keys', { name, public_key: pubKey }),
    onSuccess: () => { qc.invalidateQueries(['ssh-keys']); setName(''); setPubKey('') }
  })

  const del = useMutation({
    mutationFn: (id) => api.delete(`/ssh-keys/${id}`),
    onSuccess: () => qc.invalidateQueries(['ssh-keys'])
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">SSH Keys</h1>

      <div className="bg-gray-800 rounded-lg p-4 space-y-3">
        <h3 className="text-white font-semibold">Add SSH Key</h3>
        <input value={name} onChange={e => setName(e.target.value)} placeholder="Key name"
          className="w-full bg-gray-700 text-white rounded px-3 py-2" />
        <textarea value={pubKey} onChange={e => setPubKey(e.target.value)}
          placeholder="Paste your public key (ssh-rsa AAAA...)"
          className="w-full bg-gray-700 text-white rounded px-3 py-2 h-24 font-mono text-sm resize-none" />
        <button onClick={() => add.mutate()} disabled={!name || !pubKey}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50">
          Add Key
        </button>
      </div>

      <div className="bg-gray-800 rounded-lg overflow-hidden">
        <div className="p-4 border-b border-gray-700">
          <h3 className="text-white font-semibold">Authorized Keys</h3>
        </div>
        {keys?.length ? keys.map(k => (
          <div key={k.id} className="p-4 border-t border-gray-700 flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="text-white font-medium">{k.name}</p>
              <p className="text-gray-500 text-xs font-mono mt-1 truncate">{k.fingerprint || k.public_key?.slice(0, 60)}…</p>
            </div>
            <button onClick={() => del.mutate(k.id)} className="text-red-400 hover:text-red-300 text-sm flex-shrink-0">Remove</button>
          </div>
        )) : (
          <p className="p-6 text-center text-gray-500">No SSH keys</p>
        )}
      </div>
    </div>
  )
}
