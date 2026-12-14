import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../api/client'

export default function EasyApachePage() {
  const [selectedVersion, setSelectedVersion] = useState('')
  const [msg, setMsg] = useState('')

  const { data: versions, refetch: refetchVersions } = useQuery({
    queryKey: ['ea-php-versions'],
    queryFn: () => api.get('/easyapache/php-versions').then(r => r.data)
  })
  const { data: extensions } = useQuery({
    queryKey: ['ea-extensions', selectedVersion],
    queryFn: () => api.get(`/easyapache/extensions/${selectedVersion}`).then(r => r.data),
    enabled: !!selectedVersion
  })

  const installPHP = useMutation({
    mutationFn: (v) => api.get(`/php/install-version/${v}`),
    onSuccess: () => { setMsg('PHP version installed'); refetchVersions() }
  })

  const installExt = useMutation({
    mutationFn: (ext) => api.post('/easyapache/extensions/install', { php_version: selectedVersion, extension: ext }),
    onSuccess: (r) => setMsg(r.data?.message || 'Extension installed')
  })

  const PHP_CANDIDATES = ['7.4', '8.0', '8.1', '8.2', '8.3']

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">EasyApache — PHP Manager</h1>
      {msg && <p className="text-green-400 text-sm bg-green-900/20 rounded px-3 py-2">{msg}</p>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-gray-800 rounded-lg p-4 space-y-3">
          <h3 className="text-white font-semibold">Installed PHP Versions</h3>
          <div className="space-y-2">
            {PHP_CANDIDATES.map(v => {
              const installed = versions?.includes(v)
              return (
                <div key={v} className="flex items-center justify-between p-2 bg-gray-700 rounded">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${installed ? 'bg-green-400' : 'bg-gray-500'}`} />
                    <span className="text-white text-sm">PHP {v}</span>
                  </div>
                  {!installed && (
                    <button onClick={() => installPHP.mutate(v)}
                      className="text-xs bg-indigo-600 text-white px-3 py-1 rounded hover:bg-indigo-700">Install</button>
                  )}
                  {installed && (
                    <button onClick={() => setSelectedVersion(v)}
                      className={`text-xs px-3 py-1 rounded ${selectedVersion === v ? 'bg-indigo-600 text-white' : 'bg-gray-600 text-gray-300 hover:bg-gray-500'}`}>
                      Extensions
                    </button>
                  )}
                </div>
              )
            })}
          </div>
        </div>

        {selectedVersion && extensions && (
          <div className="bg-gray-800 rounded-lg p-4 space-y-3">
            <h3 className="text-white font-semibold">PHP {selectedVersion} Extensions</h3>
            <div className="space-y-1 max-h-80 overflow-y-auto">
              {Object.entries(extensions).map(([ext, info]) => (
                <div key={ext} className="flex items-center justify-between p-1.5 hover:bg-gray-700 rounded text-sm">
                  <div className="flex items-center gap-2">
                    <span className={`w-1.5 h-1.5 rounded-full ${info.enabled ? 'bg-green-400' : 'bg-gray-600'}`} />
                    <span className="text-gray-300">{ext}</span>
                  </div>
                  {!info.enabled && (
                    <button onClick={() => installExt.mutate(ext)}
                      className="text-xs text-indigo-400 hover:text-indigo-300">Install</button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
