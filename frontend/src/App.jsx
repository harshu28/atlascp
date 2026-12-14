import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/authStore'
import Layout from './components/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Domains from './pages/Domains'
import Email from './pages/Email'
import Databases from './pages/Databases'
import FileManager from './pages/FileManager'
import DNS from './pages/DNS'
import SSL from './pages/SSL'
import FTP from './pages/FTP'
import CronJobs from './pages/CronJobs'
import Accounts from './pages/Accounts'
import Packages from './pages/Packages'
import Settings from './pages/Settings'

function PrivateRoute({ children }) {
  const token = useAuthStore(s => s.accessToken)
  return token ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="domains" element={<Domains />} />
        <Route path="email" element={<Email />} />
        <Route path="databases" element={<Databases />} />
        <Route path="files" element={<FileManager />} />
        <Route path="dns" element={<DNS />} />
        <Route path="ssl" element={<SSL />} />
        <Route path="ftp" element={<FTP />} />
        <Route path="cron" element={<CronJobs />} />
        <Route path="accounts" element={<Accounts />} />
        <Route path="packages" element={<Packages />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  )
}
