import React, { useEffect, useMemo, useState } from 'react'
import {
  UploadCloud,
  Download,
  Database,
  CheckCircle2,
  AlertCircle,
  FileSpreadsheet,
  Terminal,
  Trash2,
  Flame,
  Play,
} from 'lucide-react'
import { etlAPI } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { StatCard, StatusBadge } from '../components/UI'

export default function DatasetETLPage() {
  const { isManager } = useAuth()
  const [statusData, setStatusData] = useState(null)
  const [pysparkData, setPysparkData] = useState(null)
  const [pysparkTab, setPysparkTab] = useState('category')
  const [pysparkRunning, setPysparkRunning] = useState(false)
  const [file, setFile] = useState(null)
  const [loadToDb, setLoadToDb] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })

  const fetchStatus = async () => {
    try {
      const res = await etlAPI.status()
      setStatusData(res.data)
    } catch {
      // silent
    }
  }

  const fetchPysparkStatus = async () => {
    try {
      const res = await etlAPI.pysparkStatus()
      setPysparkData(res.data)
    } catch {
      // silent
    }
  }

  useEffect(() => {
    fetchStatus()
    fetchPysparkStatus()
  }, [])

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    setMessage({ type: '', text: '' })
    try {
      const res = await etlAPI.upload(file, loadToDb)
      setMessage({
        type: 'success',
        text: `Pandas ETL completed for "${res.data.filename}". Cleaned ${res.data.cleaned_records} records (${res.data.records_loaded_db} loaded into database).`,
      })
      setFile(null)
      fetchStatus()
    } catch (err) {
      setMessage({
        type: 'error',
        text: err?.response?.data?.detail || 'CSV upload / Pandas ETL failed.',
      })
    } finally {
      setUploading(false)
    }
  }

  const handleDownload = async (jobId = null, filename = 'ecocity_cleaned.csv') => {
    try {
      const res = await etlAPI.download(jobId)
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }))
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      setMessage({ type: 'error', text: 'Failed to download Pandas-processed CSV file.' })
    }
  }

  const handleDownloadSample = async () => {
    try {
      const res = await etlAPI.downloadSample()
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }))
      const a = document.createElement('a')
      a.href = url
      a.download = 'ecocity_sample_upload_raw.csv'
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      setMessage({ type: 'error', text: 'Sample CSV file is unavailable on the server.' })
    }
  }

  const handleDeleteJob = async (job) => {
    if (!window.confirm(`Delete ETL job record "${job.filename}" and its temporary files?`)) return
    try {
      await etlAPI.deleteJob(job.id)
      setMessage({ type: 'success', text: `Deleted Pandas ETL job "${job.filename}".` })
      fetchStatus()
    } catch (err) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to delete ETL job.' })
    }
  }

  const handleRunPyspark = async () => {
    setPysparkRunning(true)
    setMessage({ type: '', text: '' })
    try {
      const res = await etlAPI.runPyspark()
      const s = res.data.summary
      setMessage({
        type: 'success',
        text: `PySpark ETL completed in ${s.duration_seconds}s (${s.total_records} raw → ${s.cleaned_records} cleaned rows).`,
      })
      fetchPysparkStatus()
    } catch (err) {
      setMessage({
        type: 'error',
        text: err?.response?.data?.detail || 'PySpark ETL execution failed. Verify Java 17 & PySpark.',
      })
    } finally {
      setPysparkRunning(false)
    }
  }

  const handleDownloadPyspark = async (artifact, filename) => {
    try {
      const res = await etlAPI.downloadPyspark(artifact)
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }))
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setMessage({
        type: 'error',
        text: err?.response?.data?.detail || `PySpark ${artifact} CSV is not available yet.`,
      })
    }
  }

  const latest = statusData?.latest_job
  const latestSummary = useMemo(() => {
    if (!latest?.summary_json) return null
    try {
      return JSON.parse(latest.summary_json)
    } catch {
      return null
    }
  }, [latest])

  const sparkPrereq = pysparkData?.prerequisites
  const sparkSummary = pysparkData?.summary

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dataset &amp; ETL Pipeline</h1>
          <p className="text-sm text-slate-500">
            Interactive <strong>Pandas ETL</strong> (live CSV uploads) alongside the{' '}
            <strong>Apache Spark (PySpark)</strong> distributed ETL demonstration.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 self-start sm:self-auto">
          <button onClick={handleDownloadSample} className="btn-secondary">
            <FileSpreadsheet className="w-4 h-4" />
            Sample Raw CSV
          </button>
          <button
            onClick={() => handleDownload(null, 'ecocity_waste_management_clean.csv')}
            className="btn-secondary"
          >
            <Download className="w-4 h-4" />
            Pandas Cleaned CSV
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
          {message.type === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
          <span>{message.text}</span>
        </div>
      )}

      {/* ================================================================== */}
      {/* SECTION 1: PANDAS ETL (Live CSV Uploads -> Database)               */}
      {/* ================================================================== */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <span className="px-2.5 py-1 rounded-full bg-eco-100 text-eco-800 text-xs font-bold uppercase">
            Pandas ETL
          </span>
          <h2 className="text-base font-bold text-slate-800">Live CSV Upload &amp; Database Ingestion</h2>
        </div>

        <form onSubmit={handleUpload} className="card p-6 space-y-4">
          <div className="flex flex-col items-center justify-center border-2 border-dashed border-eco-300 bg-eco-50/40 rounded-xl p-8 text-center">
            <UploadCloud className="w-10 h-10 text-eco-600 mb-2" />
            <p className="text-sm font-semibold text-slate-800">
              {file ? file.name : 'Select a CSV dataset to run Pandas ETL cleaning'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Handles missing values, duplicates, invalid negative rows, category standardization &amp; derived columns.
            </p>
            <input
              type="file"
              accept=".csv"
              disabled={isManager}
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="mt-4 text-xs text-slate-600 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-eco-700 file:text-white hover:file:bg-eco-800 cursor-pointer"
            />
            {isManager && (
              <p className="text-xs text-amber-700 mt-3">
                Note: CSV upload is restricted to Administrators and Waste Management Officers.
              </p>
            )}
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <label className="inline-flex items-center gap-2 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={loadToDb}
                onChange={(e) => setLoadToDb(e.target.checked)}
                className="rounded border-slate-300 text-eco-700 focus:ring-eco-500"
              />
              Also load cleaned records into the active Waste Records database (updates Dashboard)
            </label>
            <button type="submit" disabled={!file || uploading || isManager} className="btn-primary px-6">
              <Database className="w-4 h-4" />
              {uploading ? 'Processing Pandas ETL...' : 'Run Pandas ETL'}
            </button>
          </div>
        </form>

        {/* Latest Pandas ETL Job KPIs */}
        {latest && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
                <FileSpreadsheet className="w-4 h-4 text-eco-700" />
                Latest Pandas Run: <span className="font-mono text-eco-800">{latest.filename}</span>
              </h3>
              <StatusBadge value={latest.status} />
            </div>
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard title="Total Records" value={latest.total_records} accent="slate" />
              <StatCard title="Missing Values" value={latest.missing_values_found} subtitle="Imputed" accent="amber" />
              <StatCard title="Duplicates" value={latest.duplicate_records_found} subtitle="Removed" accent="rose" />
              <StatCard title="Cleaned Records" value={latest.cleaned_records} subtitle="Validated" accent="eco" />
              <StatCard title="Loaded to DB" value={latest.records_loaded_db} subtitle="Live rows" accent="teal" />
            </div>

            {latestSummary?.category_aggregation?.length > 0 && (
              <div className="card overflow-hidden">
                <div className="px-5 py-3 border-b border-slate-200 bg-eco-50/40">
                  <h4 className="text-xs font-bold uppercase text-eco-900">
                    Pandas Category Aggregation (latest uploaded CSV)
                  </h4>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-2">Category</th>
                        <th className="px-4 py-2 text-right">Records</th>
                        <th className="px-4 py-2 text-right">Total Qty (kg)</th>
                        <th className="px-4 py-2 text-right">Avg Qty (kg)</th>
                        <th className="px-4 py-2 text-right">Recycled Count</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {latestSummary.category_aggregation.map((row) => (
                        <tr key={row.category}>
                          <td className="px-4 py-2 font-medium text-slate-800">{row.category}</td>
                          <td className="px-4 py-2 text-right">{row.record_count}</td>
                          <td className="px-4 py-2 text-right font-semibold">{Number(row.total_quantity_kg).toLocaleString()}</td>
                          <td className="px-4 py-2 text-right">{Number(row.avg_quantity_kg).toLocaleString()}</td>
                          <td className="px-4 py-2 text-right text-eco-700 font-medium">{row.recycled_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Pandas Job History */}
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <h3 className="text-sm font-bold text-slate-800">Pandas ETL Job History</h3>
            <p className="text-xs text-slate-500">Audit trail of uploaded CSV datasets</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Filename</th>
                  <th className="px-4 py-3 text-right">Total</th>
                  <th className="px-4 py-3 text-right">Missing</th>
                  <th className="px-4 py-3 text-right">Duplicates</th>
                  <th className="px-4 py-3 text-right">Invalid</th>
                  <th className="px-4 py-3 text-right">Cleaned</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(!statusData?.jobs || statusData.jobs.length === 0) ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                      No uploaded Pandas ETL jobs yet. Try uploading <code className="text-eco-700">dataset/sample_upload.csv</code>.
                    </td>
                  </tr>
                ) : (
                  statusData.jobs.map((job) => (
                    <tr key={job.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-medium text-slate-800">{job.filename}</td>
                      <td className="px-4 py-3 text-right">{job.total_records}</td>
                      <td className="px-4 py-3 text-right text-amber-700">{job.missing_values_found}</td>
                      <td className="px-4 py-3 text-right text-rose-700">{job.duplicate_records_found}</td>
                      <td className="px-4 py-3 text-right">{job.invalid_records_removed}</td>
                      <td className="px-4 py-3 text-right font-semibold text-eco-800">{job.cleaned_records}</td>
                      <td className="px-4 py-3"><StatusBadge value={job.status} /></td>
                      <td className="px-4 py-3 text-right whitespace-nowrap space-x-3">
                        <button
                          onClick={() => handleDownload(job.id, `cleaned_${job.filename}`)}
                          className="text-eco-700 hover:underline font-medium inline-flex items-center gap-1"
                        >
                          <Download className="w-3.5 h-3.5" /> CSV
                        </button>
                        {!isManager && (
                          <button
                            onClick={() => handleDeleteJob(job)}
                            className="text-slate-400 hover:text-red-600 inline-flex items-center"
                            title="Delete ETL job"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* ================================================================== */}
      {/* SECTION 2: APACHE SPARK / PYSPARK ETL DEMONSTRATION                */}
      {/* ================================================================== */}
      <section className="space-y-4 pt-2">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold uppercase inline-flex items-center gap-1">
              <Flame className="w-3.5 h-3.5" />
              PySpark ETL
            </span>
            <h2 className="text-base font-bold text-slate-800">
              Apache Spark Distributed ETL Demonstration
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleRunPyspark}
              disabled={pysparkRunning || isManager || !sparkPrereq?.ready}
              className="btn-primary text-xs px-4 py-2"
            >
              <Play className="w-3.5 h-3.5" />
              {pysparkRunning ? 'Running Spark Job...' : 'Run PySpark ETL'}
            </button>
          </div>
        </div>

        {/* Runtime prerequisites card */}
        <div className="card p-4 bg-amber-50/40 border-amber-200 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 text-xs">
          <div className="space-y-1">
            <p className="font-semibold text-slate-800 flex items-center gap-2">
              <Terminal className="w-4 h-4 text-amber-700" />
              Spark Runtime Environment
            </p>
            {sparkPrereq ? (
              <p className="text-slate-600">
                PySpark: <strong>{sparkPrereq.pyspark_installed ? `v${sparkPrereq.pyspark_version}` : 'Not installed'}</strong>
                {' • '}Java: <strong>{sparkPrereq.java_available ? 'Detected' : 'Missing'}</strong>
                {' • '}JAVA_HOME: <code className="text-slate-800">{sparkPrereq.java_home || 'Not set'}</code>
                {' • '}Hadoop Native (`winutils`): <strong>{sparkPrereq.hadoop_home_configured ? 'Configured' : 'Unset (CSV fallback active)'}</strong>
              </p>
            ) : (
              <p className="text-slate-500">Checking Java &amp; PySpark runtime...</p>
            )}
            {sparkPrereq?.issues?.length > 0 && (
              <p className="text-red-700 font-medium">{sparkPrereq.issues.join(' | ')}</p>
            )}
          </div>
          <pre className="bg-eco-950 text-eco-100 text-[11px] rounded-lg px-3 py-2 overflow-x-auto shrink-0">
            python etl/pyspark_etl_demo.py
          </pre>
        </div>

        {!sparkSummary ? (
          <div className="card p-8 text-center text-sm text-slate-500">
            No PySpark execution summary found yet. Click <strong>Run PySpark ETL</strong> or execute{' '}
            <code className="text-eco-800">python etl/pyspark_etl_demo.py</code>.
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard title="Raw Rows" value={sparkSummary.total_records} subtitle={sparkSummary.source_file} accent="slate" />
              <StatCard title="Missing Cells" value={sparkSummary.missing_values_found} subtitle="Audited & imputed" accent="amber" />
              <StatCard title="Duplicates" value={sparkSummary.duplicate_records_removed} subtitle={`Exact: ${sparkSummary.exact_duplicates_removed}`} accent="rose" />
              <StatCard title="Invalid Removed" value={sparkSummary.invalid_records_removed} subtitle="qty ≤ 0 filtered" accent="violet" />
              <StatCard title="Cleaned Rows" value={sparkSummary.cleaned_records} subtitle={`${sparkSummary.duration_seconds}s runtime`} accent="eco" />
            </div>

            {/* PySpark Export Bar */}
            <div className="card p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div className="text-xs text-slate-600">
                <p>
                  <strong>Engine:</strong> {sparkSummary.engine} (v{sparkSummary.pyspark_version}) •{' '}
                  <strong>Processed:</strong> {new Date(sparkSummary.processed_at).toLocaleString()}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  <strong>Export Method:</strong> <code>{sparkSummary.export_method}</code>
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => handleDownloadPyspark('cleaned', 'pyspark_waste_management_clean.csv')}
                  className="btn-secondary text-xs px-3 py-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Cleaned CSV
                </button>
                <button
                  onClick={() => handleDownloadPyspark('category', 'pyspark_category_agg.csv')}
                  className="btn-secondary text-xs px-3 py-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Category CSV
                </button>
                <button
                  onClick={() => handleDownloadPyspark('monthly', 'pyspark_monthly_agg.csv')}
                  className="btn-secondary text-xs px-3 py-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Monthly CSV
                </button>
                <button
                  onClick={() => handleDownloadPyspark('zone', 'pyspark_zone_agg.csv')}
                  className="btn-secondary text-xs px-3 py-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Zone CSV
                </button>
              </div>
            </div>

            {/* PySpark Results Tabs */}
            <div className="card overflow-hidden">
              <div className="px-4 py-2.5 bg-slate-50 border-b border-slate-200 flex flex-wrap gap-2">
                {[
                  { id: 'category', label: 'Category Aggregation' },
                  { id: 'monthly', label: 'Monthly Aggregation' },
                  { id: 'zone', label: 'Zone-Wise Ranking' },
                  { id: 'schema', label: `Inferred Schema (${sparkSummary.schema?.length || 0} cols)` },
                ].map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setPysparkTab(t.id)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                      pysparkTab === t.id
                        ? 'bg-amber-600 text-white shadow-sm'
                        : 'text-slate-600 hover:bg-slate-200/70'
                    }`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>

              <div className="overflow-x-auto">
                {pysparkTab === 'category' && (
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-2.5">Category</th>
                        <th className="px-4 py-2.5 text-right">Records</th>
                        <th className="px-4 py-2.5 text-right">Total Waste (kg)</th>
                        <th className="px-4 py-2.5 text-right">Avg Waste (kg)</th>
                        <th className="px-4 py-2.5 text-right">Est. CO2e Saved (kg)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(sparkSummary.category_aggregation || []).map((row) => (
                        <tr key={row.category} className="hover:bg-slate-50">
                          <td className="px-4 py-2.5 font-semibold text-slate-800">{row.category}</td>
                          <td className="px-4 py-2.5 text-right">{row.total_records}</td>
                          <td className="px-4 py-2.5 text-right font-semibold">{Number(row.total_waste_kg).toLocaleString()}</td>
                          <td className="px-4 py-2.5 text-right">{Number(row.avg_waste_kg).toLocaleString()}</td>
                          <td className="px-4 py-2.5 text-right text-eco-700">{Number(row.estimated_carbon_saved_kg).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}

                {pysparkTab === 'monthly' && (
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-2.5">Month</th>
                        <th className="px-4 py-2.5 text-right">Records</th>
                        <th className="px-4 py-2.5 text-right">Total Waste (kg)</th>
                        <th className="px-4 py-2.5 text-right">Recycled Waste (kg)</th>
                        <th className="px-4 py-2.5 text-right">Recycling Rate (%)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(sparkSummary.monthly_aggregation || []).map((row) => (
                        <tr key={row.collection_month} className="hover:bg-slate-50">
                          <td className="px-4 py-2.5 font-mono font-semibold text-slate-800">{row.collection_month}</td>
                          <td className="px-4 py-2.5 text-right">{row.total_records}</td>
                          <td className="px-4 py-2.5 text-right font-semibold">{Number(row.total_waste_kg).toLocaleString()}</td>
                          <td className="px-4 py-2.5 text-right text-eco-700">{Number(row.recycled_waste_kg).toLocaleString()}</td>
                          <td className="px-4 py-2.5 text-right">{Number(row.recycling_rate_pct).toFixed(2)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}

                {pysparkTab === 'zone' && (
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-2.5 text-center">Rank</th>
                        <th className="px-4 py-2.5">Zone</th>
                        <th className="px-4 py-2.5">Location</th>
                        <th className="px-4 py-2.5 text-right">Records</th>
                        <th className="px-4 py-2.5 text-right">Total Waste (kg)</th>
                        <th className="px-4 py-2.5 text-right">Avg Contamination (%)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(sparkSummary.zone_aggregation || []).map((row) => (
                        <tr key={`${row.zone}-${row.location}`} className="hover:bg-slate-50">
                          <td className="px-4 py-2.5 text-center font-bold text-amber-700">#{row.volume_rank}</td>
                          <td className="px-4 py-2.5 font-mono font-semibold text-slate-800">{row.zone}</td>
                          <td className="px-4 py-2.5 text-slate-700">{row.location}</td>
                          <td className="px-4 py-2.5 text-right">{row.total_records}</td>
                          <td className="px-4 py-2.5 text-right font-semibold">{Number(row.total_waste_kg).toLocaleString()}</td>
                          <td className="px-4 py-2.5 text-right">{Number(row.avg_contamination_pct).toFixed(2)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}

                {pysparkTab === 'schema' && (
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-2.5">Column Name</th>
                        <th className="px-4 py-2.5">Inferred Spark Type</th>
                        <th className="px-4 py-2.5">Nullable</th>
                        <th className="px-4 py-2.5 text-right">Missing Cells Found</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(sparkSummary.schema || []).map((col) => (
                        <tr key={col.name} className="hover:bg-slate-50">
                          <td className="px-4 py-2 font-mono font-semibold text-slate-800">{col.name}</td>
                          <td className="px-4 py-2 text-amber-800 font-mono">{col.type}</td>
                          <td className="px-4 py-2">{col.nullable ? 'true' : 'false'}</td>
                          <td className="px-4 py-2 text-right font-medium text-amber-700">
                            {sparkSummary.missing_by_column?.[col.name] || 0}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
