import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../api/client'

export default function PHPSettingsPage() {
  const [domainId, setDomainId] = useState('')
  const [phpVersion, setPhpVersion] = useState('8.2')
  const [ini, setIni] = useState({ memory_limit: '256M', max_execution_time: '60', upload_max_filesize: '64M', post_max_size: '64M' })
  const [msg, setMsg] = useState('')

  const { data: domains } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: versions } = useQuery({ queryKey: ['php-versions'], queryFn: () => api.get('/php/versions').then(r => r.data) })

  const save = useMutation({
    mutationFn: () => api.post('/php/domain-ini', { domain_id: parseInt(domainId), php_version: phpVersion, settings: ini }),
    onSuccess: () => setMsg('PHP settings saved')
  })

  const PHP_VERSIONS = versions || ['7.4', '8.0', '8.1', '8.2', '8.3']

  return (
    <div className="p-6 space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold text-white">PHP Settings</h1>

      <div className="bg-gray-800 rounded-lg p-4 space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">Domain</label>
            <select value={domainId} onChange={e => setDomainId(e.target.value)}
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm">
              <option value="">Select domain</option>
              {domains?.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">PHP Version</label>
            <select value={phpVersion} onChange={e => setPhpVersion(e.target.value)}
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm">
              {PHP_VERSIONS.map(v => <option key={v} value={v}>{v}</option>)}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          {Object.entries(ini).map(([key, val]) => (
            <div key={key}>
              <label className="block text-xs text-gray-400 mb-1">{key}</label>
              <input value={val} onChange={e => setIni(p => ({...p, [key]: e.target.value}))}
                className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm" />
            </div>
          ))}
        </div>

        {msg && <p className="text-green-400 text-sm">{msg}</p>}
        <button onClick={() => save.mutate()} disabled={!domainId}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50 text-sm">
          Save Settings
        </button>
      </div>
    </div>
  )
}
