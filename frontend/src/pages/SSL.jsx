import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Shield, ShieldCheck, ShieldOff } from 'lucide-react'
import api from '../api/client'

export default function SSL() {
  const qc = useQueryClient()
  const { data: domains = [], isLoading } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })

  const issueMutation = useMutation({
    mutationFn: id => api.post(`/ssl/${id}/issue`),
    onSuccess: () => qc.invalidateQueries(['domains'])
  })
  const revokeMutation = useMutation({
    mutationFn: id => api.delete(`/ssl/${id}/revoke`),
    onSuccess: () => qc.invalidateQueries(['domains'])
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">SSL Certificates</h1>
        <p className="text-gray-500 text-sm">Let's Encrypt SSL for your domains</p>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>{['Domain','SSL Status','Provider','Expires','Actions'].map(h => (
              <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">Loading…</td></tr>
            : domains.length === 0 ? <tr><td colSpan={5} className="px-5 py-8 text-center text-gray-400">Add domains first.</td></tr>
            : domains.map(d => {
              const ssl = d.ssl_certificate
              return (
                <tr key={d.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-medium text-gray-800">{d.domain_name}</td>
                  <td className="px-5 py-3">
                    {ssl?.is_active
                      ? <span className="flex items-center gap-1 text-green-700"><ShieldCheck size={14} /> Active</span>
                      : <span className="flex items-center gap-1 text-gray-400"><ShieldOff size={14} /> None</span>}
                  </td>
                  <td className="px-5 py-3 text-gray-500 capitalize">{ssl?.provider || '—'}</td>
                  <td className="px-5 py-3 text-gray-500">{ssl?.expires_at ? new Date(ssl.expires_at).toLocaleDateString() : '—'}</td>
                  <td className="px-5 py-3 flex gap-2">
                    {!ssl?.is_active ? (
                      <button className="btn-primary text-xs py-1" onClick={() => issueMutation.mutate(d.id)} disabled={issueMutation.isPending}>
                        Issue SSL
                      </button>
                    ) : (
                      <button className="btn-danger text-xs py-1" onClick={() => { if (confirm('Revoke SSL?')) revokeMutation.mutate(d.id) }}>
                        Revoke
                      </button>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
