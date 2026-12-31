import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts'
import { ScanSearch, CheckCircle2, AlertTriangle, Sparkles, Save } from 'lucide-react'
import { mlAPI, wasteAPI } from '../api/client'
import { CategoryBadge } from '../components/UI'

const PRESETS = [
  {
    name: 'Plastic Bottles',
    data: { moisture_pct: 6, density_kg_m3: 95, contamination_pct: 12, calorific_value_mj: 35, recyclable_potential_score: 80, unit_weight_kg: 17, quantity_kg: 140, location_type: 'Commercial' },
  },
  {
    name: 'Food / Organic',
    data: { moisture_pct: 69, density_kg_m3: 440, contamination_pct: 15, calorific_value_mj: 4.3, recyclable_potential_score: 65, unit_weight_kg: 33, quantity_kg: 310, location_type: 'Residential' },
  },
  {
    name: 'Scrap Metal',
    data: { moisture_pct: 2, density_kg_m3: 540, contamination_pct: 7, calorific_value_mj: 1.1, recyclable_potential_score: 93, unit_weight_kg: 44, quantity_kg: 125, location_type: 'Industrial' },
  },
  {
    name: 'E-Waste Batch',
    data: { moisture_pct: 2, density_kg_m3: 335, contamination_pct: 22, calorific_value_mj: 9.8, recyclable_potential_score: 72, unit_weight_kg: 28, quantity_kg: 65, location_type: 'Commercial' },
  },
]

