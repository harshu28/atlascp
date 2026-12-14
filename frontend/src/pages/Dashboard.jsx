import { useQuery } from '@tanstack/react-query'
import { Globe, Mail, Database, FolderOpen, Shield, Clock, Plus, ExternalLink, ArrowRight, Server, Package } from 'lucide-react'
import { useNavigate, Link } from 'react-router-dom'
import api from '../api/client'
import { useAuthStore } from '../store/authStore'

function QuickAction({ icon: Icon, label, to, color = 'blue' }) {
  return (
    <Link to={to} className={`flex flex-col items-center gap-2 p-4 rounded-xl border border-gray-200 hover:border-${color}-300 hover:bg-${color}-50 transition-colors group`}>
      <div className={`w-10 h-10 rounded-lg bg-${color}-100 flex items-center justify-center group-hover:bg-${color}-200 transition-colors`}>
        <Icon size={20} className={`text-${color}-600`} />
      </div>
      <span className="text-xs font-medium text-gray-700">{label}</span>
    </Link>
  )
}

function StatCard({ title, value, icon: Icon, color }) {
  const colors = {
    blue:   { bg: 'bg-blue-50',   text: 'text-blue-600',   border: 'border-blue-100' },
    green:  { bg: 'bg-green-50',  text: 'text-green-600',  border: 'border-green-100' },
    purple: { bg: 'bg-purple-50', text: 'text-purple-600', border: 'border-purple-100' },
    orange: { bg: 'bg-orange-50', text: 'text-orange-600', border: 'border-orange-100' },
    red:    { bg: 'bg-red-50',    text: 'text-red-600',    border: 'border-red-100' },
  }
  const c = colors[color] || colors.blue
  return (
    <div className={`rounded-xl border p-4 flex items-center gap-3 ${c.border} bg-white`}>
      <div className={`w-10 h-10 rounded-lg ${c.bg} flex items-center justify-center`}>
        <Icon size={20} className={c.text} />
      </div>
      <div>
        <div className="text-2xl font-bold text-gray-900">{value}</div>
        <div className="text-xs text-gray-500">{title}</div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const user = useAuthStore(s => s.user)
  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })
  const { data: emails = [] }  = useQuery({ queryKey: ['emails'],  queryFn: () => api.get('/email/accounts').then(r => r.data) })
  const { data: dbs = [] }     = useQuery({ queryKey: ['dbs'],     queryFn: () => api.get('/databases').then(r => r.data) })
  const { data: ftps = [] }    = useQuery({ queryKey: ['ftps'],    queryFn: () => api.get('/ftp').then(r => r.data) })
  const { data: crons = [] }   = useQuery({ queryKey: ['crons'],   queryFn: () => api.get('/cron').then(r => r.data) })

  const isNewUser = domains.length === 0 && emails.length === 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome{user?.username ? `, ${user.username}` : ''} 👋
        </h1>
        <p className="text-gray-500 text-sm mt-1">AtlasCP Control Panel — Your hosting dashboard</p>
      </div>

      {/* Getting started — only shown until first domain is added */}
      {isNewUser && (
        <div className="bg-gradient-to-r from-blue-600 to-blue-700 rounded-xl p-5 text-white">
          <h2 className="font-bold text-lg mb-1">Get started in 3 steps</h2>
          <p className="text-blue-100 text-sm mb-4">Your hosting environment is ready. Here's how to launch your first site:</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {[
              { n: '1', title: 'Add a domain', desc: 'Go to Domains → Add Domain. Nginx vhost and web root are created automatically.', to: '/domains' },
              { n: '2', title: 'Install WordPress', desc: 'Go to App Installer → Install WordPress on your domain with one click.', to: '/apps' },
              { n: '3', title: 'Set up email', desc: 'Go to Email → Add Account. Use the connection instructions shown for your mail client.', to: '/email' },
            ].map(step => (
              <Link key={step.n} to={step.to}
                className="bg-white/10 hover:bg-white/20 rounded-lg p-4 transition-colors block">
                <div className="w-7 h-7 bg-white/30 rounded-full flex items-center justify-center text-sm font-bold mb-2">{step.n}</div>
                <div className="font-semibold text-sm mb-1">{step.title}</div>
                <div className="text-xs text-blue-100">{step.desc}</div>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <StatCard title="Domains"    value={domains.length} icon={Globe}      color="blue" />
        <StatCard title="Email Accs" value={emails.length}  icon={Mail}       color="green" />
        <StatCard title="Databases"  value={dbs.length}     icon={Database}   color="purple" />
        <StatCard title="FTP Accs"   value={ftps.length}    icon={FolderOpen} color="orange" />
        <StatCard title="Cron Jobs"  value={crons.length}   icon={Clock}      color="red" />
        <StatCard title="SSL Active" value={domains.filter(d => d.ssl_certificate?.is_active).length} icon={Shield} color="green" />
      </div>

      {/* Quick actions */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Quick Actions</h2>
        <div className="grid grid-cols-3 md:grid-cols-6 gap-3">
          <QuickAction icon={Globe}    label="Add Domain"   to="/domains"   color="blue" />
          <QuickAction icon={Mail}     label="Add Email"    to="/email"     color="green" />
          <QuickAction icon={Database} label="New Database" to="/databases" color="purple" />
          <QuickAction icon={Package}  label="Install App"  to="/apps"      color="orange" />
          <QuickAction icon={Shield}   label="SSL / HTTPS"  to="/ssl"       color="red" />
          <QuickAction icon={FolderOpen} label="File Manager" to="/files"   color="gray" />
        </div>
      </div>

      {/* Webmail + phpMyAdmin quick links */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer"
          className="card p-4 flex items-center gap-4 hover:shadow-md transition-shadow group">
          <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center group-hover:bg-blue-200 transition-colors">
            <Mail size={22} className="text-blue-600" />
          </div>
          <div className="flex-1">
            <div className="font-semibold text-gray-900">Roundcube Webmail</div>
            <div className="text-sm text-gray-500">Access your email in the browser</div>
          </div>
          <ExternalLink size={16} className="text-gray-400 group-hover:text-blue-500 transition-colors" />
        </a>
        <a href="http://89.144.15.26/phpmyadmin" target="_blank" rel="noreferrer"
          className="card p-4 flex items-center gap-4 hover:shadow-md transition-shadow group">
          <div className="w-12 h-12 bg-orange-100 rounded-xl flex items-center justify-center group-hover:bg-orange-200 transition-colors">
            <Database size={22} className="text-orange-600" />
          </div>
          <div className="flex-1">
            <div className="font-semibold text-gray-900">phpMyAdmin</div>
            <div className="text-sm text-gray-500">Manage MySQL databases visually</div>
          </div>
          <ExternalLink size={16} className="text-gray-400 group-hover:text-orange-500 transition-colors" />
        </a>
      </div>

      {/* Domain and email lists */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-800">Your Domains</h2>
            <Link to="/domains" className="text-xs text-blue-600 hover:underline flex items-center gap-1">
              View all <ArrowRight size={12} />
            </Link>
          </div>
          {domains.length === 0 ? (
            <div className="text-center py-6">
              <Globe size={32} className="mx-auto mb-2 text-gray-300" />
              <p className="text-gray-400 text-sm">No domains added yet</p>
              <Link to="/domains" className="btn-primary text-xs mt-3 inline-flex items-center gap-1">
                <Plus size={12} /> Add your first domain
              </Link>
            </div>
          ) : (
            <div className="space-y-1">
              {domains.slice(0, 6).map(d => (
                <div key={d.id} className="flex items-center justify-between py-2 px-2 rounded-lg hover:bg-gray-50">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-green-400" />
                    <span className="text-sm font-medium text-gray-700">{d.domain_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-gray-400">PHP {d.php_version || '8.1'}</span>
                    <a href={`http://${d.domain_name}`} target="_blank" rel="noreferrer"
                      className="text-gray-400 hover:text-blue-500"><ExternalLink size={12} /></a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-800">Email Accounts</h2>
            <Link to="/email" className="text-xs text-blue-600 hover:underline flex items-center gap-1">
              View all <ArrowRight size={12} />
            </Link>
          </div>
          {emails.length === 0 ? (
            <div className="text-center py-6">
              <Mail size={32} className="mx-auto mb-2 text-gray-300" />
              <p className="text-gray-400 text-sm">No email accounts yet</p>
              <Link to="/email" className="btn-primary text-xs mt-3 inline-flex items-center gap-1">
                <Plus size={12} /> Create email account
              </Link>
            </div>
          ) : (
            <div className="space-y-1">
              {emails.slice(0, 6).map(e => (
                <div key={e.id} className="flex items-center justify-between py-2 px-2 rounded-lg hover:bg-gray-50">
                  <span className="text-sm font-medium text-gray-700">{e.local_part}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-gray-400">{e.quota_mb} MB</span>
                    <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer"
                      className="text-gray-400 hover:text-blue-500" title="Open Webmail"><ExternalLink size={12} /></a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
