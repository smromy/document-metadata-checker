import { useState } from 'react'
import FindingCard from './FindingCard'
import MetadataTable from './MetadataTable'

const RISK_STYLES = {
  Low:    { ring: 'ring-green-400',  text: 'text-green-600',  bg: 'bg-green-50',  badge: 'bg-green-100 text-green-700' },
  Medium: { ring: 'ring-amber-400',  text: 'text-amber-600',  bg: 'bg-amber-50',  badge: 'bg-amber-100 text-amber-700' },
  High:   { ring: 'ring-red-400',    text: 'text-red-600',    bg: 'bg-red-50',    badge: 'bg-red-100 text-red-700' },
}

export default function Report({ report, onReset }) {
  const [showSimple, setShowSimple] = useState(false)

  const styles = RISK_STYLES[report.metadata_risk_level] ?? RISK_STYLES.Low

  const downloadJSON = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a')
    a.href     = url
    a.download = `metadata-report-${report.document_name.replace(/\s+/g, '_')}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  // Sort findings: High → Medium → Low
  const severityOrder = { High: 0, Medium: 1, Low: 2 }
  const sortedFindings = [...(report.findings ?? [])].sort(
    (a, b) => (severityOrder[a.severity] ?? 3) - (severityOrder[b.severity] ?? 3)
  )

  return (
    <div className="w-full max-w-3xl mx-auto flex flex-col gap-6">

      {/* ---- Risk overview card ---- */}
      <div className={`rounded-2xl border border-slate-200 shadow-sm p-6 ${styles.bg}`}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          {/* Score ring */}
          <div className="flex items-center gap-4">
            <div className={`relative w-20 h-20 flex items-center justify-center rounded-full ring-4 ${styles.ring} bg-white shadow`}>
              <span className={`text-2xl font-bold ${styles.text}`}>{report.metadata_risk_score}</span>
            </div>
            <div>
              <p className="text-xs uppercase tracking-widest text-slate-400 font-semibold mb-1">Risk Level</p>
              <span className={`text-sm font-bold px-3 py-1 rounded-full ${styles.badge}`}>
                {report.metadata_risk_level}
              </span>
            </div>
          </div>

          {/* File info */}
          <div className="text-right">
            <p className="font-semibold text-slate-700 text-sm break-all">{report.document_name}</p>
            <p className="text-xs text-slate-400">{report.file_type}</p>
          </div>
        </div>

        <p className="mt-4 text-sm text-slate-600 leading-relaxed">{report.summary}</p>
      </div>

      {/* ---- Action buttons row ---- */}
      <div className="flex flex-wrap gap-3">
        <button
          onClick={() => setShowSimple(s => !s)}
          className="flex-1 min-w-[140px] py-2 px-4 rounded-xl border border-slate-300 text-sm font-medium text-slate-600 bg-white hover:bg-slate-50 transition-colors"
        >
          {showSimple ? 'Show Technical Details' : 'Show Simple Explanations'}
        </button>
        <button
          onClick={downloadJSON}
          className="flex-1 min-w-[140px] py-2 px-4 rounded-xl border border-blue-300 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 transition-colors"
        >
          ⬇ Download JSON Report
        </button>
        <button
          onClick={onReset}
          className="flex-1 min-w-[140px] py-2 px-4 rounded-xl bg-slate-700 text-white text-sm font-medium hover:bg-slate-800 transition-colors"
        >
          Analyse Another File
        </button>
      </div>

      {/* ---- Findings ---- */}
      <section>
        <h2 className="text-base font-semibold text-slate-700 mb-3">
          Findings
          <span className="ml-2 text-xs font-normal text-slate-400">
            ({sortedFindings.length} signal{sortedFindings.length !== 1 ? 's' : ''} detected)
          </span>
        </h2>
        {sortedFindings.length === 0 ? (
          <div className="bg-green-50 border border-green-200 rounded-xl px-5 py-4 text-sm text-green-700">
            No metadata anomalies were detected.
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {sortedFindings.map((f, i) => (
              <FindingCard key={i} finding={f} showSimple={showSimple} />
            ))}
          </div>
        )}
      </section>

      {/* ---- Extracted metadata ---- */}
      <section>
        <h2 className="text-base font-semibold text-slate-700 mb-3">Extracted Metadata</h2>
        <MetadataTable metadata={report.extracted_metadata} />
      </section>

      {/* ---- Recommended action ---- */}
      <section className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
        <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-widest mb-2">
          Recommended Action
        </h2>
        <p className="text-sm text-slate-700 leading-relaxed">{report.recommended_action}</p>
      </section>

      {/* ---- Disclaimer ---- */}
      <p className="text-xs text-slate-400 text-center leading-relaxed px-2 pb-4">
        {report.disclaimer}
      </p>
    </div>
  )
}
