export default function FindingCard({ finding, showSimple }) {
  const severityStyles = {
    High:   'bg-red-100 text-red-700 border-red-200',
    Medium: 'bg-amber-100 text-amber-700 border-amber-200',
    Low:    'bg-slate-100 text-slate-600 border-slate-200',
  }

  const leftBorderStyles = {
    High:   'border-l-red-500',
    Medium: 'border-l-amber-400',
    Low:    'border-l-slate-300',
  }

  const severity   = finding.severity ?? 'Low'
  const confidence = Math.round((finding.confidence ?? 0) * 100)
  const explanation = showSimple
    ? finding.simple_explanation
    : finding.explanation

  return (
    <div className={`bg-white rounded-xl border border-slate-200 border-l-4 ${leftBorderStyles[severity]} p-4 shadow-sm`}>
      <div className="flex flex-wrap items-start justify-between gap-2 mb-2">
        <p className="font-semibold text-slate-800 text-sm leading-snug flex-1">{finding.title}</p>
        <div className="flex items-center gap-2 flex-shrink-0">
          <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${severityStyles[severity]}`}>
            {severity}
          </span>
          <span className="text-xs text-slate-400 font-medium">{confidence}% conf.</span>
        </div>
      </div>
      <p className="text-sm text-slate-600 leading-relaxed">{explanation}</p>
    </div>
  )
}
