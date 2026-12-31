import React, { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Trash2,
  ScanSearch,
  MessageSquareText,
  FileBarChart2,
  Recycle,
  BarChart3,
  Database,
  Settings,
  LogOut,
  Menu,
  X,
  ShieldCheck,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { healthAPI } from '../api/client'
import EcoCityLogo from './EcoCityLogo'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/waste', label: 'Waste Management', icon: Trash2 },
  { to: '/classify', label: 'Waste Classification', icon: ScanSearch },
  { to: '/assistant', label: 'AI Waste Assistant', icon: MessageSquareText },
  { to: '/reports', label: 'AI Report Generator', icon: FileBarChart2 },
  { to: '/recommendations', label: 'Recycling Advice', icon: Recycle },
  { to: '/analytics', label: 'Data Analytics & ML', icon: BarChart3 },
  { to: '/etl', label: 'Dataset & ETL', icon: Database },
  { to: '/settings', label: 'Settings & Users', icon: Settings },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [apiOnline, setApiOnline] = useState(null)

  const activeNav = NAV_ITEMS.find((item) => item.to === location.pathname) || NAV_ITEMS[0]

  useEffect(() => {
    healthAPI
      .check()
      .then(() => setApiOnline(true))
      .catch(() => setApiOnline(false))
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-900/40 z-30 lg:hidden print:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Dark Green Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-64 bg-eco-950 text-white flex flex-col transition-transform duration-200 print:hidden ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex items-center justify-between px-5 py-5 border-b border-eco-800/60">
          <NavLink to="/" className="flex items-center gap-2.5">
            <EcoCityLogo className="w-9 h-9 shadow-md shrink-0" />
            <div>
              <h1 className="text-base font-bold tracking-tight text-white leading-tight">EcoCity AI</h1>
              <p className="text-[11px] text-eco-300 leading-tight">Smart Waste Platform</p>
            </div>
          </NavLink>
          <button
            className="lg:hidden text-eco-300 hover:text-white"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-eco-700 text-white shadow-sm'
                    : 'text-eco-100/80 hover:bg-eco-900 hover:text-white'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-eco-800/60">
          <div className="px-3 py-2.5 rounded-lg bg-eco-900/70 mb-2">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-eco-600 flex items-center justify-center text-xs font-bold uppercase shrink-0">
                {(user?.full_name || 'U').slice(0, 2)}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
                <p className="text-[11px] text-eco-300 truncate flex items-center gap-1">
                  <ShieldCheck className="w-3 h-3 shrink-0" />
                  {user?.role}
                </p>
              </div>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-eco-200 hover:bg-eco-900 hover:text-white transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white/95 backdrop-blur border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between print:hidden">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-2 rounded-lg hover:bg-slate-100 text-slate-600"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <p className="text-sm font-semibold text-slate-800">{activeNav.label}</p>
              <p className="text-[11px] text-slate-500 hidden sm:block">
                EcoCity AI • Intelligent Waste Management &amp; Recycling
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            {apiOnline !== null && (
              <span
                className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium ${
                  apiOnline
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                    : 'bg-red-50 border-red-200 text-red-700'
                }`}
              >
                <span className={`w-1.5 h-1.5 rounded-full ${apiOnline ? 'bg-emerald-500' : 'bg-red-500'}`} />
                {apiOnline ? 'API Connected' : 'API Offline'}
              </span>
            )}
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-eco-50 border border-eco-200 text-eco-800 text-xs font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              {user?.role}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
