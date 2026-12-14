import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function APITokensPage() {
  const qc = useQueryClient()
  const [name, setName] = useState('')
  const [expires, setExpires] = useState('')
  const [newToken, setNewToken] = useState(null)

  const { data: tokens } = useQuery({
    queryKey: ['api-tokens'],
    queryFn: () => api.get('/api-tokens').then(r => r.data)
  })

  const create = useMutation({
    mutationFn: () => api.post('/api-tokens', { name, expires_days: expires ? parseInt(expires) : null }),
    onSuccess: (r) => { setNewToken(r.data.token); setName(''); setExpires(''); qc.invalidateQueries(['api-tokens']) }
  })

  const revoke = useMutation({
    mutationFn: (id) => api.delete(`/api-tokens/${id}`),
    onSuccess: () => qc.invalidateQueries(['api-tokens'])
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">API Tokens</h1>

      {newToken && (
        <div className="bg-green-900 border border-green-600 rounded-lg p-4">
          <p className="text-green-300 font-semibold mb-2">Token created — save it now, it won't be shown again:</p>
          <code className="text-green-400 font-mono text-sm break-all">{newToken}</code>
          <button onClick={() => setNewToken(null)} className="mt-2 text-xs text-green-500 hover:text-green-400 block">Dismiss</button>
        </div>
      )}

      <div className="bg-gray-800 rounded-lg p-4 flex gap-2">
        <input value={name} onChange={e => setName(e.target.value)} placeholder="Token name"
          className="flex-1 bg-gray-700 text-white rounded px-3 py-2" />
        <input value={expires} onChange={e => setExpires(e.target.value)} placeholder="Expires (days, optional)"
          type="number" className="w-40 bg-gray-700 text-white rounded px-3 py-2" />
        <button onClick={() => create.mutate()} disabled={!name}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50">
          Create Token
        </button>
      </div>

      <div className="bg-gray-800 rounded-lg overflow-hidden">
        <table className="w-full text-sm text-gray-300">
          <thead className="bg-gray-700 text-xs uppercase">
            <tr>
              <th className="p-3 text-left">Name</th>
              <th className="p-3 text-left">Prefix</th>
              <th className="p-3 text-left">Expires</th>
              <th className="p-3 text-left">Last Used</th>
              <th className="p-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {tokens?.map(t => (
              <tr key={t.id} className="border-t border-gray-700">
                <td className="p-3">{t.name}</td>
                <td className="p-3 font-mono text-xs">{t.prefix}…</td>
                <td className="p-3">{t.expires_at ? new Date(t.expires_at).toLocaleDateString() : 'Never'}</td>
                <td className="p-3">{t.last_used_at ? new Date(t.last_used_at).toLocaleDateString() : '—'}</td>
                <td className="p-3 text-center">
                  <button onClick={() => revoke.mutate(t.id)} className="text-red-400 hover:text-red-300 text-xs">Revoke</button>
                </td>
              </tr>
            ))}
            {!tokens?.length && (
              <tr><td colSpan={5} className="p-6 text-center text-gray-500">No tokens</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
