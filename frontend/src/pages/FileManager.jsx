import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Folder, File, ChevronRight, Upload, Trash2, Plus, ArrowLeft } from 'lucide-react'
import api from '../api/client'

export default function FileManager() {
  const qc = useQueryClient()
  const [path, setPath] = useState('/')
  const [editing, setEditing] = useState(null)
  const [editContent, setEditContent] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['files', path],
    queryFn: () => api.get('/files/list', { params: { path } }).then(r => r.data)
  })

  const deleteMutation = useMutation({
    mutationFn: p => api.delete('/files/delete', { data: { path: p } }),
    onSuccess: () => qc.invalidateQueries(['files', path])
  })

  const saveMutation = useMutation({
    mutationFn: ({ path: p, content: c }) => api.post('/files/save', { path: p, content: c }),
    onSuccess: () => setEditing(null)
  })

  const mkdirMutation = useMutation({
    mutationFn: name => api.post('/files/mkdir', { path: `${path}/${name}` }),
    onSuccess: () => qc.invalidateQueries(['files', path])
  })

  const navigate = entry => {
    if (entry.type === 'dir') setPath(`${path === '/' ? '' : path}/${entry.name}`)
    else {
      api.get('/files/read', { params: { path: `${path}/${entry.name}` } }).then(r => {
        setEditing(`${path === '/' ? '' : path}/${entry.name}`)
        setEditContent(r.data.content)
      })
    }
  }

  const goUp = () => {
    const parts = path.split('/').filter(Boolean)
    parts.pop()
    setPath('/' + parts.join('/'))
  }

  const breadcrumbs = ['/', ...path.split('/').filter(Boolean)]

  if (editing) return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold font-mono text-gray-700">{editing}</h1>
        <div className="flex gap-2">
          <button className="btn-primary text-sm" onClick={() => saveMutation.mutate({ path: editing, content: editContent })}>Save</button>
          <button className="btn-secondary text-sm" onClick={() => setEditing(null)}>Cancel</button>
        </div>
      </div>
      <textarea className="w-full h-[70vh] font-mono text-sm border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-atlas-500"
        value={editContent} onChange={e => setEditContent(e.target.value)} />
    </div>
  )

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-gray-900">File Manager</h1>

      <div className="flex items-center gap-1 text-sm text-gray-500">
        {breadcrumbs.map((p, i) => (
          <span key={i} className="flex items-center gap-1">
            {i > 0 && <ChevronRight size={12} />}
            <button className="hover:text-atlas-600">{p}</button>
          </span>
        ))}
      </div>

      <div className="flex gap-2">
        {path !== '/' && <button className="btn-secondary text-sm flex items-center gap-1" onClick={goUp}><ArrowLeft size={14} /> Up</button>}
        <button className="btn-secondary text-sm flex items-center gap-1" onClick={() => { const n = prompt('Folder name:'); if (n) mkdirMutation.mutate(n) }}>
          <Plus size={14} /> New Folder
        </button>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>{['Name','Size','Modified',''].map(h => (
              <th key={h} className="text-left px-5 py-3 font-medium text-gray-500 text-xs uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? <tr><td colSpan={4} className="px-5 py-8 text-center text-gray-400">Loading…</td></tr>
            : (data?.entries || []).map(e => (
              <tr key={e.name} className="hover:bg-gray-50">
                <td className="px-5 py-2.5">
                  <button className="flex items-center gap-2 hover:text-atlas-600" onClick={() => navigate(e)}>
                    {e.type === 'dir' ? <Folder size={14} className="text-yellow-500" /> : <File size={14} className="text-gray-400" />}
                    <span>{e.name}</span>
                  </button>
                </td>
                <td className="px-5 py-2.5 text-gray-500 text-xs">{e.type === 'file' ? `${(e.size/1024).toFixed(1)} KB` : '—'}</td>
                <td className="px-5 py-2.5 text-gray-500 text-xs">{new Date(e.modified * 1000).toLocaleDateString()}</td>
                <td className="px-5 py-2.5">
                  <button onClick={() => { if (confirm(`Delete ${e.name}?`)) deleteMutation.mutate(`${path === '/' ? '' : path}/${e.name}`) }}
                    className="text-red-500 hover:text-red-700 p-1 rounded hover:bg-red-50"><Trash2 size={13} /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
