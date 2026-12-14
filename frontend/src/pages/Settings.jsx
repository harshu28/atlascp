import { useState } from 'react'
import { useAuthStore } from '../store/authStore'
import api from '../api/client'

export default function Settings() {
  const { user } = useAuthStore()
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '', confirm: '' })
  const [msg, setMsg] = useState('')

  const handlePwChange = async e => {
    e.preventDefault()
    if (pwForm.new_password !== pwForm.confirm) { setMsg('Passwords do not match'); return }
    try {
      await api.post('/auth/change-password', { current_password: pwForm.current_password, new_password: pwForm.new_password })
      setMsg('Password changed successfully')
      setPwForm({ current_password: '', new_password: '', confirm: '' })
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Error changing password')
    }
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      <div className="card p-5">
        <h2 className="font-semibold text-gray-800 mb-4">Account Information</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          {[['Username', user?.username], ['Email', user?.email], ['Full Name', user?.full_name || '—'], ['Role', user?.role]].map(([k, v]) => (
            <div key={k}>
              <span className="text-gray-500">{k}</span>
              <div className="font-medium mt-0.5">{v}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card p-5">
        <h2 className="font-semibold text-gray-800 mb-4">Change Password</h2>
        <form onSubmit={handlePwChange} className="space-y-3 max-w-sm">
          <input className="input" type="password" placeholder="Current password" value={pwForm.current_password}
            onChange={e => setPwForm(f => ({ ...f, current_password: e.target.value }))} required />
          <input className="input" type="password" placeholder="New password" value={pwForm.new_password}
            onChange={e => setPwForm(f => ({ ...f, new_password: e.target.value }))} required />
          <input className="input" type="password" placeholder="Confirm new password" value={pwForm.confirm}
            onChange={e => setPwForm(f => ({ ...f, confirm: e.target.value }))} required />
          {msg && <p className={`text-sm ${msg.includes('success') ? 'text-green-600' : 'text-red-600'}`}>{msg}</p>}
          <button className="btn-primary" type="submit">Change Password</button>
        </form>
      </div>

      <div className="card p-5">
        <h2 className="font-semibold text-gray-800 mb-2">About AtlasCP</h2>
        <p className="text-sm text-gray-500">Version 1.0.0 — Open Source Hosting Control Panel</p>
        <p className="text-sm text-gray-500 mt-1">Built with FastAPI + React + Tailwind CSS</p>
      </div>
    </div>
  )
}
