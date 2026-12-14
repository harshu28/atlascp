import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Globe, Mail, Database, FolderOpen,
  Server, Shield, Terminal, Clock, Users, Package, Settings
} from 'lucide-react'
import clsx from 'clsx'

const navItems = [
  { to: '/dashboard',  label: 'Dashboard',    icon: LayoutDashboard },
  { to: '/domains',    label: 'Domains',       icon: Globe },
  { to: '/email',      label: 'Email',         icon: Mail },
  { to: '/databases',  label: 'Databases',     icon: Database },
  { to: '/files',      label: 'File Manager',  icon: FolderOpen },
  { to: '/dns',        label: 'DNS',           icon: Server },
  { to: '/ssl',        label: 'SSL',           icon: Shield },
  { to: '/ftp',        label: 'FTP',           icon: Terminal },
  { to: '/cron',       label: 'Cron Jobs',     icon: Clock },
  { label: '—', divider: true },
  { to: '/accounts',   label: 'Accounts',      icon: Users },
  { to: '/packages',   label: 'Packages',      icon: Package },
  { to: '/settings',   label: 'Settings',      icon: Settings },
]

export default function Sidebar() {
  return (
    <div className="w-56 bg-atlas-900 flex flex-col h-full">
      <div className="p-4 border-b border-atlas-800">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-atlas-500 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">A</span>
          </div>
          <span className="text-white font-bold text-lg">AtlasCP</span>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-0.5">
        {navItems.map((item, i) =>
          item.divider ? (
            <div key={i} className="my-2 border-t border-atlas-800" />
          ) : (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-atlas-600 text-white'
                  : 'text-atlas-100 hover:bg-atlas-800 hover:text-white'
              )}
            >
              <item.icon size={16} />
              {item.label}
            </NavLink>
          )
        )}
      </nav>

      <div className="p-4 border-t border-atlas-800">
        <div className="text-atlas-400 text-xs">AtlasCP v1.0.0</div>
      </div>
    </div>
  )
}
