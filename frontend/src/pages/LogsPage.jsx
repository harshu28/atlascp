import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import api from '../api/client'

export default function LogsPage() {
  const [logType, setLogType] = useState('nginx_access')
  const [lines, setLines] = useState(100)

  const { data, refetch } = useQuery({
    queryKey: ['logs', logType, lines],
    queryFn: () => api.get(`/logs/${logType}?lines=${lines}`).then(r => r.data),
  })

  const logTypes = [
    { id: 'nginx_access', label: 'Nginx Access' },
    { id: 'nginx_error', label: 'Nginx Error' },
    { id: 'mail', label: 'Mail Log' },
    { id: 'ftp', label: 'FTP Log' },
    { id: 'atlascp', label: 'Panel Log' },
  ]

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Logs</h1>
        <div className="flex gap-2">
          <select value={lines} onChange={e => setLines(e.target.value)}
            className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
            {[50, 100, 200, 500].map(n => <option key={n} value={n}>Last {n} lines</option>)}
          </select>
          <button onClick={refetch} className="bg-indigo-600 text-white px-4 py-2 rounded text-sm hover:bg-indigo-700">
            Refresh
          </button>
        </div>
      </div>

      <div className="flex gap-2 flex-wrap">
        {logTypes.map(t => (
          <button key={t.id} onClick={() => setLogType(t.id)}
            className={`px-3 py-1.5 rounded text-sm ${logType === t.id ? 'bg-indigo-600 text-white' : 'bg-gray-700 text-gray-300'}`}>
            {t.label}
          </button>
        ))}
      </div>

      <div className="bg-gray-900 rounded-lg p-4 font-mono text-xs text-green-400 overflow-auto max-h-[600px]">
        {data?.lines?.length ? (
          data.lines.map((line, i) => <div key={i} className="whitespace-pre-wrap break-all">{line}</div>)
        ) : (
          <p className="text-gray-500">No log entries found.</p>
        )}
      </div>
    </div>
  )
}
