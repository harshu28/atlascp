import { useQuery } from '@tanstack/react-query'
import { Globe, Mail, Database, FolderOpen, Shield, Clock } from 'lucide-react'
import api from '../api/client'
import StatCard from '../components/StatCard'

export default function Dashboard() {
  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: emails = [] }  = useQuery({ queryKey: ['emails'],  queryFn: () => api.get('/email/accounts').then(r => r.data) })
  const { data: dbs = [] }     = useQuery({ queryKey: ['dbs'],     queryFn: () => api.get('/databases').then(r => r.data) })
  const { data: ftps = [] }    = useQuery({ queryKey: ['ftps'],    queryFn: () => api.get('/ftp').then(r => r.data) })
  const { data: crons = [] }   = useQuery({ queryKey: ['crons'],   queryFn: () => api.get('/cron').then(r => r.data) })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 text-sm mt-1">Overview of your hosting resources</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard title="Domains"    value={domains.length} icon={Globe}      color="blue" />
        <StatCard title="Email Accs" value={emails.length}  icon={Mail}       color="green" />
        <StatCard title="Databases"  value={dbs.length}     icon={Database}   color="purple" />
        <StatCard title="FTP Accs"   value={ftps.length}    icon={FolderOpen} color="orange" />
        <StatCard title="Cron Jobs"  value={crons.length}   icon={Clock}      color="red" />
        <StatCard title="SSL Active" value={domains.filter(d => d.ssl_certificate?.is_active).length} icon={Shield} color="green" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="font-semibold text-gray-800 mb-4">Domains</h2>
          {domains.length === 0 ? (
            <p className="text-gray-400 text-sm">No domains added yet.</p>
          ) : (
            <div className="space-y-2">
              {domains.slice(0, 5).map(d => (
                <div key={d.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                  <span className="text-sm font-medium text-gray-700">{d.domain_name}</span>
                  <span className="text-xs text-gray-400">PHP {d.php_version}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5">
          <h2 className="font-semibold text-gray-800 mb-4">Email Accounts</h2>
          {emails.length === 0 ? (
            <p className="text-gray-400 text-sm">No email accounts yet.</p>
          ) : (
            <div className="space-y-2">
              {emails.slice(0, 5).map(e => (
                <div key={e.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                  <span className="text-sm font-medium text-gray-700">{e.local_part}</span>
                  <span className="text-xs text-gray-400">{e.quota_mb} MB</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
