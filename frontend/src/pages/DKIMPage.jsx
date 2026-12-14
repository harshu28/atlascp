import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../api/client'

export default function DKIMPage() {
  const [domainId, setDomainId] = useState('')
  const [selector, setSelector] = useState('default')
  const [dkimInfo, setDkimInfo] = useState(null)

  const { data: domains } = useQuery({
    queryKey: ['domains'],
    queryFn: () => api.get('/domains').then(r => r.data)
  })

  const generate = useMutation({
    mutationFn: () => api.post('/dkim/generate', { domain_id: parseInt(domainId), selector }),
    onSuccess: (r) => setDkimInfo(r.data)
  })

  return (
    <div className="p-6 space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold text-white">DKIM / Email Authentication</h1>
      <p className="text-gray-400 text-sm">Generate DKIM keys and publish SPF + DMARC DNS records for your domains.</p>

      <div className="bg-gray-800 rounded-lg p-4 space-y-3">
        <h3 className="text-white font-semibold">Generate DKIM Keys</h3>
        <select value={domainId} onChange={e => setDomainId(e.target.value)}
          className="w-full bg-gray-700 text-white rounded px-3 py-2">
          <option value="">Select domain</option>
          {domains?.map(d => <option key={d.id} value={d.id}>{d.domain_name}</option>)}
        </select>
        <input value={selector} onChange={e => setSelector(e.target.value)} placeholder="Selector (default)"
          className="w-full bg-gray-700 text-white rounded px-3 py-2" />
        <button onClick={() => generate.mutate()} disabled={!domainId}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50">
          Generate Keys
        </button>
      </div>

      {dkimInfo && (
        <div className="bg-gray-800 rounded-lg p-4 space-y-4">
          <h3 className="text-white font-semibold">Generated Keys</h3>
          <div>
            <p className="text-xs text-gray-500 uppercase mb-1">Selector</p>
            <code className="text-green-400 text-sm">{dkimInfo.selector}</code>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase mb-1">Public Key (add to DNS)</p>
            <textarea readOnly value={dkimInfo.public_key}
              className="w-full bg-gray-900 text-green-400 font-mono text-xs rounded p-2 h-24 resize-none" />
          </div>
          <div className="bg-blue-900/30 rounded p-3">
            <p className="text-blue-300 text-sm font-semibold mb-2">DNS Records to Add:</p>
            <div className="space-y-2 text-xs font-mono text-gray-300">
              <p><span className="text-yellow-400">{dkimInfo.selector}._domainkey</span> TXT {dkimInfo.dns_record}</p>
              <p><span className="text-yellow-400">@</span> TXT "v=spf1 mx a ~all"</p>
              <p><span className="text-yellow-400">_dmarc</span> TXT "v=DMARC1; p=quarantine; rua=mailto:dmarc@domain.tld"</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
