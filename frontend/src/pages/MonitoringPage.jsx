import { useQuery } from '@tanstack/react-query'
import api from '../api/client'

function StatBar({ label, value, max, unit }) {
  const pct = Math.min((value / max) * 100, 100)
  const color = pct > 90 ? 'bg-red-500' : pct > 70 ? 'bg-yellow-500' : 'bg-green-500'
  return (
    <div>
      <div className="flex justify-between text-sm text-gray-400 mb-1">
        <span>{label}</span><span>{value}{unit} / {max}{unit}</span>
      </div>
      <div className="w-full bg-gray-700 rounded-full h-2">
        <div className={`h-2 rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function MonitoringPage() {
  const { data: stats } = useQuery({
    queryKey: ['system-stats'],
    queryFn: () => api.get('/monitoring/stats').then(r => r.data),
    refetchInterval: 5000,
  })
  const { data: processes } = useQuery({
    queryKey: ['processes'],
    queryFn: () => api.get('/monitoring/processes').then(r => r.data),
    refetchInterval: 10000,
  })
  const { data: services } = useQuery({
    queryKey: ['services'],
    queryFn: () => api.get('/monitoring/services').then(r => r.data),
    refetchInterval: 15000,
  })

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold text-white">System Monitoring</h1>

      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-gray-800 rounded-lg p-4 space-y-3">
            <h3 className="text-white font-semibold">Resources</h3>
            <StatBar label="CPU" value={stats.cpu?.percent?.toFixed(1) ?? 0} max={100} unit="%" />
            <StatBar label="Memory" value={((stats.memory?.used ?? 0) / 1073741824).toFixed(1)} max={((stats.memory?.total ?? 1) / 1073741824).toFixed(1)} unit=" GB" />
            <StatBar label="Swap" value={((stats.memory?.swap_used ?? 0) / 1073741824).toFixed(1)} max={((stats.memory?.swap_total ?? 1) / 1073741824).toFixed(1)} unit=" GB" />
          </div>

          <div className="bg-gray-800 rounded-lg p-4 space-y-3">
            <h3 className="text-white font-semibold">Disk Usage</h3>
            {stats.disk?.map((d, i) => (
              <StatBar key={i} label={d.mountpoint} value={(d.used / 1073741824).toFixed(1)} max={(d.total / 1073741824).toFixed(1)} unit=" GB" />
            ))}
          </div>
        </div>
      )}

      <div className="bg-gray-800 rounded-lg p-4">
        <h3 className="text-white font-semibold mb-3">Services</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {services?.map(s => (
            <div key={s.name} className="flex items-center gap-2 text-sm">
              <span className={`w-2 h-2 rounded-full ${s.active ? 'bg-green-400' : 'bg-red-400'}`} />
              <span className="text-gray-300">{s.name}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg overflow-hidden">
        <div className="p-4 border-b border-gray-700">
          <h3 className="text-white font-semibold">Top Processes</h3>
        </div>
        <table className="w-full text-sm text-gray-300">
          <thead className="bg-gray-700 text-xs uppercase">
            <tr>
              <th className="p-3 text-left">PID</th>
              <th className="p-3 text-left">Name</th>
              <th className="p-3 text-right">CPU%</th>
              <th className="p-3 text-right">MEM%</th>
            </tr>
          </thead>
          <tbody>
            {processes?.slice(0, 20).map(p => (
              <tr key={p.pid} className="border-t border-gray-700">
                <td className="p-3 font-mono text-xs">{p.pid}</td>
                <td className="p-3">{p.name}</td>
                <td className="p-3 text-right">{p.cpu_percent?.toFixed(1)}%</td>
                <td className="p-3 text-right">{p.memory_percent?.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
