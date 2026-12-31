import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  ZAxis,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell,
} from 'recharts'
import { TrendingUp, Layers, Sparkles } from 'lucide-react'
import { dashboardAPI, mlAPI } from '../api/client'
import { StatusBadge } from '../components/UI'

export default function DataAnalyticsPage() {
  const [charts, setCharts] = useState(null)
  const [evaluation, setEvaluation] = useState(null)
  const [loading, setLoading] = useState(true)

  const [predForm, setPredForm] = useState({
    month: 11,
    population: 115000,
    commercial_ratio: 0.62,
    collection_frequency: 20,
    avg_temp_c: 26,
    rainfall_mm: 70,
    festival_season: 1,
    recycling_awareness_idx: 0.65,
    location_type: 'Commercial',
  })
  const [predResult, setPredResult] = useState(null)
  const [predLoading, setPredLoading] = useState(false)
  const [predError, setPredError] = useState('')
  const [clusterForm, setClusterForm] = useState({
    avg_monthly_waste_kg: 3200,
    population: 92000,
    commercial_ratio: 0.45,
    collection_frequency: 16,
  })
  const [clusterResult, setClusterResult] = useState(null)
  const [clusterLoading, setClusterLoading] = useState(false)
  const [loadError, setLoadError] = useState('')

  useEffect(() => {
    Promise.all([dashboardAPI.getCharts(), mlAPI.evaluation()])
      .then(([cRes, eRes]) => {
        setCharts(cRes.data)
        setEvaluation(eRes.data)
      })
      .catch(() => setLoadError('Failed to load analytics or ML evaluation metrics from backend.'))
      .finally(() => setLoading(false))
  }, [])

  const handlePredict = async (e) => {
    e.preventDefault()
    setPredLoading(true)
    setPredError('')
    try {
      const res = await mlAPI.predict({
        month: Number(predForm.month),
        population: Number(predForm.population),
        commercial_ratio: Number(predForm.commercial_ratio),
        collection_frequency: Number(predForm.collection_frequency),
        avg_temp_c: Number(predForm.avg_temp_c),
        rainfall_mm: Number(predForm.rainfall_mm),
        festival_season: Number(predForm.festival_season),
        recycling_awareness_idx: Number(predForm.recycling_awareness_idx),
        location_type: predForm.location_type,
      })
      setPredResult(res.data)
    } catch (err) {
      setPredError(err?.response?.data?.detail || 'Prediction failed.')
    } finally {
      setPredLoading(false)
    }
  }

  const handleClusterTest = async (e) => {
    e.preventDefault()
    setClusterLoading(true)
    try {
      const res = await mlAPI.clusterZone({
        avg_monthly_waste_kg: Number(clusterForm.avg_monthly_waste_kg),
        population: Number(clusterForm.population),
        commercial_ratio: Number(clusterForm.commercial_ratio),
        collection_frequency: Number(clusterForm.collection_frequency),
      })
      setClusterResult(res.data)
    } finally {
      setClusterLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="py-20 text-center text-sm text-slate-500">Loading analytics &amp; ML evaluation metrics...</div>
    )
  }

  if (loadError) {
    return <div className="card p-6 border-red-200 bg-red-50 text-red-700 text-sm">{loadError}</div>
  }

  const reg = evaluation?.regression
  const clu = evaluation?.clustering

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Data Analytics &amp; ML Forecasting</h1>
        <p className="text-sm text-slate-500">
          Historical waste trends, recycling efficiency, Random Forest generation forecasting, and K-Means zone clustering.
        </p>
      </div>

      {/* Category & Zone Comparisons */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Zone Waste &amp; Recycling Comparison</h2>
          <p className="text-xs text-slate-500 mb-4">Collected vs recycled kg across all city zones (live DB)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.zone_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="zone" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="total_kg" name="Total (kg)" fill="#166534" radius={[3, 3, 0, 0]} />
                <Bar dataKey="recycled_kg" name="Recycled (kg)" fill="#4ade80" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Monthly Collection vs Pending Volume</h2>
          <p className="text-xs text-slate-500 mb-4">Track seasonal spikes and pending backlog</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts?.monthly_generation || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="collected_kg" name="Collected (kg)" stroke="#15803d" strokeWidth={2} />
                <Line type="monotone" dataKey="pending_kg" name="Pending (kg)" stroke="#f59e0b" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* ML Model 2: Waste Generation Prediction */}
      <div className="card p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-eco-700" />
              ML Model 2: Waste Generation Prediction (Random Forest Regressor)
            </h2>
            <p className="text-xs text-slate-500">
              Dataset: {reg?.dataset_source} • Train: {reg?.train_samples} • Test: {reg?.test_samples}
            </p>
          </div>
          {reg && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-lg bg-eco-50 border border-eco-200 font-semibold text-eco-800">R² = {reg.r2_score}</span>
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 border border-slate-200 font-medium">MAE = {reg.mae} kg</span>
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 border border-slate-200 font-medium">RMSE = {reg.rmse} kg</span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <form onSubmit={handlePredict} className="lg:col-span-2 space-y-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
            <h3 className="text-xs font-bold uppercase text-slate-600">Forecast Monthly Zone Waste</h3>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="label-text">Month (1–12)</label>
                <input type="number" min="1" max="12" className="input-field" value={predForm.month} onChange={(e) => setPredForm({ ...predForm, month: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Population</label>
                <input type="number" min="5000" className="input-field" value={predForm.population} onChange={(e) => setPredForm({ ...predForm, population: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Commercial Ratio</label>
                <input type="number" min="0" max="1" step="0.01" className="input-field" value={predForm.commercial_ratio} onChange={(e) => setPredForm({ ...predForm, commercial_ratio: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Pickups / Month</label>
                <input type="number" min="1" max="60" className="input-field" value={predForm.collection_frequency} onChange={(e) => setPredForm({ ...predForm, collection_frequency: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Avg Temp (°C)</label>
                <input type="number" step="0.5" className="input-field" value={predForm.avg_temp_c} onChange={(e) => setPredForm({ ...predForm, avg_temp_c: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Awareness (0–1)</label>
                <input type="number" min="0" max="1" step="0.05" className="input-field" value={predForm.recycling_awareness_idx} onChange={(e) => setPredForm({ ...predForm, recycling_awareness_idx: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Festival Season</label>
                <select className="input-field" value={predForm.festival_season} onChange={(e) => setPredForm({ ...predForm, festival_season: e.target.value })}>
                  <option value={0}>No (0)</option>
                  <option value={1}>Yes (1)</option>
                </select>
              </div>
              <div>
                <label className="label-text">Location Type</label>
                <select className="input-field" value={predForm.location_type} onChange={(e) => setPredForm({ ...predForm, location_type: e.target.value })}>
                  <option>Commercial</option>
                  <option>Residential</option>
                  <option>Industrial</option>
                  <option>Mixed</option>
                </select>
              </div>
            </div>
            <button type="submit" disabled={predLoading} className="btn-primary w-full py-2">
              <Sparkles className="w-4 h-4" />
              {predLoading ? 'Predicting...' : 'Predict Waste Generation'}
            </button>
            {predError && <p className="text-xs text-red-600">{predError}</p>}

            {predResult && (
              <div className="mt-3 p-3 rounded-lg bg-white border border-eco-300 space-y-1">
                <p className="text-[11px] font-semibold uppercase text-eco-700">Predicted Monthly Output</p>
                <p className="text-2xl font-bold text-slate-900">
                  {predResult.predicted_waste_kg.toLocaleString()} kg
                  <span className="text-xs font-normal text-slate-500 ml-2">({predResult.predicted_waste_tons} tons)</span>
                </p>
                <div className="flex items-center justify-between text-xs pt-1">
                  <span className="text-slate-600">Est. Recyclable: <strong>{predResult.estimated_recyclable_kg.toLocaleString()} kg</strong></span>
                  <StatusBadge value={predResult.zone_tier} />
                </div>
              </div>
            )}
          </form>

          {/* Actual vs Predicted Chart */}
          <div className="lg:col-span-3">
            <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Actual vs Predicted Waste (Test Set Samples)</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={(reg?.actual_vs_predicted || []).slice(0, 24)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="zone" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="actual_kg" name="Actual (kg)" stroke="#0f172a" strokeWidth={2} dot={{ r: 3 }} />
                  <Line type="monotone" dataKey="predicted_kg" name="Predicted (kg)" stroke="#16a34a" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* ML Experiment 3: K-Means Zone Clustering */}
      {clu && (
        <div className="card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Layers className="w-5 h-5 text-eco-700" />
                ML Experiment 3: K-Means Waste Zone Clustering (k=3)
              </h2>
              <p className="text-xs text-slate-500">
                Identifies High, Medium, and Low waste generation zones • Silhouette Score: <strong>{clu.silhouette_score}</strong>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {clu.cluster_summary.map((cs) => (
              <div key={cs.cluster_label} className="rounded-xl border border-slate-200 p-4 bg-slate-50/70">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold" style={{ color: cs.color }}>{cs.cluster_label}</span>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-white border border-slate-200">{cs.zone_count} zones</span>
                </div>
                <p className="text-lg font-bold text-slate-900">{cs.avg_monthly_waste_kg.toLocaleString()} kg/mo</p>
                <p className="text-xs text-slate-500 mt-0.5">Avg Recycling Rate: {cs.avg_recycling_rate_pct}%</p>
                <p className="text-[11px] text-slate-600 mt-2">Zones: {cs.zones.join(', ')}</p>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Cluster Scatter: Population vs Monthly Waste (kg)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" dataKey="population" name="Population" tick={{ fontSize: 11 }} />
                    <YAxis type="number" dataKey="avg_monthly_waste_kg" name="Avg Waste (kg)" tick={{ fontSize: 11 }} />
                    <ZAxis type="number" dataKey="commercial_ratio" range={[70, 260]} />
                    <Tooltip
                      cursor={{ strokeDasharray: '3 3' }}
                      content={({ active, payload }) => {
                        if (!active || !payload?.length) return null
                        const z = payload[0].payload
                        return (
                          <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-2.5 text-xs space-y-0.5">
                            <p className="font-bold text-slate-900">{z.zone} — {z.location}</p>
                            <p className="text-slate-600">Type: {z.location_type}</p>
                            <p className="text-slate-600">Population: {z.population.toLocaleString()}</p>
                            <p className="text-slate-600">Avg Waste: <strong>{z.avg_monthly_waste_kg.toLocaleString()} kg/mo</strong></p>
                            <p className="text-slate-600">Recycling Rate: {z.avg_recycling_rate_pct}%</p>
                            <p className="font-semibold" style={{ color: z.cluster_color }}>{z.cluster_label}</p>
                          </div>
                        )
                      }}
                    />
                    <Scatter name="Zones" data={clu.zones}>
                      {clu.zones.map((z) => (
                        <Cell key={z.zone} fill={z.cluster_color} />
                      ))}
                    </Scatter>
                  </ScatterChart>
                </ResponsiveContainer>
              </div>

              {/* Live K-Means Inference Form */}
              <form onSubmit={handleClusterTest} className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold uppercase text-slate-600">Live Zone Cluster Classifier (K-Means)</h4>
                  {clusterResult && <StatusBadge value={clusterResult.cluster_label} />}
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div>
                    <label className="label-text">Waste/mo (kg)</label>
                    <input type="number" className="input-field py-1.5 text-xs" value={clusterForm.avg_monthly_waste_kg} onChange={(e) => setClusterForm({ ...clusterForm, avg_monthly_waste_kg: e.target.value })} />
                  </div>
                  <div>
                    <label className="label-text">Population</label>
                    <input type="number" className="input-field py-1.5 text-xs" value={clusterForm.population} onChange={(e) => setClusterForm({ ...clusterForm, population: e.target.value })} />
                  </div>
                  <div>
                    <label className="label-text">Comm. Ratio</label>
                    <input type="number" step="0.01" min="0" max="1" className="input-field py-1.5 text-xs" value={clusterForm.commercial_ratio} onChange={(e) => setClusterForm({ ...clusterForm, commercial_ratio: e.target.value })} />
                  </div>
                  <div>
                    <label className="label-text">Pickups/mo</label>
                    <input type="number" className="input-field py-1.5 text-xs" value={clusterForm.collection_frequency} onChange={(e) => setClusterForm({ ...clusterForm, collection_frequency: e.target.value })} />
                  </div>
                </div>
                <button type="submit" disabled={clusterLoading} className="btn-secondary text-xs px-3 py-1.5">
                  {clusterLoading ? 'Clustering...' : 'Assign Zone Cluster (POST /ml/cluster-zone)'}
                </button>
              </form>
            </div>

            <div className="overflow-x-auto">
              <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Zone Cluster Assignments</h3>
              <table className="w-full text-xs text-left border border-slate-200">
                <thead className="bg-slate-50 text-slate-600 uppercase">
                  <tr>
                    <th className="px-3 py-2">Zone</th>
                    <th className="px-3 py-2">Type</th>
                    <th className="px-3 py-2 text-right">Avg Waste/mo</th>
                    <th className="px-3 py-2">Cluster</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {clu.zones.map((z) => (
                    <tr key={z.zone}>
                      <td className="px-3 py-2 font-medium">{z.zone} <span className="text-slate-400">({z.location})</span></td>
                      <td className="px-3 py-2 text-slate-600">{z.location_type}</td>
                      <td className="px-3 py-2 text-right font-semibold">{z.avg_monthly_waste_kg.toLocaleString()} kg</td>
                      <td className="px-3 py-2"><StatusBadge value={z.cluster_label} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
