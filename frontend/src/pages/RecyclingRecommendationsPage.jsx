import React, { useEffect, useState } from 'react'
import { Recycle, CheckCircle2, AlertTriangle, Factory, Leaf, Sparkles } from 'lucide-react'
import { aiAPI } from '../api/client'
import { CategoryBadge, StatusBadge, SimpleMarkdown } from '../components/UI'

const CATEGORIES = ['Plastic', 'Organic', 'Paper', 'Glass', 'Metal', 'Electronic', 'General Waste']

export default function RecyclingRecommendationsPage() {
  const [form, setForm] = useState({
    category: 'Plastic',
    quantity_kg: 250,
    contamination_pct: 12,
    location_type: 'Commercial',
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [aiStatus, setAiStatus] = useState(null)

  useEffect(() => {
    aiAPI.status().then((res) => setAiStatus(res.data)).catch(() => {})
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const res = await aiAPI.recommendations({
        ...form,
        quantity_kg: Number(form.quantity_kg),
        contamination_pct: Number(form.contamination_pct),
      })
      setResult(res.data)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to generate recycling recommendations.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Recycling Recommendations</h1>
        <p className="text-sm text-slate-500">
          Tailored sorting guidance, recovery yield estimates, facility routing, and hazard notices by waste stream.
        </p>
      </div>

      {aiStatus && (
        <div
          className={`px-3.5 py-2 rounded-lg text-xs border ${
            aiStatus.active_mode === 'live_llm'
              ? 'bg-eco-50 border-eco-200 text-eco-800'
              : 'bg-amber-50 border-amber-200 text-amber-800'
          }`}
        >
          <strong>{aiStatus.active_mode === 'live_llm' ? 'Live LLM Active:' : 'Fallback Mode Active:'}</strong>{' '}
          {aiStatus.notice}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={handleSubmit} className="card p-6 space-y-4 h-fit">
          <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
            <Recycle className="w-5 h-5 text-eco-700" />
            Waste Batch Parameters
          </h2>
          <div>
            <label className="label-text">Waste Category</label>
            <select className="input-field" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label-text">Quantity (kg)</label>
            <input type="number" min="1" step="0.5" className="input-field" value={form.quantity_kg} onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })} />
          </div>
          <div>
            <label className="label-text">Contamination Level (%)</label>
            <input type="number" min="0" max="100" step="1" className="input-field" value={form.contamination_pct} onChange={(e) => setForm({ ...form, contamination_pct: e.target.value })} />
            <input
              type="range"
              min="0"
              max="80"
              className="w-full accent-eco-700 mt-1.5"
              value={form.contamination_pct}
              onChange={(e) => setForm({ ...form, contamination_pct: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Source Location Type</label>
            <select className="input-field" value={form.location_type} onChange={(e) => setForm({ ...form, location_type: e.target.value })}>
              <option>Commercial</option>
              <option>Residential</option>
              <option>Industrial</option>
              <option>Mixed</option>
            </select>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
            <Sparkles className="w-4 h-4" />
            {loading ? 'Analyzing...' : 'Get Recommendations'}
          </button>
          {error && <p className="text-xs text-red-600">{error}</p>}
        </form>

        <div className="lg:col-span-2 space-y-5">
          {!result ? (
            <div className="card py-24 text-center text-slate-400 text-sm">
              Select a waste category, batch quantity, and contamination level to generate recycling recommendations.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="card p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Category &amp; Priority</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    <CategoryBadge category={result.category} />
                    <StatusBadge value={result.priority_level} />
                  </div>
                </div>
                <div className="card p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Est. Material Recovery</p>
                  <p className="mt-1 text-2xl font-bold text-eco-800">{result.estimated_recovery_kg.toLocaleString()} kg</p>
                  <p className="text-[11px] text-slate-500">of {result.quantity_kg.toLocaleString()} kg input</p>
                </div>
                <div className="card p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500 flex items-center gap-1">
                    <Leaf className="w-3.5 h-3.5 text-eco-600" />
                    Est. CO2e Avoided
                  </p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">{result.estimated_co2_saved_kg.toLocaleString()} kg</p>
                  <p className="text-[11px] text-slate-500">Lifecycle estimate</p>
                </div>
              </div>

              <div className="card p-6 space-y-4">
                <div className="flex items-start gap-3 pb-3 border-b border-slate-100">
                  <Factory className="w-5 h-5 text-eco-700 mt-0.5 shrink-0" />
                  <div>
                    <p className="text-xs font-semibold uppercase text-slate-500">Recommended Facility &amp; Pathway</p>
                    <p className="text-sm font-bold text-slate-900 mt-0.5">{result.facility_type}</p>
                    <p className="text-xs text-slate-600 mt-1">{result.primary_method}</p>
                  </div>
                </div>

                <div className="bg-eco-50/70 border border-eco-200 rounded-lg p-4">
                  <p className="text-[11px] font-semibold uppercase text-eco-800 mb-1.5">AI Advisory Summary</p>
                  <SimpleMarkdown content={result.ai_narrative} />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-lg border border-slate-200 p-4 space-y-2">
                    <h3 className="text-xs font-bold uppercase text-slate-700 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-eco-600" />
                      Sorting &amp; Preparation Steps
                    </h3>
                    <ul className="space-y-1.5 text-xs text-slate-600">
                      {result.sorting_steps.map((step, i) => (
                        <li key={i} className="flex gap-2">
                          <span className="font-bold text-eco-700">{i + 1}.</span>
                          <span>{step}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-4 space-y-2">
                    <h3 className="text-xs font-bold uppercase text-amber-800 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      Contamination &amp; Hazard Notes
                    </h3>
                    <ul className="space-y-1.5 text-xs text-amber-900">
                      {result.hazard_notes.map((note, i) => (
                        <li key={i} className="flex gap-2">
                          <span>•</span>
                          <span>{note}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-[11px] text-slate-600 space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span>
                      <strong>Measurement vs Estimate:</strong> {result.environmental_benefit_basis}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full font-medium shrink-0 ${
                        result.is_fallback ? 'bg-amber-100 text-amber-800' : 'bg-eco-100 text-eco-800'
                      }`}
                    >
                      {result.is_fallback ? `Fallback • ${result.provider}` : `Live LLM • ${result.provider}`}
                    </span>
                  </div>
                  {result.provider_error && (
                    <p className="text-amber-700">Provider notice: {result.provider_error}</p>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