export default function WasteClassificationPage() {
  const [form, setForm] = useState(PRESETS[0].data)
  const [result, setResult] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [saveMsg, setSaveMsg] = useState('')

  useEffect(() => {
    mlAPI
      .evaluation()
      .then((res) => setMetrics(res.data?.classification))
      .catch(() => setError('Could not load classifier evaluation metrics.'))
  }, [])

  const handleSaveAsRecord = async () => {
    if (!result) return
    setSaveMsg('')
    try {
      const res = await wasteAPI.create({
        category: result.predicted_category,
        quantity_kg: Number(form.quantity_kg),
        location: `${form.location_type} Drop-Off Point`,
        zone: 'Zone-A',
        location_type: form.location_type,
        waste_status: 'Sorted',
        recycling_status: result.is_recyclable ? 'Pending' : 'Disposed',
        moisture_pct: Number(form.moisture_pct),
        density_kg_m3: Number(form.density_kg_m3),
        contamination_pct: Number(form.contamination_pct),
        calorific_value_mj: Number(form.calorific_value_mj),
        recyclable_potential_score: Number(form.recyclable_potential_score),
        unit_weight_kg: Number(form.unit_weight_kg),
        notes: `Classified via RF model (${(result.confidence_score * 100).toFixed(1)}% confidence).`,
      })
      setSaveMsg(`Saved to Waste Records as ${res.data.waste_code}!`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to save classified record.')
    }
  }

  const handleClassify = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const payload = {
        ...form,
        moisture_pct: Number(form.moisture_pct),
        density_kg_m3: Number(form.density_kg_m3),
        contamination_pct: Number(form.contamination_pct),
        calorific_value_mj: Number(form.calorific_value_mj),
        recyclable_potential_score: Number(form.recyclable_potential_score),
        unit_weight_kg: Number(form.unit_weight_kg),
        quantity_kg: Number(form.quantity_kg),
      }
      const res = await mlAPI.classify(payload)
      setResult(res.data)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Classification failed.')
    } finally {
      setLoading(false)
    }
  }

  const probData = result
    ? Object.entries(result.class_probabilities).map(([category, prob]) => ({
        category,
        probability: Number((prob * 100).toFixed(1)),
      }))
    : []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">ML Waste Classification</h1>
        <p className="text-sm text-slate-500">
          Live inference powered by a trained <strong>Random Forest Classifier</strong> (Joblib artifact).
        </p>
      </div>

      {/* Presets */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold uppercase text-slate-500 mr-1">Sample Profiles:</span>
        {PRESETS.map((p) => (
          <button
            key={p.name}
            type="button"
            onClick={() => setForm(p.data)}
            className="px-3 py-1.5 rounded-full text-xs font-medium bg-white border border-eco-200 text-eco-800 hover:bg-eco-50 transition-colors"
          >
            {p.name}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Input Form */}
        <form onSubmit={handleClassify} className="card p-6 lg:col-span-2 space-y-4">
          <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <ScanSearch className="w-5 h-5 text-eco-700" />
            Waste Sample Features
          </h2>
          {error && <div className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg p-2.5">{error}</div>}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Moisture (%)</label>
              <input type="number" step="0.1" className="input-field" value={form.moisture_pct} onChange={(e) => setForm({ ...form, moisture_pct: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Density (kg/m³)</label>
              <input type="number" step="1" className="input-field" value={form.density_kg_m3} onChange={(e) => setForm({ ...form, density_kg_m3: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Contamination (%)</label>
              <input type="number" step="0.1" className="input-field" value={form.contamination_pct} onChange={(e) => setForm({ ...form, contamination_pct: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Calorific (MJ/kg)</label>
              <input type="number" step="0.1" className="input-field" value={form.calorific_value_mj} onChange={(e) => setForm({ ...form, calorific_value_mj: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Recyclable Score</label>
              <input type="number" step="0.1" className="input-field" value={form.recyclable_potential_score} onChange={(e) => setForm({ ...form, recyclable_potential_score: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Unit Weight (kg)</label>
              <input type="number" step="0.1" className="input-field" value={form.unit_weight_kg} onChange={(e) => setForm({ ...form, unit_weight_kg: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Batch Qty (kg)</label>
              <input type="number" step="1" className="input-field" value={form.quantity_kg} onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Location Type</label>
              <select className="input-field" value={form.location_type} onChange={(e) => setForm({ ...form, location_type: e.target.value })}>
                <option>Commercial</option>
                <option>Industrial</option>
                <option>Residential</option>
                <option>Mixed</option>
              </select>
            </div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
            <Sparkles className="w-4 h-4" />
            {loading ? 'Classifying...' : 'Classify Waste with ML'}
          </button>
        </form>

        {/* Prediction Output */}
        <div className="card p-6 lg:col-span-3 space-y-5">
          <h2 className="text-base font-bold text-slate-800">Classification Result</h2>
          {!result ? (
            <div className="py-16 text-center text-slate-400 text-sm">
              Enter waste sample attributes or choose a preset, then click <strong>Classify Waste with ML</strong>.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="rounded-xl bg-eco-50 border border-eco-200 p-4">
                  <p className="text-[11px] font-semibold uppercase text-eco-700">Predicted Category</p>
                  <div className="mt-2"><CategoryBadge category={result.predicted_category} /></div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Confidence Score</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">{(result.confidence_score * 100).toFixed(1)}%</p>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Recyclability</p>
                  <div className="mt-1.5 flex items-center gap-1.5 text-sm font-semibold">
                    {result.is_recyclable ? (
                      <><CheckCircle2 className="w-4 h-4 text-eco-600" /><span className="text-eco-700">Recyclable</span></>
                    ) : (
                      <><AlertTriangle className="w-4 h-4 text-amber-600" /><span className="text-amber-700">Residual</span></>
                    )}
                  </div>
                </div>
              </div>

              <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-2">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                  <p className="text-xs font-semibold text-slate-700">
                    Recycling Possibility: <span className="text-eco-700">{result.recycling_possibility}</span>
                  </p>
                  <button
                    type="button"
                    onClick={handleSaveAsRecord}
                    className="btn-secondary text-xs px-3 py-1.5 self-start sm:self-auto"
                  >
                    <Save className="w-3.5 h-3.5" />
                    Save as Waste Record
                  </button>
                </div>
                <p className="text-xs text-slate-600">
                  <strong>Recommended Disposal Method:</strong> {result.recommended_disposal_method}
                </p>
                {saveMsg && (
                  <p className="text-xs font-medium text-eco-700 flex items-center gap-1 pt-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {saveMsg}
                  </p>
                )}
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Class Probability Distribution (%)</h3>
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={probData} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="category" width={92} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val) => `${val}%`} />
                      <Bar dataKey="probability" radius={[0, 4, 4, 0]}>
                        {probData.map((entry) => (
                          <Cell
                            key={entry.category}
                            fill={entry.category === result.predicted_category ? '#15803d' : '#cbd5e1'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Model Evaluation Card */}
      {metrics && (
        <div className="card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-800">Classifier Evaluation Metrics (Held-Out Test Set)</h2>
              <p className="text-xs text-slate-500">
                Source: {metrics.dataset_source} • Train: {metrics.train_samples} • Test: {metrics.test_samples}
              </p>
            </div>
            <div className="flex gap-3">
              <div className="px-3 py-1.5 rounded-lg bg-eco-50 border border-eco-200 text-xs">
                Accuracy: <strong className="text-eco-800">{(metrics.accuracy * 100).toFixed(2)}%</strong>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-100 border border-slate-200 text-xs">
                Macro F1: <strong>{(metrics.macro_f1 * 100).toFixed(2)}%</strong>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            {/* Classification Report */}
            <div className="overflow-x-auto">
              <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Per-Class Classification Report</h3>
              <table className="w-full text-xs text-left border border-slate-200 rounded-lg overflow-hidden">
                <thead className="bg-slate-50 text-slate-600 uppercase">
                  <tr>
                    <th className="px-3 py-2">Category</th>
                    <th className="px-3 py-2 text-right">Precision</th>
                    <th className="px-3 py-2 text-right">Recall</th>
                    <th className="px-3 py-2 text-right">F1</th>
                    <th className="px-3 py-2 text-right">Support</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {Object.entries(metrics.classification_report).map(([cls, vals]) => (
                    <tr key={cls}>
                      <td className="px-3 py-2 font-medium">{cls}</td>
                      <td className="px-3 py-2 text-right">{(vals.precision * 100).toFixed(1)}%</td>
                      <td className="px-3 py-2 text-right">{(vals.recall * 100).toFixed(1)}%</td>
                      <td className="px-3 py-2 text-right font-semibold">{(vals.f1_score * 100).toFixed(1)}%</td>
                      <td className="px-3 py-2 text-right text-slate-500">{vals.support}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Confusion Matrix */}
            <div className="overflow-x-auto">
              <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Confusion Matrix (Actual rows × Predicted cols)</h3>
              <table className="w-full text-[11px] text-center border border-slate-200">
                <thead className="bg-slate-50">
                  <tr>
                    <th className="px-2 py-1.5 text-left">Actual \ Pred</th>
                    {metrics.confusion_matrix.labels.map((lbl) => (
                      <th key={lbl} className="px-1.5 py-1.5 font-medium text-slate-600">{lbl.slice(0, 4)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {metrics.confusion_matrix.matrix.map((row, ri) => (
                    <tr key={ri}>
                      <td className="px-2 py-1.5 text-left font-medium bg-slate-50">{metrics.confusion_matrix.labels[ri].slice(0, 8)}</td>
                      {row.map((val, ci) => (
                        <td
                          key={ci}
                          className={`px-1.5 py-1.5 font-semibold ${
                            ri === ci && val > 0
                              ? 'bg-eco-100 text-eco-900'
                              : val > 0
                              ? 'bg-amber-50 text-amber-800'
                              : 'text-slate-300'
                          }`}
                        >
                          {val}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {/* Feature Importance */}
            {metrics.feature_importance?.length > 0 && (
              <div className="xl:col-span-2 pt-2">
                <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Top Feature Importances (Random Forest)</h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={metrics.feature_importance.slice(0, 8)} layout="vertical" margin={{ left: 48 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="feature" width={150} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val) => Number(val).toFixed(4)} />
                      <Bar dataKey="importance" name="Importance" fill="#15803d" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
