import React, { useEffect, useState, useCallback } from 'react'
import { Plus, Search, Pencil, Trash2, X, AlertCircle, CheckCircle2, Download } from 'lucide-react'
import { wasteAPI } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { CategoryBadge, StatusBadge } from '../components/UI'

const CATEGORIES = ['Plastic', 'Paper', 'Metal', 'Glass', 'Organic', 'Electronic', 'General Waste']
const WASTE_STATUSES = ['Collected', 'Sorted', 'In Transit', 'Pending', 'Processed']
const RECYCLING_STATUSES = ['Recycled', 'Pending', 'Composted', 'Disposed', 'Under Sorting']
const ZONES = ['Zone-A', 'Zone-B', 'Zone-C', 'Zone-D', 'Zone-E', 'Zone-F', 'Zone-G', 'Zone-H', 'Zone-I', 'Zone-J', 'Zone-K', 'Zone-L']

const EMPTY_FORM = {
  category: 'Plastic',
  quantity_kg: 120,
  location: 'Central Business District',
  zone: 'Zone-A',
  location_type: 'Commercial',
  collection_date: new Date().toISOString().slice(0, 10),
  waste_status: 'Collected',
  recycling_status: 'Pending',
  moisture_pct: 15,
  contamination_pct: 12,
  notes: '',
}

