import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function SecurityPage() {
  const qc = useQueryClient()
  const [ip, setIp] = useState('')
  const [reason, setReason] = useState('')
  const [tab, setTab] = useState('ip')

  const { data: blockedIPs } = useQuery({ queryKey: ['blocked-ips'], queryFn: () => api.get('/security/ip-blocks').then(r => r.data) })
  const { data: fail2banStatus } = useQuery({ queryKey: ['fail2ban'], queryFn: () => api.get('/security/fail2ban/status').then(r => r.data) })

  const blockIP = useMutation({
    mutationFn: (data) => api.post('/security/ip-blocks', data),
    onSuccess: () => { qc.invalidateQueries(['blocked-ips']); setIp(''); setReason('') }
  })
  const unblockIP = useMutation({
    mutationFn: (id) => api.delete(`/security/ip-blocks/${id}`),
    onSuccess: () => qc.invalidateQueries(['blocked-ips'])
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">Security</h1>
      <div className="flex gap-2">
        {['ip', 'fail2ban', 'modsec'].map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-2 rounded ${tab === t ? 'bg-indigo-600 text-white' : 'bg-gray-700 text-gray-300'}`}>
            {t === 'ip' ? 'IP Blocker' : t === 'fail2ban' ? 'Fail2Ban' : 'ModSecurity'}
          </button>
        ))}
      </div>

      {tab === 'ip' && (
        <div className="space-y-4">
          <div className="bg-gray-800 rounded-lg p-4 flex gap-2">
            <input value={ip} onChange={e => setIp(e.target.value)} placeholder="IP address"
              className="flex-1 bg-gray-700 text-white rounded px-3 py-2" />
            <input value={reason} onChange={e => setReason(e.target.value)} placeholder="Reason (optional)"
              className="flex-1 bg-gray-700 text-white rounded px-3 py-2" />
            <button onClick={() => blockIP.mutate({ ip_address: ip, reason })}
              className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700">Block IP</button>
          </div>
          <div className="bg-gray-800 rounded-lg overflow-hidden">
            <table className="w-full text-sm text-gray-300">
              <thead className="bg-gray-700 text-xs uppercase">
                <tr><th className="p-3 text-left">IP</th><th className="p-3 text-left">Reason</th><th className="p-3">Actions</th></tr>
              </thead>
              <tbody>{blockedIPs?.map(b => (
                <tr key={b.id} className="border-t border-gray-700">
                  <td className="p-3 font-mono">{b.ip_address}</td>
                  <td className="p-3">{b.reason || '—'}</td>
                  <td className="p-3 text-center">
                    <button onClick={() => unblockIP.mutate(b.id)} className="text-red-400 hover:text-red-300 text-xs">Unblock</button>
                  </td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'fail2ban' && (
        <div className="bg-gray-800 rounded-lg p-4">
          <h3 className="text-white font-semibold mb-3">Fail2Ban Status</h3>
          {fail2banStatus ? (
            <div className="space-y-2">
              {Object.entries(fail2banStatus).map(([k, v]) => (
                <div key={k} className="flex justify-between text-sm">
                  <span className="text-gray-400">{k}</span>
                  <span className="text-white">{String(v)}</span>
                </div>
              ))}
            </div>
          ) : <p className="text-gray-400">Loading...</p>}
        </div>
      )}

      {tab === 'modsec' && (
        <div className="bg-gray-800 rounded-lg p-4">
          <h3 className="text-white font-semibold mb-3">ModSecurity</h3>
          <p className="text-gray-400 text-sm">ModSecurity WAF management — enable/disable per domain and manage OWASP CRS rules.</p>
          <button className="mt-3 bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 text-sm">
            Check Status
          </button>
        </div>
      )}
    </div>
  )
}
