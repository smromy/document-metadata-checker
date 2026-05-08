import { useState } from 'react'
import FileUpload from './components/FileUpload'
import Report from './components/Report'

const API_BASE = import.meta.env.VITE_API_URL ?? ''

export default function App() {
  const [report, setReport]   = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError]     = useState('')

  const handleAnalyze = async (file) => {
    setLoading(true)
    setError('')
    setReport(null)

    try {
      const formData = new FormData()
      formData.append('file', file)

      const res = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        body: formData,
      })

      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        throw new Error(data.detail ?? `Server error ${res.status}`)
      }

      const data = await res.json()
      setReport(data)
    } catch (err) {
      setError(err.message ?? 'An unexpected error occurred.')
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setReport(null)
    setError('')
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 shadow-sm sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-4 py-4 flex items-center gap-3">
          <span className="text-2xl select-none">🔍</span>
          <div>
            <h1 className="text-lg font-bold text-slate-800 leading-none">
              Document Metadata Checker
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Detect metadata inconsistencies in PDF, image, and DOCX files
            </p>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-4xl mx-auto w-full px-4 py-10">
        {!report ? (
          <div className="flex flex-col items-center gap-8">
            <div className="text-center max-w-lg">
              <h2 className="text-2xl font-bold text-slate-800 mb-2">
                Analyse Document Metadata
              </h2>
              <p className="text-sm text-slate-500 leading-relaxed">
                Upload a document to extract its metadata and check for patterns
                that may indicate post-creation modification. Results are signals,
                not proof.
              </p>
            </div>

            <FileUpload onAnalyze={handleAnalyze} loading={loading} />

            {error && (
              <div className="w-full max-w-xl bg-red-50 border border-red-200 rounded-xl px-5 py-4 text-sm text-red-700">
                <span className="font-semibold">Error: </span>{error}
              </div>
            )}
          </div>
        ) : (
          <Report report={report} onReset={handleReset} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-400">
        Document Metadata Checker — for investigative use only
      </footer>
    </div>
  )
}
