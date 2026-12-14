import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Mail, ExternalLink, Copy, ChevronDown, ChevronUp, Send } from 'lucide-react'
import api from '../api/client'

function ConnectInstructions({ account, domain }) {
  const [open, setOpen] = useState(false)
  const host = `mail.${domain}`
  const email = `${account.local_part}@${domain}`

  const copy = (text) => { navigator.clipboard.writeText(text); alert('Copied!') }

  const Row = ({ label, value }) => (
    <div className="flex items-center justify-between py-1.5 border-b border-gray-100 last:border-0">
      <span className="text-xs text-gray-500 w-32">{label}</span>
      <div className="flex items-center gap-2">
        <code className="text-xs font-mono text-gray-800">{value}</code>
        <button onClick={() => copy(value)} className="text-gray-400 hover:text-gray-600"><Copy size={11} /></button>
      </div>
    </div>
  )

  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden mt-1">
      <button onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-2.5 text-sm text-left hover:bg-gray-50">
        <span className="font-medium text-gray-700">📧 {email}</span>
        <div className="flex items-center gap-3">
          <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer"
            className="flex items-center gap-1 text-xs text-blue-600 hover:underline"
            onClick={e => e.stopPropagation()}>
            <ExternalLink size={11} /> Open Webmail
          </a>
          {open ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </div>
      </button>

      {open && (
        <div className="bg-gray-50 border-t border-gray-200 p-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* IMAP */}
          <div className="bg-white rounded-lg border border-gray-200 p-3">
            <div className="text-xs font-semibold text-blue-700 mb-2 uppercase tracking-wider">IMAP (Incoming)</div>
            <Row label="Server" value={host} />
            <Row label="Port" value="993" />
            <Row label="Security" value="SSL/TLS" />
            <Row label="Username" value={email} />
            <Row label="Password" value="(your email password)" />
          </div>
          {/* SMTP */}
          <div className="bg-white rounded-lg border border-gray-200 p-3">
            <div className="text-xs font-semibold text-green-700 mb-2 uppercase tracking-wider">SMTP (Outgoing)</div>
            <Row label="Server" value={host} />
            <Row label="Port" value="587" />
            <Row label="Security" value="STARTTLS" />
            <Row label="Auth" value="Normal password" />
            <Row label="Username" value={email} />
          </div>
          {/* POP3 */}
          <div className="bg-white rounded-lg border border-gray-200 p-3">
            <div className="text-xs font-semibold text-purple-700 mb-2 uppercase tracking-wider">POP3 (Alternative)</div>
            <Row label="Server" value={host} />
            <Row label="Port" value="995" />
            <Row label="Security" value="SSL/TLS" />
            <Row label="Username" value={email} />
          </div>
          <div className="col-span-1 md:col-span-3 text-xs text-gray-400 mt-1">
            💡 For Thunderbird / Outlook: use these settings exactly. Make sure your DNS has an MX record pointing to <code className="font-mono">{host}</code>.
          </div>
        </div>
      )}
    </div>
  )
}

