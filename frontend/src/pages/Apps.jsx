import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Package, ExternalLink, Globe, CheckCircle, Loader2 } from 'lucide-react'
import api from '../api/client'

const APP_TYPES = [
  { value: 'wordpress', label: 'WordPress', icon: '🟦', desc: 'Most popular CMS, blogs and business sites' },
  { value: 'drupal',    label: 'Drupal',    icon: '💧', desc: 'Enterprise content management' },
  { value: 'joomla',   label: 'Joomla',    icon: '🔵', desc: 'Flexible CMS for any website' },
]

function InstallModal({ domains, onClose, onInstalled }) {
  const [step, setStep] = useState('form')
  const [result, setResult] = useState(null)
  const [form, setForm] = useState({
    app_type: 'wordpress',
    domain_id: '',
    site_title: '',
    admin_user: 'admin',
    admin_email: '',
  })

  const installMutation = useMutation({
    mutationFn: data => api.post('/apps/install', data),
    onSuccess: res => {
      setResult(res.data)
      setStep('done')
      onInstalled?.()
    },
    onError: () => setStep('form'),
  })

  const submit = e => {
    e.preventDefault()
    setStep('installing')
    installMutation.mutate({ ...form, domain_id: parseInt(form.domain_id) })
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg">
        <div className="p-5 border-b flex items-center gap-3">
          <Package size={20} className="text-blue-600" />
          <h2 className="font-semibold text-lg">Install Application</h2>
        </div>

        {step === 'form' && (
          <form onSubmit={submit} className="p-5 space-y-4">
            <div className="grid grid-cols-3 gap-2">
              {APP_TYPES.map(a => (
                <button key={a.value} type="button"
                  onClick={() => setForm(f => ({ ...f, app_type: a.value }))}
                  className={`border-2 rounded-xl p-3 text-left transition-all ${
                    form.app_type === a.value ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-gray-300'}`}>
                  <div className="text-2xl mb-1">{a.icon}</div>
                  <div className="font-semibold text-sm">{a.label}</div>
                  <div className="text-xs text-gray-400 mt-0.5 leading-tight">{a.desc}</div>
                </button>
              ))}
            </div>

            <div>
              <label className="text-xs font-medium text-gray-500 block mb-1">Install on domain</label>
              <select className="input" required value={form.domain_id} onChange={e => setForm(f => ({ ...f, domain_id: e.target.value }))}>
                <option value="">Select domain…</option>
                {domains.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-gray-500 block mb-1">Site title</label>
                <input className="input" placeholder="My Website" value={form.site_title}
                  onChange={e => setForm(f => ({ ...f, site_title: e.target.value }))} required />
              </div>
              <div>
                <label className="text-xs font-medium text-gray-500 block mb-1">Admin username</label>
                <input className="input" value={form.admin_user}
                  onChange={e => setForm(f => ({ ...f, admin_user: e.target.value }))} required />
              </div>
            </div>

            <div>
              <label className="text-xs font-medium text-gray-500 block mb-1">Admin email</label>
              <input className="input" type="email" placeholder="you@example.com" value={form.admin_email}
                onChange={e => setForm(f => ({ ...f, admin_email: e.target.value }))} required />
            </div>

            {installMutation.isError && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
                {installMutation.error.response?.data?.detail || 'Installation failed'}
              </div>
            )}

            <div className="flex justify-end gap-3 pt-2 border-t">
              <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
              <button type="submit" className="btn-primary">Install Now</button>
            </div>
          </form>
        )}

        {step === 'installing' && (
          <div className="p-10 text-center">
            <Loader2 size={40} className="mx-auto mb-4 text-blue-500 animate-spin" />
            <p className="font-semibold text-gray-900 mb-1">Installing…</p>
            <p className="text-sm text-gray-400">This takes 30–90 seconds. Please wait.</p>
          </div>
        )}

        {step === 'done' && result && (
          <div className="p-5">
            <div className="flex items-center gap-3 mb-4">
              <CheckCircle size={24} className="text-green-500" />
              <div>
                <div className="font-semibold text-gray-900">Installation complete!</div>
                <div className="text-sm text-gray-500">{result.app_type} is live on {result.domain}</div>
              </div>
            </div>

            <div className="bg-gray-50 rounded-xl border border-gray-200 p-4 space-y-2 mb-4">
              <div className="font-medium text-sm text-gray-700 mb-2">Login credentials — save these now</div>
              {[
                ['Site URL', result.site_url],
                ['Admin Panel', result.admin_url],
                ['Username', result.admin_user],
                ['Password', result.admin_password],
              ].map(([label, val]) => (
                <div key={label} className="flex justify-between items-center py-1.5 border-b border-gray-100 last:border-0">
                  <span className="text-xs text-gray-500">{label}</span>
                  <div className="flex items-center gap-2">
                    <code className="text-xs font-mono text-gray-900 bg-white px-2 py-0.5 rounded border border-gray-200">{val}</code>
                    <button onClick={() => navigator.clipboard.writeText(val)}
                      className="text-xs text-gray-400 hover:text-gray-600">Copy</button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex gap-3">
              <a href={result.site_url} target="_blank" rel="noreferrer"
                className="btn-secondary flex items-center gap-2 flex-1 justify-center">
                <Globe size={14} /> Visit Site
              </a>
              <a href={result.admin_url} target="_blank" rel="noreferrer"
                className="btn-primary flex items-center gap-2 flex-1 justify-center">
                <ExternalLink size={14} /> Open Admin
              </a>
            </div>
            <button className="btn-secondary w-full mt-2" onClick={onClose}>Close</button>
          </div>
        )}
      </div>
    </div>
  )
}

export default function Apps() {
  const qc = useQueryClient()
  const [showInstall, setShowInstall] = useState(false)

  const { data: installedApps = [], isLoading } = useQuery({
    queryKey: ['installed-apps'],
    queryFn: () => api.get('/apps').then(r => r.data)
  })
  const { data: domains = [] } = useQuery({
    queryKey: ['domains'],
    queryFn: () => api.get('/domains').then(r => r.data)
  })

  const uninstallMutation = useMutation({
    mutationFn: id => api.delete(`/apps/${id}`),
    onSuccess: () => qc.invalidateQueries(['installed-apps'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">App Installer</h1>
          <p className="text-gray-500 text-sm">One-click install WordPress, Drupal, Joomla and more</p>
        </div>
        <button className="btn-primary flex items-center gap-2" onClick={() => setShowInstall(true)}>
          <Plus size={16} /> Install App
        </button>
      </div>

      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Available Applications</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {APP_TYPES.map(app => (
            <div key={app.value} className="card p-5 flex items-start gap-4 hover:shadow-md transition-shadow cursor-pointer"
              onClick={() => setShowInstall(true)}>
              <div className="text-3xl">{app.icon}</div>
              <div className="flex-1">
                <div className="font-semibold">{app.label}</div>
                <div className="text-sm text-gray-500 mt-0.5">{app.desc}</div>
              </div>
              <button className="btn-primary text-xs py-1 px-3 shrink-0">Install</button>
            </div>
          ))}
        </div>
      </div>

      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Installed ({installedApps.length})
        </h2>
        {isLoading ? (
          <div className="card p-8 text-center text-gray-400">Loading…</div>
        ) : installedApps.length === 0 ? (
          <div className="card p-8 text-center">
            <Package size={36} className="mx-auto mb-3 text-gray-300" />
            <p className="text-gray-500 font-medium">No apps installed yet</p>
            <p className="text-gray-400 text-sm mt-1">Click "Install App" to get started</p>
          </div>
        ) : (
          <div className="space-y-3">
            {installedApps.map(app => (
              <div key={app.id} className="card p-4 flex items-center gap-4">
                <div className="text-2xl">{APP_TYPES.find(t => t.value === app.app_type)?.icon || '📦'}</div>
                <div className="flex-1">
                  <div className="font-semibold text-gray-900">{app.app_type} — {app.domain}</div>
                  <div className="text-sm text-gray-500">Installed at <code className="font-mono text-xs">{app.install_path}</code></div>
                </div>
                <div className="flex items-center gap-2">
                  <a href={`http://${app.domain}`} target="_blank" rel="noreferrer"
                    className="btn-secondary text-xs flex items-center gap-1 py-1 px-3">
                    <Globe size={12} /> Visit
                  </a>
                  <a href={`http://${app.domain}/wp-admin`} target="_blank" rel="noreferrer"
                    className="btn-secondary text-xs flex items-center gap-1 py-1 px-3">
                    <ExternalLink size={12} /> Admin
                  </a>
                  <button onClick={() => { if (confirm('Uninstall this app? This will delete all files and the database.')) uninstallMutation.mutate(app.id) }}
                    className="p-2 text-red-500 hover:bg-red-50 rounded-lg" title="Uninstall">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {showInstall && (
        <InstallModal
          domains={domains}
          onClose={() => setShowInstall(false)}
          onInstalled={() => {
            setShowInstall(false)
            qc.invalidateQueries(['installed-apps'])
          }}
        />
      )}
    </div>
  )
}