export default function WasteManagementPage() {
  const { isManager } = useAuth()
  const [records, setRecords] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const pageSize = 15
  const [loading, setLoading] = useState(true)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [filterCategory, setFilterCategory] = useState('All')
  const [filterStatus, setFilterStatus] = useState('All')
  const [filterRecycling, setFilterRecycling] = useState('All')
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [message, setMessage] = useState({ type: '', text: '' })

  useEffect(() => {
    const timer = setTimeout(() => {
      setPage(1)
      setSearch(searchInput)
    }, 250)
    return () => clearTimeout(timer)
  }, [searchInput])

  const fetchRecords = useCallback(async () => {
    setLoading(true)
    try {
      const res = await wasteAPI.list({
        search: search || undefined,
        category: filterCategory,
        waste_status: filterStatus,
        recycling_status: filterRecycling,
        page,
        page_size: pageSize,
      })
      setRecords(res.data.items)
      setTotal(res.data.total)
    } catch {
      setMessage({ type: 'error', text: 'Could not fetch waste records from backend.' })
    } finally {
      setLoading(false)
    }
  }, [search, filterCategory, filterStatus, filterRecycling, page])

  useEffect(() => {
    fetchRecords()
  }, [fetchRecords])

  const openAdd = () => {
    setEditing(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (rec) => {
    setEditing(rec)
    setForm({
      category: rec.category,
      quantity_kg: rec.quantity_kg,
      location: rec.location,
      zone: rec.zone,
      location_type: rec.location_type || 'Mixed',
      collection_date: rec.collection_date,
      waste_status: rec.waste_status,
      recycling_status: rec.recycling_status,
      moisture_pct: rec.moisture_pct ?? 15,
      contamination_pct: rec.contamination_pct ?? 12,
      notes: rec.notes || '',
    })
    setModalOpen(true)
  }

  const handleExportCsv = () => {
    if (!records.length) return
    const headers = ['waste_code', 'category', 'quantity_kg', 'location', 'zone', 'collection_date', 'waste_status', 'recycling_status', 'contamination_pct']
    const rows = records.map((r) => headers.map((h) => `"${String(r[h] ?? '').replace(/"/g, '""')}"`).join(','))
    const csv = [headers.join(','), ...rows].join('\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `ecocity_waste_page_${page}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setMessage({ type: '', text: '' })
    try {
      if (editing) {
        const payload = isManager
          ? {
              waste_status: form.waste_status,
              recycling_status: form.recycling_status,
              contamination_pct: Number(form.contamination_pct),
              notes: form.notes,
            }
          : {
              ...form,
              quantity_kg: Number(form.quantity_kg),
              moisture_pct: Number(form.moisture_pct),
              contamination_pct: Number(form.contamination_pct),
            }
        await wasteAPI.update(editing.id, payload)
        setMessage({ type: 'success', text: `Updated record ${editing.waste_code}.` })
      } else {
        const res = await wasteAPI.create({
          ...form,
          quantity_kg: Number(form.quantity_kg),
          moisture_pct: Number(form.moisture_pct),
          contamination_pct: Number(form.contamination_pct),
        })
        setMessage({ type: 'success', text: `Created waste record ${res.data.waste_code}.` })
      }
      setModalOpen(false)
      fetchRecords()
    } catch (err) {
      setMessage({
        type: 'error',
        text: err?.response?.data?.detail || 'Failed to save waste record.',
      })
    }
  }

  const handleDelete = async (rec) => {
    if (!window.confirm(`Delete waste record ${rec.waste_code}? This action cannot be undone.`)) return
    try {
      await wasteAPI.remove(rec.id)
      setMessage({ type: 'success', text: `Deleted ${rec.waste_code}.` })
      fetchRecords()
    } catch (err) {
      setMessage({
        type: 'error',
        text: err?.response?.data?.detail || 'Permission denied or delete failed.',
      })
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Waste Management (CRUD)</h1>
          <p className="text-sm text-slate-500">
            Manage {total.toLocaleString()} municipal waste collection records stored in the database.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 self-start sm:self-auto">
          <button onClick={handleExportCsv} disabled={!records.length} className="btn-secondary">
            <Download className="w-4 h-4" />
            Export CSV
          </button>
          <button onClick={openAdd} className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Waste Record
          </button>
        </div>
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
          <span className="flex-1">{message.text}</span>
          <button onClick={() => setMessage({ type: '', text: '' })}><X className="w-4 h-4" /></button>
        </div>
      )}

      {/* Search & Filter Bar */}
      <div className="card p-4 grid grid-cols-1 md:grid-cols-5 gap-3">
        <div className="md:col-span-2 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            className="input-field pl-9"
            placeholder="Search by Waste ID, location, zone, or notes..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
        </div>
        <select
          className="input-field"
          value={filterCategory}
          onChange={(e) => {
            setPage(1)
            setFilterCategory(e.target.value)
          }}
        >
          <option value="All">All Categories</option>
          {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
        <select
          className="input-field"
          value={filterStatus}
          onChange={(e) => {
            setPage(1)
            setFilterStatus(e.target.value)
          }}
        >
          <option value="All">All Waste Statuses</option>
          {WASTE_STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select
          className="input-field"
          value={filterRecycling}
          onChange={(e) => {
            setPage(1)
            setFilterRecycling(e.target.value)
          }}
        >
          <option value="All">All Recycling Statuses</option>
          {RECYCLING_STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>

      {/* Records Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-semibold">Waste ID</th>
                <th className="px-4 py-3 font-semibold">Category</th>
                <th className="px-4 py-3 font-semibold">Qty (kg)</th>
                <th className="px-4 py-3 font-semibold">Location</th>
                <th className="px-4 py-3 font-semibold">Date</th>
                <th className="px-4 py-3 font-semibold">Waste Status</th>
                <th className="px-4 py-3 font-semibold">Recycling Status</th>
                <th className="px-4 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-slate-500">Loading records...</td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-slate-500">No matching waste records found.</td>
                </tr>
              ) : (
                records.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-eco-800">{rec.waste_code}</td>
                    <td className="px-4 py-3"><CategoryBadge category={rec.category} /></td>
                    <td className="px-4 py-3 font-medium">{Number(rec.quantity_kg).toLocaleString()}</td>
                    <td className="px-4 py-3 text-slate-600">{rec.location} <span className="text-xs text-slate-400">({rec.zone})</span></td>
                    <td className="px-4 py-3 text-slate-600">{rec.collection_date}</td>
                    <td className="px-4 py-3"><StatusBadge value={rec.waste_status} /></td>
                    <td className="px-4 py-3"><StatusBadge value={rec.recycling_status} /></td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <button
                        onClick={() => openEdit(rec)}
                        className="p-1.5 rounded-lg text-slate-500 hover:text-eco-700 hover:bg-eco-50 mr-1"
                        title="Edit record"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                      {!isManager && (
                        <button
                          onClick={() => handleDelete(rec)}
                          className="p-1.5 rounded-lg text-slate-500 hover:text-red-600 hover:bg-red-50"
                          title="Delete record"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
          <span>
            Showing page <strong>{page}</strong> of <strong>{totalPages}</strong> ({total} total)
          </span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="btn-secondary px-3 py-1.5 text-xs">
              Previous
            </button>
            <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)} className="btn-secondary px-3 py-1.5 text-xs">
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-lg border border-slate-200 overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-eco-50/50">
              <h2 className="text-base font-bold text-slate-900">
                {editing ? `Edit Record: ${editing.waste_code}` : 'Add New Waste Record'}
              </h2>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="p-6 space-y-4">
              {editing && isManager && (
                <div className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-800">
                  Recycling Center Manager role: you may update Waste Status, Recycling Status, and Notes.
                </div>
              )}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Category</label>
                  <select
                    className="input-field"
                    disabled={Boolean(editing && isManager)}
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                  >
                    {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label-text">Quantity (kg)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0.1"
                    required
                    disabled={Boolean(editing && isManager)}
                    className="input-field"
                    value={form.quantity_kg}
                    onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })}
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="col-span-2">
                  <label className="label-text">Location</label>
                  <input
                    type="text"
                    required
                    disabled={Boolean(editing && isManager)}
                    className="input-field"
                    value={form.location}
                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                  />
                </div>
                <div>
                  <label className="label-text">Zone</label>
                  <select
                    className="input-field"
                    disabled={Boolean(editing && isManager)}
                    value={form.zone}
                    onChange={(e) => setForm({ ...form, zone: e.target.value })}
                  >
                    {ZONES.map((z) => <option key={z}>{z}</option>)}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="label-text">Collection Date</label>
                  <input
                    type="date"
                    required
                    disabled={Boolean(editing && isManager)}
                    className="input-field"
                    value={form.collection_date}
                    onChange={(e) => setForm({ ...form, collection_date: e.target.value })}
                  />
                </div>
                <div>
                  <label className="label-text">Waste Status</label>
                  <select
                    className="input-field"
                    value={form.waste_status}
                    onChange={(e) => setForm({ ...form, waste_status: e.target.value })}
                  >
                    {WASTE_STATUSES.map((s) => <option key={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label-text">Recycling Status</label>
                  <select
                    className="input-field"
                    value={form.recycling_status}
                    onChange={(e) => setForm({ ...form, recycling_status: e.target.value })}
                  >
                    {RECYCLING_STATUSES.map((s) => <option key={s}>{s}</option>)}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="label-text">Location Type</label>
                  <select
                    className="input-field"
                    disabled={Boolean(editing && isManager)}
                    value={form.location_type}
                    onChange={(e) => setForm({ ...form, location_type: e.target.value })}
                  >
                    <option>Commercial</option>
                    <option>Industrial</option>
                    <option>Residential</option>
                    <option>Mixed</option>
                  </select>
                </div>
                <div>
                  <label className="label-text">Moisture (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    step="0.5"
                    disabled={Boolean(editing && isManager)}
                    className="input-field"
                    value={form.moisture_pct}
                    onChange={(e) => setForm({ ...form, moisture_pct: e.target.value })}
                  />
                </div>
                <div>
                  <label className="label-text">Contamination (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    step="0.5"
                    className="input-field"
                    value={form.contamination_pct}
                    onChange={(e) => setForm({ ...form, contamination_pct: e.target.value })}
                  />
                </div>
              </div>

              <div>
                <label className="label-text">Notes</label>
                <textarea
                  rows={2}
                  className="input-field"
                  placeholder="Optional inspection or sorting notes..."
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  {editing ? 'Save Changes' : 'Create Record'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
