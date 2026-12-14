import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Globe, Mail, Database, FolderOpen,
  Server, Shield, Terminal, Clock, Users, Package, Settings,
  Lock, Activity, Key, HardDrive, ServerCog, UserCog, AppWindow
} from 'lucide-react'
import clsx from 'clsx'
import { useAuthStore } from '../store/authStore'

const userNavItems = [
  { section: 'Hosting' },
  { to: '/dashboard',   label: 'Dashboard',    icon: LayoutDashboard },
  { to: '/domains',     label: 'Domains',      icon: Globe },
  { to: '/email',       label: 'Email',        icon: Mail },
  { to: '/databases',   label: 'Databases',    icon: Database },
  { to: '/files',       label: 'File Manager', icon: FolderOpen },
  { to: '/dns',         label: 'DNS',          icon: Server },
  { to: '/ssl',         label: 'SSL',          icon: Shield },
  { to: '/ftp',         label: 'FTP',          icon: Terminal },
  { to: '/cron',        label: 'Cron Jobs',    icon: Clock },
  { to: '/apps',        label: 'App Installer',icon: AppWindow },
  { section: 'Account' },
  { to: '/accounts',    label: 'Accounts',     icon: Users },
  { to: '/packages',    label: 'Packages',     icon: Package },
  { to: '/ssh-keys',    label: 'SSH Keys',     icon: Key },
  { to: '/security',    label: 'Security',     icon: Lock },
  { to: '/backups',     label: 'Backups',      icon: HardDrive },
  { to: '/settings',    label: 'Settings',     icon: Settings },
]

const adminNavItems = [
  { section: 'Server (WHM)' },
  { to: '/server',      label: 'Server Manager', icon: ServerCog },
  { to: '/resellers',   label: 'Resellers',    icon: UserCog },
  { to: '/monitoring',  label: 'Monitoring',   icon: Activity },
]

function NavItem({ item }) {
  if (item.section) {
    return (
      <div className="pt-3 pb-1 px-3">
        <span className="text-atlas-400 text-xs font-semibold uppercase tracking-wider">{item.section}</span>
      </div>
    )
  }
  return (
    <NavLink
      to={item.to}
      className={({ isActive }) => clsx(
        'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
        isActive
          ? 'bg-atlas-500 text-white'
          : 'text-atlas-200 hover:bg-atlas-800 hover:text-white'
      )}
    >
      <item.icon size={15} />
      {item.label}
    </NavLink>
  )
}

export default function Sidebar() {
  const user = useAuthStore(s => s.user)
  const isAdmin = user?.role === 'admin'

  return (
    <div className="w-56 bg-atlas-900 flex flex-col h-full border-r border-atlas-800">
      <div className="p-4 border-b border-atlas-800">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-gradient-to-br from-atlas-400 to-atlas-600 rounded-lg flex items-center justify-center shadow">
            <span className="text-white font-bold text-sm">A</span>
          </div>
          <div>
            <div className="text-white font-bold text-base leading-tight">AtlasCP</div>
            <div className="text-atlas-400 text-xs">{isAdmin ? 'Admin Panel' : 'Control Panel'}</div>
          </div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-2 px-2 space-y-0.5">
        {userNavItems.map((item, i) => <NavItem key={i} item={item} />)}
        {isAdmin && adminNavItems.map((item, i) => <NavItem key={`admin-${i}`} item={item} />)}
      </nav>

      <div className="p-3 border-t border-atlas-800">
        <div className="flex items-center gap-2 px-1">
          <div className="w-6 h-6 rounded-full bg-atlas-600 flex items-center justify-center text-white text-xs font-bold">
            {user?.username?.[0]?.toUpperCase() || 'U'}
          </div>
          <div className="min-w-0">
            <div className="text-white text-xs font-medium truncate">{user?.username}</div>
            <div className="text-atlas-400 text-xs capitalize">{user?.role}</div>
          </div>
        </div>
        <div className="text-atlas-500 text-xs mt-2 px-1">AtlasCP v1.0.0</div>
      </div>
    </div>
  )
}
