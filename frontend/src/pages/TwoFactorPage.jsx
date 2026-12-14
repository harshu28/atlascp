import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../api/client'

export default function TwoFactorPage() {
  const qc = useQueryClient()
  const [code, setCode] = useState('')
  const [setupData, setSetupData] = useState(null)
  const [msg, setMsg] = useState('')

  const { data: status } = useQuery({
    queryKey: ['2fa-status'],
    queryFn: () => api.get('/2fa/status').then(r => r.data)
  })

  const setup = useMutation({
    mutationFn: () => api.post('/2fa/setup'),
    onSuccess: (r) => setSetupData(r.data)
  })

  const enable = useMutation({
    mutationFn: () => api.post('/2fa/enable', { code }),
    onSuccess: () => { setMsg('2FA enabled!'); qc.invalidateQueries(['2fa-status']); setSetupData(null) },
    onError: () => setMsg('Invalid code — try again.')
  })

  const disable = useMutation({
    mutationFn: () => api.post('/2fa/disable', { code }),
    onSuccess: () => { setMsg('2FA disabled.'); qc.invalidateQueries(['2fa-status']); setCode('') },
    onError: () => setMsg('Invalid code — try again.')
  })

  return (
    <div className="p-6 max-w-lg space-y-6">
      <h1 className="text-2xl font-bold text-white">Two-Factor Authentication</h1>

      <div className="bg-gray-800 rounded-lg p-4">
        <div className="flex items-center gap-2 mb-4">
          <span className={`w-3 h-3 rounded-full ${status?.enabled ? 'bg-green-400' : 'bg-red-400'}`} />
          <span className="text-white">{status?.enabled ? '2FA is enabled' : '2FA is disabled'}</span>
        </div>

        {msg && <p className="text-indigo-400 text-sm mb-3">{msg}</p>}

        {!status?.enabled && !setupData && (
          <button onClick={() => setup.mutate()} className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700">
            Set Up 2FA
          </button>
        )}

        {setupData && (
          <div className="space-y-4">
            <p className="text-gray-400 text-sm">Scan this QR code with your authenticator app:</p>
            <img src={`data:image/png;base64,${setupData.qr_code}`} alt="QR Code" className="w-48 h-48 mx-auto" />
            <p className="text-xs text-gray-500 font-mono text-center">{setupData.secret}</p>
            <div className="flex gap-2">
              <input value={code} onChange={e => setCode(e.target.value)} placeholder="Enter 6-digit code"
                className="flex-1 bg-gray-700 text-white rounded px-3 py-2" maxLength={6} />
              <button onClick={() => enable.mutate()} className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700">
                Verify & Enable
              </button>
            </div>
          </div>
        )}

        {status?.enabled && (
          <div className="space-y-3">
            <p className="text-gray-400 text-sm">Enter your authenticator code to disable 2FA:</p>
            <div className="flex gap-2">
              <input value={code} onChange={e => setCode(e.target.value)} placeholder="6-digit code"
                className="flex-1 bg-gray-700 text-white rounded px-3 py-2" maxLength={6} />
              <button onClick={() => disable.mutate()} className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700">
                Disable 2FA
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
