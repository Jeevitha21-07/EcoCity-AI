import React, { useEffect, useState } from 'react'
import {
  UserCheck,
  Shield,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Save,
  UserPlus,
  Tags,
  Plus,
} from 'lucide-react'
import { usersAPI, healthAPI, categoriesAPI } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { StatusBadge } from '../components/UI'

const ROLES = ['Administrator', 'Waste Management Officer', 'Recycling Center Manager']

export default function SettingsPage() {
  const { user, isAdmin, refreshUser } = useAuth()
  const [profile, setProfile] = useState({
    full_name: user?.full_name || '',
    department: user?.department || '',
  })
  const [users, setUsers] = useState([])
  const [categories, setCategories] = useState([])
  const [health, setHealth] = useState(null)
  const [message, setMessage] = useState({ type: '', text: '' })

  const [showAddUser, setShowAddUser] = useState(false)
  const [newUser, setNewUser] = useState({
    full_name: '',
    email: '',
    password: 'Password123',
    role: 'Waste Management Officer',
    department: 'Municipal Operations',
  })

  const [showAddCategory, setShowAddCategory] = useState(false)
  const [newCat, setNewCat] = useState({
    name: '',
    is_recyclable: true,
    recycling_rate_target: 70,
    disposal_method: '',
    color_hex: '#16a34a',
  })

  const loadAdminUsers = async () => {
    if (!isAdmin) return
    try {
      const res = await usersAPI.list()
      setUsers(res.data)
    } catch {
      // ignore unauthorized
    }
  }

  const loadCategories = async () => {
    try {
      const res = await categoriesAPI.list()
      setCategories(res.data)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    loadAdminUsers()
    loadCategories()
    healthAPI.check().then((res) => setHealth(res.data)).catch(() => {})
  }, [isAdmin])

  const handleSaveProfile = async (e) => {
    e.preventDefault()
    setMessage({ type: '', text: '' })
    try {
      await usersAPI.update(user.id, profile)
      await refreshUser()
      setMessage({ type: 'success', text: 'Profile updated successfully.' })
      loadAdminUsers()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Profile update failed.' })
    }
  }

  const handleCreateUser = async (e) => {
    e.preventDefault()
    setMessage({ type: '', text: '' })
    try {
      const res = await usersAPI.create(newUser)
      setMessage({ type: 'success', text: `Created user account ${res.data.email}.` })
      setNewUser({
        full_name: '',
        email: '',
        password: 'Password123',
        role: 'Waste Management Officer',
        department: 'Municipal Operations',
      })
      setShowAddUser(false)
      loadAdminUsers()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to create user.' })
    }
  }

  const handleRoleChange = async (targetUser, newRole) => {
    try {
      await usersAPI.update(targetUser.id, { role: newRole })
      setMessage({ type: 'success', text: `Updated role for ${targetUser.email} to ${newRole}.` })
      loadAdminUsers()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Role update failed.' })
    }
  }

  const handleToggleActive = async (targetUser) => {
    try {
      await usersAPI.update(targetUser.id, { is_active: !targetUser.is_active })
      setMessage({ type: 'success', text: `Updated account status for ${targetUser.email}.` })
      loadAdminUsers()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Status update failed.' })
    }
  }

  const handleDeleteUser = async (targetUser) => {
    if (!window.confirm(`Permanently delete user ${targetUser.email}?`)) return
    try {
      await usersAPI.remove(targetUser.id)
      setMessage({ type: 'success', text: `Deleted user ${targetUser.email}.` })
      loadAdminUsers()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Delete failed.' })
    }
  }

  const handleCreateCategory = async (e) => {
    e.preventDefault()
    setMessage({ type: '', text: '' })
    try {
      const res = await categoriesAPI.create({
        ...newCat,
        recycling_rate_target: Number(newCat.recycling_rate_target),
      })
      setMessage({ type: 'success', text: `Added waste category "${res.data.name}".` })
      setNewCat({
        name: '',
        is_recyclable: true,
        recycling_rate_target: 70,
        disposal_method: '',
        color_hex: '#16a34a',
      })
      setShowAddCategory(false)
      loadCategories()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to add category.' })
    }
  }

  const handleUpdateTarget = async (cat, newTarget) => {
    const num = Number(newTarget)
    if (Number.isNaN(num) || num < 0 || num > 100) return
    try {
      await categoriesAPI.update(cat.id, { recycling_rate_target: num })
      setMessage({ type: 'success', text: `Updated target for "${cat.name}" to ${num}%.` })
      loadCategories()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to update category.' })
    }
  }

  const handleDeleteCategory = async (cat) => {
    if (!window.confirm(`Delete waste category "${cat.name}"?`)) return
    try {
      await categoriesAPI.remove(cat.id)
      setMessage({ type: 'success', text: `Deleted waste category "${cat.name}".` })
      loadCategories()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to delete category.' })
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings, Categories &amp; User Management</h1>
        <p className="text-sm text-slate-500">
          Manage your profile, waste category targets, system runtime status, and RBAC accounts.
        </p>
      </div>

      {message.text && (
        <div
          className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm border ${
            message.type === 'success'
              ? 'bg-eco-50 border-eco-200 text-eco-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {message.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{message.text}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Form */}
        <form onSubmit={handleSaveProfile} className="card p-6 lg:col-span-2 space-y-4">
          <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <UserCheck className="w-5 h-5 text-eco-700" />
            My Profile
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text">Full Name</label>
              <input
                type="text"
                className="input-field"
                value={profile.full_name}
                onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text">Email (Read-only)</label>
              <input type="text" disabled className="input-field bg-slate-50 text-slate-500" value={user?.email || ''} />
            </div>
            <div>
              <label className="label-text">Department</label>
              <input
                type="text"
                className="input-field"
                value={profile.department}
                onChange={(e) => setProfile({ ...profile, department: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text">Assigned Role</label>
              <input type="text" disabled className="input-field bg-slate-50 text-eco-800 font-medium" value={user?.role || ''} />
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Save className="w-4 h-4" />
            Save Profile
          </button>
        </form>

        {/* System Status */}
        <div className="card p-6 space-y-3">
          <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <Shield className="w-5 h-5 text-eco-700" />
            Runtime Status
          </h2>
          {health ? (
            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-500">Backend API</span>
                <StatusBadge value="Active" />
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-500">Database Engine</span>
                <span className="font-semibold text-slate-800">{health.database_engine}</span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-500">ML Models Loaded</span>
                <span className={`font-semibold ${health.ml_models_loaded ? 'text-eco-700' : 'text-red-600'}`}>
                  {health.ml_models_loaded ? 'Yes (3 Joblib)' : 'No'}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-500">External LLM Key</span>
                <span className="font-semibold text-slate-700">
                  {health.llm_configured ? 'Configured' : 'Fallback Mode'}
                </span>
              </div>
              <div className="flex justify-between py-1.5">
                <span className="text-slate-500">AWS S3 Integration</span>
                <span className="font-semibold text-slate-700">
                  {health.s3_configured ? 'Configured' : 'Local Storage'}
                </span>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Checking backend status...</p>
          )}
        </div>
      </div>

      {/* Waste Categories CRUD (DB-backed) */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <Tags className="w-4 h-4 text-eco-700" />
              Waste Categories &amp; Recycling Targets ({categories.length})
            </h2>
            <p className="text-xs text-slate-500">
              Loaded live from <code className="text-eco-700">GET /categories</code>. Administrators can add, update targets, or delete categories.
            </p>
          </div>
          {isAdmin && (
            <button onClick={() => setShowAddCategory((s) => !s)} className="btn-secondary text-xs px-3 py-1.5">
              <Plus className="w-3.5 h-3.5" />
              {showAddCategory ? 'Close' : 'Add Category'}
            </button>
          )}
        </div>

        {isAdmin && showAddCategory && (
          <form onSubmit={handleCreateCategory} className="p-4 bg-eco-50/50 border-b border-slate-200 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
            <div>
              <label className="label-text">Name</label>
              <input required className="input-field py-1.5 text-xs" value={newCat.name} onChange={(e) => setNewCat({ ...newCat, name: e.target.value })} placeholder="e.g. Textiles" />
            </div>
            <div>
              <label className="label-text">Target Rate (%)</label>
              <input required type="number" min="0" max="100" className="input-field py-1.5 text-xs" value={newCat.recycling_rate_target} onChange={(e) => setNewCat({ ...newCat, recycling_rate_target: e.target.value })} />
            </div>
            <div className="md:col-span-2">
              <label className="label-text">Disposal Method</label>
              <input required className="input-field py-1.5 text-xs" value={newCat.disposal_method} onChange={(e) => setNewCat({ ...newCat, disposal_method: e.target.value })} placeholder="Sorting and recycling pathway" />
            </div>
            <button type="submit" className="btn-primary py-1.5 text-xs">Save Category</button>
          </form>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-2.5">Category</th>
                <th className="px-5 py-2.5">Recyclable</th>
                <th className="px-5 py-2.5">Target Rate (%)</th>
                <th className="px-5 py-2.5">Disposal Method</th>
                {isAdmin && <th className="px-5 py-2.5 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {categories.map((cat) => (
                <tr key={cat.id} className="hover:bg-slate-50">
                  <td className="px-5 py-2.5 font-semibold text-slate-800 flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: cat.color_hex }} />
                    {cat.name}
                  </td>
                  <td className="px-5 py-2.5">{cat.is_recyclable ? 'Yes' : 'No'}</td>
                  <td className="px-5 py-2.5">
                    {isAdmin ? (
                      <input
                        type="number"
                        min="0"
                        max="100"
                        defaultValue={cat.recycling_rate_target}
                        onBlur={(e) => {
                          if (Number(e.target.value) !== cat.recycling_rate_target) {
                            handleUpdateTarget(cat, e.target.value)
                          }
                        }}
                        className="input-field py-1 px-2 text-xs w-20"
                      />
                    ) : (
                      <span>{cat.recycling_rate_target}%</span>
                    )}
                  </td>
                  <td className="px-5 py-2.5 text-slate-600">{cat.disposal_method}</td>
                  {isAdmin && (
                    <td className="px-5 py-2.5 text-right">
                      <button
                        onClick={() => handleDeleteCategory(cat)}
                        className="p-1 text-slate-400 hover:text-red-600"
                        title="Delete category"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Role Permission Matrix */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-bold text-slate-800">Role-Based Access Control (RBAC) Matrix</h2>
          <p className="text-xs text-slate-500">Permissions enforced server-side via JWT dependencies on every FastAPI route.</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-2.5">Capability</th>
                <th className="px-5 py-2.5 text-center">Administrator</th>
                <th className="px-5 py-2.5 text-center">Waste Officer</th>
                <th className="px-5 py-2.5 text-center">Recycling Manager</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {[
                ['Dashboard, Analytics, ML & AI Features', 'Yes', 'Yes', 'Yes'],
                ['Create Waste Record', 'Yes', 'Yes', 'Yes'],
                ['Edit Waste Record Details', 'Full', 'Full', 'Status & Notes only'],
                ['Delete Waste Record', 'Yes', 'Yes', 'No (403)'],
                ['Upload CSV / Run ETL / Delete Job', 'Yes', 'Yes', 'No (403)'],
                ['Manage Waste Categories (POST/PUT/DELETE)', 'Yes', 'No (403)', 'No (403)'],
                ['Manage Users, Roles & Accounts', 'Yes', 'No (403)', 'No (403)'],
              ].map(([cap, a, o, m]) => (
                <tr key={cap}>
                  <td className="px-5 py-2.5 font-medium text-slate-700">{cap}</td>
                  <td className="px-5 py-2.5 text-center text-eco-700 font-semibold">{a}</td>
                  <td className="px-5 py-2.5 text-center text-slate-700">{o}</td>
                  <td className="px-5 py-2.5 text-center text-slate-600">{m}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Admin User Management Table */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-slate-800">User Listing &amp; Role Management</h2>
            <p className="text-xs text-slate-500">
              Role-based permissions are strictly enforced on the FastAPI backend.
            </p>
          </div>
          {isAdmin && (
            <button onClick={() => setShowAddUser((s) => !s)} className="btn-primary text-xs px-3 py-1.5">
              <UserPlus className="w-3.5 h-3.5" />
              {showAddUser ? 'Close' : 'Add User'}
            </button>
          )}
        </div>

        {isAdmin && showAddUser && (
          <form onSubmit={handleCreateUser} className="p-4 bg-eco-50/50 border-b border-slate-200 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
            <div>
              <label className="label-text">Full Name</label>
              <input required className="input-field py-1.5 text-xs" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Email</label>
              <input required type="email" className="input-field py-1.5 text-xs" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Password</label>
              <input required type="password" className="input-field py-1.5 text-xs" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Role</label>
              <select className="input-field py-1.5 text-xs" value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}>
                {ROLES.map((r) => <option key={r}>{r}</option>)}
              </select>
            </div>
            <button type="submit" className="btn-primary py-1.5 text-xs">Create Account</button>
          </form>
        )}

        {!isAdmin ? (
          <div className="p-8 text-center text-sm text-slate-500">
            Administrator privileges are required to view and manage other user accounts. Your current role is <strong>{user?.role}</strong>.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">User</th>
                  <th className="px-5 py-3">Department</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3">
                      <p className="font-semibold text-slate-800">{u.full_name}</p>
                      <p className="text-xs text-slate-500">{u.email}</p>
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-600">{u.department}</td>
                    <td className="px-5 py-3">
                      <select
                        className="input-field py-1.5 text-xs"
                        value={u.role}
                        onChange={(e) => handleRoleChange(u, e.target.value)}
                      >
                        {ROLES.map((r) => <option key={r}>{r}</option>)}
                      </select>
                    </td>
                    <td className="px-5 py-3">
                      <button onClick={() => handleToggleActive(u)} disabled={u.id === user.id} title="Toggle status">
                        <StatusBadge value={u.is_active ? 'Active' : 'Failed'} />
                      </button>
                    </td>
                    <td className="px-5 py-3 text-right">
                      {u.id !== user.id && (
                        <button
                          onClick={() => handleDeleteUser(u)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50"
                          title="Delete user"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
