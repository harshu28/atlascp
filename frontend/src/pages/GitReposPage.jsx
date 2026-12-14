import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function GitReposPage() {
  const qc = useQueryClient()
  const [domainId, setDomainId] = useState('')
  const [branch, setBranch] = useState('main')
  const [remoteUrl, setRemoteUrl] = useState('')
  const [deployMsg, setDeployMsg] = useState({})

  const { data: domains } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: repos } = useQuery({ queryKey: ['git-repos'], queryFn: () => api.get('/git').then(r => r.data) })

  const create = useMutation({
    mutationFn: () => api.post('/git', { domain_id: parseInt(domainId), branch, remote_url: remoteUrl || null }),
    onSuccess: () => { qc.invalidateQueries(['git-repos']); setDomainId(''); setRemoteUrl('') }
  })

  const deploy = useMutation({
    mutationFn: (id) => api.post(`/git/${id}/deploy`),
    onSuccess: (r, id) => setDeployMsg(p => ({...p, [id]: r.data?.message || 'Deployed!'}))
  })

  const del = useMutation({
    mutationFn: (id) => api.delete(`/git/${id}`),
    onSuccess: () => qc.invalidateQueries(['git-repos'])
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">Git Version Control</h1>

      <div className="bg-gray-800 rounded-lg p-4 space-y-3">
        <h3 className="text-white font-semibold">Add Repository</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <select value={domainId} onChange={e => setDomainId(e.target.value)}
            className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
            <option value="">Select domain</option>
            {domains?.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
          </select>
          <input value={branch} onChange={e => setBranch(e.target.value)} placeholder="Branch (main)"
            className="bg-gray-700 text-white rounded px-3 py-2 text-sm" />
          <input value={remoteUrl} onChange={e => setRemoteUrl(e.target.value)} placeholder="Remote URL (optional)"
            className="bg-gray-700 text-white rounded px-3 py-2 text-sm" />
        </div>
        <button onClick={() => create.mutate()} disabled={!domainId}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 text-sm disabled:opacity-50">
          {remoteUrl ? 'Clone Repository' : 'Init Bare Repository'}
        </button>
      </div>

      <div className="space-y-3">
        {repos?.map(r => (
          <div key={r.id} className="bg-gray-800 rounded-lg p-4">
            <div className="flex justify-between items-start">
              <div>
                <p className="text-white font-medium">{r.repo_path?.split('/').slice(-1)[0]}</p>
                <p className="text-gray-500 text-xs mt-1">Branch: {r.branch} · Deploy: {r.deploy_path}</p>
                {r.last_deploy_at && <p className="text-gray-600 text-xs mt-0.5">Last deploy: {new Date(r.last_deploy_at).toLocaleString()}</p>}
                {deployMsg[r.id] && <p className="text-green-400 text-xs mt-1">{deployMsg[r.id]}</p>}
              </div>
              <div className="flex gap-2">
                <button onClick={() => deploy.mutate(r.id)}
                  className="bg-green-600 text-white px-3 py-1.5 rounded text-xs hover:bg-green-700">Deploy</button>
                <button onClick={() => del.mutate(r.id)}
                  className="bg-red-600 text-white px-3 py-1.5 rounded text-xs hover:bg-red-700">Remove</button>
              </div>
            </div>
          </div>
        ))}
        {!repos?.length && <p className="text-center text-gray-500">No repositories</p>}
      </div>
    </div>
  )
}
