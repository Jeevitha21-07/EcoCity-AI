import React, { useEffect, useState } from 'react'
import { FileBarChart2, Download, Sparkles, Clock, Printer, Trash2, Pencil, Check, X } from 'lucide-react'
import { aiAPI } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { SimpleMarkdown } from '../components/UI'

export default function AIReportsPage() {
  const { user, isAdmin } = useAuth()
  const [title, setTitle] = useState('EcoCity AI Municipal Sustainability Report')
  const [reportType, setReportType] = useState('Monthly Sustainability Report')
  const [reports, setReports] = useState([])
  const [activeReport, setActiveReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [aiStatus, setAiStatus] = useState(null)
  const [editingTitle, setEditingTitle] = useState(false)
  const [draftTitle, setDraftTitle] = useState('')

  useEffect(() => {
    aiAPI.status().then((res) => setAiStatus(res.data)).catch(() => {})
  }, [])

  const handleRenameReport = async () => {
    if (!activeReport || !draftTitle.trim()) return
    try {
      const res = await aiAPI.updateReport(activeReport.id, { report_title: draftTitle.trim() })
      setActiveReport(res.data)
      setReports((prev) => prev.map((r) => (r.id === res.data.id ? res.data : r)))
      setEditingTitle(false)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to rename report.')
    }
  }

  const loadReports = async () => {
    try {
      const res = await aiAPI.listReports()
      setReports(res.data)
      if (!activeReport && res.data.length > 0) setActiveReport(res.data[0])
    } catch {
      // ignore initial empty load errors
    }
  }

  useEffect(() => {
    loadReports()
  }, [])

  const handleGenerate = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const res = await aiAPI.generateReport({ report_title: title, report_type: reportType })
      setActiveReport(res.data)
      setReports((prev) => [res.data, ...prev])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to generate report.')
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = (report) => {
    const blob = new Blob([report.content_markdown], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${report.report_title.toLowerCase().replace(/[^a-z0-9]+/g, '_')}.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleDeleteReport = async (report) => {
    if (!window.confirm(`Delete report "${report.report_title}"?`)) return
    try {
      await aiAPI.deleteReport(report.id)
      const remaining = reports.filter((r) => r.id !== report.id)
      setReports(remaining)
      if (activeReport?.id === report.id) {
        setActiveReport(remaining[0] || null)
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to delete report.')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Sustainability Report Generator</h1>
        <p className="text-sm text-slate-500">
          Generates structured sustainability reports grounded directly in your live database metrics.
        </p>
      </div>

      {/* Provider Status Banner */}
      {aiStatus && (
        <div
          className={`px-3.5 py-2 rounded-lg text-xs border print:hidden ${
            aiStatus.active_mode === 'live_llm'
              ? 'bg-eco-50 border-eco-200 text-eco-800'
              : 'bg-amber-50 border-amber-200 text-amber-800'
          }`}
        >
          <strong>{aiStatus.active_mode === 'live_llm' ? 'Live LLM Active:' : 'Fallback Mode Active:'}</strong>{' '}
          {aiStatus.notice}
        </div>
      )}

      {/* Generator Form */}
      <form onSubmit={handleGenerate} className="card p-5 grid grid-cols-1 md:grid-cols-4 gap-4 items-end print:hidden">
        <div className="md:col-span-2">
          <label className="label-text">Report Title</label>
          <input
            type="text"
            required
            className="input-field"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </div>
        <div>
          <label className="label-text">Report Type</label>
          <select className="input-field" value={reportType} onChange={(e) => setReportType(e.target.value)}>
            <option>Monthly Sustainability Report</option>
            <option>Executive Waste Audit</option>
            <option>Recycling Performance Brief</option>
            <option>Zone Optimization Report</option>
          </select>
        </div>
        <button type="submit" disabled={loading} className="btn-primary py-2.5">
          <Sparkles className="w-4 h-4" />
          {loading ? 'Generating...' : 'Generate Report'}
        </button>
      </form>

      {error && <div className="card p-3 border-red-200 bg-red-50 text-red-700 text-xs">{error}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Saved Reports List */}
        <div className="card p-4 space-y-3 h-fit print:hidden">
          <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500 flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5" />
            Generated Reports ({reports.length})
          </h2>
          {reports.length === 0 ? (
            <p className="text-xs text-slate-400 py-4">No reports generated yet.</p>
          ) : (
            <div className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
              {reports.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setActiveReport(r)}
                  className={`w-full text-left p-3 rounded-lg border transition-colors ${
                    activeReport?.id === r.id
                      ? 'bg-eco-50 border-eco-300'
                      : 'bg-white border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <p className="text-xs font-semibold text-slate-800 line-clamp-1">{r.report_title}</p>
                  <p className="text-[11px] text-slate-500 mt-0.5">{r.report_type}</p>
                  <p className="text-[10px] text-slate-400 mt-1">
                    {new Date(r.created_at).toLocaleString()}
                  </p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Active Report Viewer */}
        <div className="card lg:col-span-3 overflow-hidden print:col-span-4 print:border-0 print:shadow-none">
          {!activeReport ? (
            <div className="py-24 text-center text-slate-400 text-sm flex flex-col items-center gap-2">
              <FileBarChart2 className="w-10 h-10 text-slate-300" />
              Click <strong>Generate Report</strong> to compile an AI sustainability report from live data.
            </div>
          ) : (
            <>
              <div className="px-6 py-4 bg-eco-50/60 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div className="min-w-0 flex-1">
                  {editingTitle ? (
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        className="input-field py-1 text-sm font-semibold"
                        value={draftTitle}
                        onChange={(e) => setDraftTitle(e.target.value)}
                      />
                      <button onClick={handleRenameReport} className="btn-primary px-2.5 py-1.5" title="Save title">
                        <Check className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => setEditingTitle(false)} className="btn-secondary px-2.5 py-1.5" title="Cancel">
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      <h2 className="text-base font-bold text-slate-900 truncate">{activeReport.report_title}</h2>
                      {(isAdmin || activeReport.generated_by === user?.id) && (
                        <button
                          onClick={() => {
                            setDraftTitle(activeReport.report_title)
                            setEditingTitle(true)
                          }}
                          className="text-slate-400 hover:text-eco-700 print:hidden"
                          title="Rename report"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  )}
                  <p className="text-xs text-slate-500 mt-0.5 flex flex-wrap items-center gap-2">
                    <span>{activeReport.report_type}</span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                        activeReport.is_fallback ? 'bg-amber-100 text-amber-800' : 'bg-eco-100 text-eco-800'
                      }`}
                    >
                      {activeReport.is_fallback ? 'Fallback' : 'Live LLM'}: {activeReport.provider_used}
                    </span>
                  </p>
                  {activeReport.provider_error && (
                    <p className="text-[11px] text-amber-700 mt-1">Provider notice: {activeReport.provider_error}</p>
                  )}
                </div>
                <div className="flex gap-2 print:hidden">
                  <button onClick={() => window.print()} className="btn-secondary text-xs px-3 py-1.5">
                    <Printer className="w-3.5 h-3.5" />
                    Print / PDF
                  </button>
                  <button onClick={() => handleDownload(activeReport)} className="btn-primary text-xs px-3 py-1.5">
                    <Download className="w-3.5 h-3.5" />
                    Download .md
                  </button>
                  {(isAdmin || activeReport.generated_by === user?.id) && (
                    <button
                      onClick={() => handleDeleteReport(activeReport)}
                      className="btn-secondary text-xs px-2.5 py-1.5 text-red-600 hover:bg-red-50 border-red-200"
                      title="Delete report"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
              <div className="p-6 max-h-[650px] overflow-y-auto print:max-h-none print:overflow-visible">
                <SimpleMarkdown content={activeReport.content_markdown} />
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
