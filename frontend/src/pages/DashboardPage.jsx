import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import {
  Scale,
  Recycle,
  Clock,
  Percent,
  Leaf,
  Package,
  FileText,
  Wrench,
  RefreshCw,
  Plus,
  FileBarChart2,
} from 'lucide-react'
import { dashboardAPI } from '../api/client'
import { StatCard, CategoryBadge, StatusBadge } from '../components/UI'

const fmtKg = (v) => `${Number(v || 0).toLocaleString(undefined, { maximumFractionDigits: 1 })} kg`

export default function DashboardPage() {
  const [stats, setStats] = useState(null)
  const [charts, setCharts] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [statsRes, chartsRes] = await Promise.all([
        dashboardAPI.getStats(),
        dashboardAPI.getCharts(),
      ])
      setStats(statsRes.data)
      setCharts(chartsRes.data)
    } catch (err) {
      setError('Failed to load dashboard metrics. Ensure the FastAPI backend is running.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  if (loading) {
    return (
      <div className="py-20 flex flex-col items-center justify-center gap-3 text-slate-500">
        <div className="w-8 h-8 border-4 border-eco-200 border-t-eco-700 rounded-full animate-spin" />
        <span className="text-sm">Loading live waste analytics from database...</span>
      </div>
    )
  }

  if (error) {
    return (
      <div className="card p-6 border-red-200 bg-red-50 text-red-700 text-sm flex items-center justify-between">
        <span>{error}</span>
        <button onClick={loadData} className="btn-secondary">Retry</button>
      </div>
    )
  }

  const cats = stats?.category_totals || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900">Main Sustainability Dashboard</h1>
            <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-50 border border-amber-200 text-amber-800">
              Seeded Synthetic Dataset
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">
            Live database overview across {stats?.total_records || 0} waste collection records
            (est. {fmtKg(stats?.estimated_co2_saved_kg)} CO2e avoided).
          </p>
        </div>
        <div className="flex flex-wrap gap-2 self-start md:self-auto">
          <button onClick={loadData} className="btn-secondary">
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <Link to="/waste" className="btn-secondary">
            <Plus className="w-4 h-4" />
            Manage Waste
          </Link>
          <Link to="/reports" className="btn-primary">
            <FileBarChart2 className="w-4 h-4" />
            AI Report
          </Link>
        </div>
      </div>

      {/* Primary KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Total Waste Collected"
          value={fmtKg(stats?.total_waste_collected_kg)}
          subtitle={`${stats?.total_records || 0} total collection entries`}
          icon={Scale}
          accent="eco"
        />
        <StatCard
          title="Total Waste Recycled"
          value={fmtKg(stats?.total_waste_recycled_kg)}
          subtitle="Recycled & composted combined"
          icon={Recycle}
          accent="teal"
        />
        <StatCard
          title="Total Pending Waste"
          value={fmtKg(stats?.total_pending_waste_kg)}
          subtitle="Awaiting sorting or dispatch"
          icon={Clock}
          accent="amber"
        />
        <StatCard
          title="Recycling Percentage"
          value={`${Number(stats?.recycling_percentage || 0).toFixed(1)}%`}
          subtitle="City-wide diversion rate"
          icon={Percent}
          accent="eco"
        />
      </div>

      {/* Category KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Organic Waste" value={fmtKg(cats.Organic)} subtitle="Compost / biogas stream" icon={Leaf} accent="eco" />
        <StatCard title="Plastic Waste" value={fmtKg(cats.Plastic)} subtitle="PET / HDPE / film" icon={Package} accent="sky" />
        <StatCard title="Paper Waste" value={fmtKg(cats.Paper)} subtitle="Cardboard & fiber" icon={FileText} accent="amber" />
        <StatCard title="Metal Waste" value={fmtKg(cats.Metal)} subtitle="Ferrous & aluminum" icon={Wrench} accent="slate" />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Daily Waste Collection */}
        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Daily Waste Collection</h2>
          <p className="text-xs text-slate-500 mb-4">Recent 14-day window (kg collected vs recycled)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.daily_collection || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="collected_kg" name="Collected (kg)" fill="#15803d" radius={[4, 4, 0, 0]} />
                <Bar dataKey="recycled_kg" name="Recycled (kg)" fill="#4ade80" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Monthly Waste Generation */}
        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Monthly Waste Generation</h2>
          <p className="text-xs text-slate-500 mb-4">Collected, recycled & pending totals by month</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts?.monthly_generation || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="collected_kg" name="Collected (kg)" stroke="#166534" fill="#bbf7d0" />
                <Area type="monotone" dataKey="recycled_kg" name="Recycled (kg)" stroke="#0ea5e9" fill="#bae6fd" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Category Distribution */}
        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Waste Category Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Share of total waste mass across 7 categories</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts?.category_distribution || []}
                  dataKey="quantity_kg"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={88}
                  paddingAngle={2}
                >
                  {(charts?.category_distribution || []).map((entry) => (
                    <Cell key={entry.category} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(val) => fmtKg(val)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recycling Performance */}
        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Recycling Performance vs Target</h2>
          <p className="text-xs text-slate-500 mb-4">Actual recycling rate (%) compared with municipal target (%)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.recycling_performance || []} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                <YAxis type="category" dataKey="category" width={92} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(val) => `${val}%`} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="actual_rate" name="Actual Rate %" fill="#16a34a" radius={[0, 4, 4, 0]} />
                <Bar dataKey="target_rate" name="Target Rate %" fill="#cbd5e1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Collection Trends Line Chart */}
      <div className="card p-5">
        <h2 className="text-sm font-bold text-slate-800 mb-1">Waste Collection &amp; Diversion Trends</h2>
        <p className="text-xs text-slate-500 mb-4">Monthly recycling rate (%) trend over time</p>
        <div className="h-60">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={charts?.collection_trends || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
              <Tooltip formatter={(val) => `${val}%`} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="recycling_rate"
                name="Recycling Rate (%)"
                stroke="#15803d"
                strokeWidth={2.5}
                dot={{ r: 4, fill: '#15803d' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Activities */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-800">Recent Waste Collection Activities</h2>
            <p className="text-xs text-slate-500">Latest entries recorded in the database</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3 font-semibold">Waste ID</th>
                <th className="px-5 py-3 font-semibold">Category</th>
                <th className="px-5 py-3 font-semibold">Quantity</th>
                <th className="px-5 py-3 font-semibold">Location</th>
                <th className="px-5 py-3 font-semibold">Date</th>
                <th className="px-5 py-3 font-semibold">Waste Status</th>
                <th className="px-5 py-3 font-semibold">Recycling Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(stats?.recent_activities || []).map((row) => (
                <tr key={row.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 font-mono text-xs font-semibold text-eco-800">{row.waste_code}</td>
                  <td className="px-5 py-3"><CategoryBadge category={row.category} /></td>
                  <td className="px-5 py-3 font-medium">{fmtKg(row.quantity_kg)}</td>
                  <td className="px-5 py-3 text-slate-600">{row.location} <span className="text-xs text-slate-400">({row.zone})</span></td>
                  <td className="px-5 py-3 text-slate-600">{row.collection_date}</td>
                  <td className="px-5 py-3"><StatusBadge value={row.waste_status} /></td>
                  <td className="px-5 py-3"><StatusBadge value={row.recycling_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
