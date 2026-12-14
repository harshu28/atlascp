import { useNavigate } from 'react-router-dom'
import { LogOut, User } from 'lucide-react'
import { useAuthStore } from '../store/authStore'

export default function Header() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-6">
      <div />
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <User size={16} />
          <span>{user?.username || 'User'}</span>
          <span className="bg-atlas-100 text-atlas-700 text-xs px-2 py-0.5 rounded-full font-medium capitalize">
            {user?.role || 'user'}
          </span>
        </div>
        <button onClick={handleLogout} className="btn-secondary text-sm flex items-center gap-1.5 py-1.5">
          <LogOut size={14} /> Logout
        </button>
      </div>
    </header>
  )
}