function TestEmailModal({ accounts, domains, onClose }) {
  const [form, setForm] = useState({ from_account: accounts[0] ? `${accounts[0].local_part}@${domains.find(d => d.id === accounts[0].domain_id)?.domain_name}` : '', to_email: '' })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const send = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const r = await api.post('/email/test-send', form)
      setResult({ ok: true, msg: r.data.message })
    } catch (err) {
      setResult({ ok: false, msg: err.response?.data?.detail || 'Failed' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-sm">
        <div className="p-5 border-b flex items-center gap-2">
          <Send size={18} className="text-blue-600" />
          <h2 className="font-semibold">Send Test Email</h2>
        </div>
        <form onSubmit={send} className="p-5 space-y-3">
          <div>
            <label className="text-xs text-gray-500 block mb-1">From (your email account)</label>
            <input className="input" value={form.from_account} onChange={e => setForm(f => ({ ...f, from_account: e.target.value }))} required />
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">To (any email address)</label>
            <input className="input" type="email" placeholder="you@gmail.com" value={form.to_email} onChange={e => setForm(f => ({ ...f, to_email: e.target.value }))} required />
          </div>
          {result && (
            <div className={`text-sm rounded p-3 ${result.ok ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'}`}>
              {result.msg}
            </div>
          )}
          <div className="flex justify-end gap-3 pt-2 border-t">
            <button type="button" className="btn-secondary" onClick={onClose}>Close</button>
            <button type="submit" className="btn-primary flex items-center gap-2" disabled={loading}>
              {loading ? 'Sending…' : 'Send Test'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function Email() {
  const qc = useQueryClient()
  const [tab, setTab] = useState('accounts')
  const [showAdd, setShowAdd] = useState(false)
  const [showTest, setShowTest] = useState(false)
  const [form, setForm] = useState({ domain_id: '', local_part: '', password: '', quota_mb: 500 })
  const [fwdForm, setFwdForm] = useState({ source_email: '', destination_email: '' })

  const { data: accounts = [] } = useQuery({ queryKey: ['emails'], queryFn: () => api.get('/email/accounts').then(r => r.data) })
  const { data: forwarders = [] } = useQuery({ queryKey: ['forwarders'], queryFn: () => api.get('/email/forwarders').then(r => r.data) })
  const { data: domains = [] } = useQuery({ queryKey: ['domains'], queryFn: () => api.get('/domains').then(r => r.data) })

  const addMutation = useMutation({
    mutationFn: data => api.post('/email/accounts', data),
    onSuccess: () => { qc.invalidateQueries(['emails']); setShowAdd(false); setForm({ domain_id: '', local_part: '', password: '', quota_mb: 500 }) }
  })
  const deleteMutation = useMutation({
    mutationFn: id => api.delete(`/email/accounts/${id}`),
    onSuccess: () => qc.invalidateQueries(['emails'])
  })
  const addFwdMutation = useMutation({
    mutationFn: data => api.post('/email/forwarders', data),
    onSuccess: () => { qc.invalidateQueries(['forwarders']); setFwdForm({ source_email: '', destination_email: '' }) }
  })
  const delFwdMutation = useMutation({
    mutationFn: id => api.delete(`/email/forwarders/${id}`),
    onSuccess: () => qc.invalidateQueries(['forwarders'])
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Email</h1>
          <p className="text-gray-500 text-sm">Manage email accounts, forwarders, and webmail access</p>
        </div>
        <div className="flex items-center gap-2">
          <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer"
            className="btn-secondary flex items-center gap-2 text-sm">
            <ExternalLink size={14} /> Open Webmail
          </a>
          <button className="btn-secondary flex items-center gap-2 text-sm" onClick={() => setShowTest(true)}>
            <Send size={14} /> Test Email
          </button>
          <button className="btn-primary flex items-center gap-2" onClick={() => setShowAdd(true)}>
            <Plus size={16} /> Add Account
          </button>
        </div>
      </div>

      {/* Quick SMTP/IMAP reference banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-sm text-blue-800">
        <strong>Mail Server:</strong>&nbsp; IMAP: port 993 (SSL) &nbsp;|&nbsp; SMTP: port 587 (STARTTLS) &nbsp;|&nbsp; POP3: port 995 (SSL)
        &nbsp;—&nbsp; Hostname: <code className="font-mono bg-blue-100 px-1 rounded">mail.yourdomain.com</code>
        &nbsp;|&nbsp; Username = full email address
        &nbsp;|&nbsp; <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer" className="underline font-medium">Open Webmail →</a>
      </div>

      <div className="flex gap-2 border-b border-gray-200">
        {['accounts', 'forwarders'].map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium capitalize border-b-2 -mb-px transition-colors ${
              tab === t ? 'border-atlas-500 text-atlas-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
            {t === 'accounts' ? `Accounts (${accounts.length})` : `Forwarders (${forwarders.length})`}
          </button>
        ))}
      </div>

      {/* Accounts tab */}
      {tab === 'accounts' && (
        <div className="space-y-3">
          {showAdd && (
            <div className="card p-5">
              <h2 className="font-semibold mb-4">Create Email Account</h2>
              <form onSubmit={e => { e.preventDefault(); addMutation.mutate({ ...form, domain_id: parseInt(form.domain_id), quota_mb: parseInt(form.quota_mb) }) }}
                className="grid grid-cols-2 gap-3">
                <select className="input" value={form.domain_id} onChange={e => setForm(f => ({ ...f, domain_id: e.target.value }))} required>
                  <option value="">Select domain…</option>
                  {domains.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
                </select>
                <input className="input" placeholder="username (before @)" value={form.local_part}
                  onChange={e => setForm(f => ({ ...f, local_part: e.target.value }))} required />
                <input className="input" type="password" placeholder="Password" value={form.password}
                  onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required />
                <div className="relative">
                  <input className="input pr-12" type="number" placeholder="Quota MB" value={form.quota_mb}
                    onChange={e => setForm(f => ({ ...f, quota_mb: e.target.value }))} />
                  <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-400">MB</span>
                </div>
                <div className="col-span-2 flex gap-2">
                  <button className="btn-primary" type="submit" disabled={addMutation.isPending}>Create</button>
                  <button className="btn-secondary" type="button" onClick={() => setShowAdd(false)}>Cancel</button>
                </div>
              </form>
            </div>
          )}

          {accounts.length === 0 && !showAdd && (
            <div className="card p-10 text-center text-gray-400">
              <Mail size={40} className="mx-auto mb-3 opacity-30" />
              <p className="font-medium">No email accounts yet</p>
              <p className="text-sm mt-1">Create an account to get started</p>
            </div>
          )}

          {accounts.map(a => {
            const domain = domains.find(d => d.id === a.domain_id)
            return (
              <div key={a.id}>
                <div className="card p-4 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 bg-blue-100 rounded-full flex items-center justify-center">
                      <Mail size={16} className="text-blue-600" />
                    </div>
                    <div>
                      <div className="font-medium text-gray-900">
                        {a.local_part}{domain ? `@${domain.domain_name}` : ''}
                      </div>
                      <div className="text-xs text-gray-400">Quota: {a.quota_mb} MB</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <a href="http://89.144.15.26/webmail" target="_blank" rel="noreferrer"
                      className="btn-icon text-blue-500" title="Open Webmail">
                      <ExternalLink size={14} />
                    </a>
                    <button className="btn-icon text-red-500"
                      onClick={() => { if (confirm('Delete email account?')) deleteMutation.mutate(a.id) }}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
                {domain && <ConnectInstructions account={a} domain={domain.domain_name} />}
              </div>
            )
          })}
        </div>
      )}

      {/* Forwarders tab */}
      {tab === 'forwarders' && (
        <div className="space-y-4">
          <div className="card p-5">
            <h3 className="font-semibold mb-3">Add Forwarder</h3>
            <form onSubmit={e => { e.preventDefault(); addFwdMutation.mutate(fwdForm) }} className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-500 block mb-1">Forward from</label>
                <input className="input" placeholder="user@yourdomain.com" value={fwdForm.source_email}
                  onChange={e => setFwdForm(f => ({ ...f, source_email: e.target.value }))} required />
              </div>
              <div>
                <label className="text-xs text-gray-500 block mb-1">Forward to</label>
                <input className="input" placeholder="you@gmail.com" value={fwdForm.destination_email}
                  onChange={e => setFwdForm(f => ({ ...f, destination_email: e.target.value }))} required />
              </div>
              <div className="col-span-2">
                <button className="btn-primary" type="submit" disabled={addFwdMutation.isPending}>Add Forwarder</button>
              </div>
            </form>
          </div>
          <div className="space-y-2">
            {forwarders.map(f => (
              <div key={f.id} className="card p-4 flex items-center justify-between">
                <div className="text-sm">
                  <span className="font-medium">{f.source_email}</span>
                  <span className="text-gray-400 mx-2">→</span>
                  <span className="text-gray-600">{f.destination_email}</span>
                </div>
                <button className="btn-icon text-red-500" onClick={() => delFwdMutation.mutate(f.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {showTest && <TestEmailModal accounts={accounts} domains={domains} onClose={() => setShowTest(false)} />}
    </div>
  )
}
