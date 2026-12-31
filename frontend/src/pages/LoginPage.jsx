import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ShieldCheck, ArrowRight, AlertCircle, CheckCircle2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import EcoCityLogo from '../components/EcoCityLogo'

const DEMO_ACCOUNTS = [
  { label: 'Administrator', email: 'admin@ecocity.ai', password: 'Password123' },
  { label: 'Waste Officer', email: 'officer@ecocity.ai', password: 'Password123' },
  { label: 'Recycling Mgr', email: 'manager@ecocity.ai', password: 'Password123' },
]

export default function LoginPage() {
  const { login, register } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState('login')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'Waste Management Officer',
    department: 'Municipal Collection Operations',
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (mode === 'register') {
      if (form.password.length < 8 || !/[a-zA-Z]/.test(form.password) || !/\d/.test(form.password)) {
        setError('Password must be at least 8 characters and include both a letter and a number.')
        return
      }
    }
    setLoading(true)
    try {
      if (mode === 'login') {
        await login(form.email, form.password)
      } else {
        await register(form)
      }
      navigate('/')
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Authentication failed. Please check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  const fillDemo = (acct) => {
    setMode('login')
    setError('')
    setForm((prev) => ({ ...prev, email: acct.email, password: acct.password }))
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Left Environmental Hero Panel */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-eco-950 via-eco-900 to-eco-800 text-white p-12 flex-col justify-between relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-eco-500/15 blur-3xl" />
        <div className="absolute -left-20 bottom-0 w-80 h-80 rounded-full bg-emerald-400/10 blur-3xl" />

        <div className="relative z-10 flex items-center gap-3">
          <EcoCityLogo className="w-11 h-11 shadow-lg shrink-0" />
          <div>
            <h1 className="text-xl font-bold tracking-tight">EcoCity AI</h1>
            <p className="text-xs text-eco-300">Intelligent Waste Management &amp; Recycling</p>
          </div>
        </div>

        <div className="relative z-10 max-w-md space-y-6">
          <h2 className="text-4xl font-bold leading-tight">
            Building Cleaner, Smarter &amp; Circular Cities
          </h2>
          <p className="text-eco-100/90 text-sm leading-relaxed">
            Unified full-stack platform combining live waste collection monitoring, Scikit-learn
            classification &amp; forecasting, Pandas/PySpark ETL pipelines, and Generative AI
            sustainability reporting.
          </p>
          <div className="space-y-3 pt-2">
            {[
              'Real-time Waste Collection & Recycling KPI Dashboards',
              'Random Forest Waste Classification, Forecasting & K-Means Zones',
              'Context-Aware AI Chatbot & Automated Sustainability Reports',
              'JWT Security with Role-Based Access Control (3 Roles)',
            ].map((item) => (
              <div key={item} className="flex items-center gap-2.5 text-sm text-eco-100">
                <CheckCircle2 className="w-4 h-4 text-eco-400 shrink-0" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 flex items-center gap-2 text-xs text-eco-300">
          <ShieldCheck className="w-4 h-4" />
          <span>Protected by bcrypt password hashing &amp; JWT authentication</span>
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2.5 mb-6">
            <EcoCityLogo className="w-9 h-9 shrink-0" />
            <div>
              <h1 className="text-lg font-bold text-slate-900">EcoCity AI</h1>
              <p className="text-xs text-slate-500">Smart Waste Management</p>
            </div>
          </div>

          <div className="card p-7 shadow-md">
            <div className="flex rounded-lg bg-slate-100 p-1 mb-6">
              <button
                type="button"
                onClick={() => {
                  setMode('login')
                  setError('')
                }}
                className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${
                  mode === 'login' ? 'bg-white text-eco-800 shadow-sm' : 'text-slate-500 hover:text-slate-700'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('register')
                  setError('')
                }}
                className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${
                  mode === 'register' ? 'bg-white text-eco-800 shadow-sm' : 'text-slate-500 hover:text-slate-700'
                }`}
              >
                Register
              </button>
            </div>

            <h2 className="text-xl font-bold text-slate-900">
              {mode === 'login' ? 'Welcome back' : 'Create your account'}
            </h2>
            <p className="text-xs text-slate-500 mt-1 mb-5">
              {mode === 'login'
                ? 'Sign in to access your city sustainability dashboard.'
                : 'Register with your operational role to get started.'}
            </p>

            {error && (
              <div className="mb-4 flex items-start gap-2 rounded-lg bg-red-50 border border-red-200 px-3 py-2.5 text-xs text-red-700">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <>
                  <div>
                    <label className="label-text">Full Name</label>
                    <input
                      type="text"
                      required
                      className="input-field"
                      placeholder="e.g. Ananya Rao"
                      value={form.full_name}
                      onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="label-text">Role</label>
                      <select
                        className="input-field"
                        value={form.role}
                        onChange={(e) => setForm({ ...form, role: e.target.value })}
                      >
                        <option>Administrator</option>
                        <option>Waste Management Officer</option>
                        <option>Recycling Center Manager</option>
                      </select>
                    </div>
                    <div>
                      <label className="label-text">Department</label>
                      <input
                        type="text"
                        className="input-field"
                        placeholder="Operations"
                        value={form.department}
                        onChange={(e) => setForm({ ...form, department: e.target.value })}
                      />
                    </div>
                  </div>
                </>
              )}

              <div>
                <label className="label-text">Email Address</label>
                <input
                  type="email"
                  required
                  className="input-field"
                  placeholder="admin@ecocity.ai"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>

              <div>
                <label className="label-text">Password</label>
                <input
                  type="password"
                  required
                  className="input-field"
                  placeholder={mode === 'register' ? 'Min 8 chars, letters + numbers' : 'Enter password'}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>

              <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
                {loading ? 'Please wait...' : mode === 'login' ? 'Sign In to Dashboard' : 'Create Account'}
                {!loading && <ArrowRight className="w-4 h-4" />}
              </button>
            </form>

            {/* Quick demo accounts */}
            <div className="mt-6 pt-5 border-t border-slate-200">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 mb-2.5">
                Quick Demo Accounts (Password: <code className="text-eco-700">Password123</code>)
              </p>
              <div className="grid grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acct) => (
                  <button
                    key={acct.email}
                    type="button"
                    onClick={() => fillDemo(acct)}
                    className="text-[11px] font-medium px-2 py-1.5 rounded-lg border border-eco-200 bg-eco-50/70 text-eco-800 hover:bg-eco-100 transition-colors"
                  >
                    {acct.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
