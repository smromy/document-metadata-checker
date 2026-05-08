import { useState, useCallback } from 'react'

const ACCEPTED_TYPES = ['.pdf', '.jpg', '.jpeg', '.png', '.docx']
const ACCEPTED_MIME  = [
  'application/pdf',
  'image/jpeg',
  'image/png',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
]

export default function FileUpload({ onAnalyze, loading }) {
  const [dragOver, setDragOver] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [error, setError] = useState('')

  const validateFile = (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED_TYPES.includes(ext)) {
      return `Unsupported file type. Accepted: ${ACCEPTED_TYPES.join(', ')}`
    }
    if (file.size > 50 * 1024 * 1024) {
      return 'File too large (maximum 50 MB).'
    }
    return null
  }

  const handleFile = useCallback((file) => {
    const err = validateFile(file)
    if (err) {
      setError(err)
      setSelectedFile(null)
    } else {
      setError('')
      setSelectedFile(file)
    }
  }, [])

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }, [handleFile])

  const onInputChange = (e) => {
    const file = e.target.files[0]
    if (file) handleFile(file)
  }

  const handleSubmit = () => {
    if (selectedFile) onAnalyze(selectedFile)
  }

  const fileIconMap = {
    pdf:  '📄',
    jpg:  '🖼️',
    jpeg: '🖼️',
    png:  '🖼️',
    docx: '📝',
  }

  const ext = selectedFile?.name?.split('.').pop().toLowerCase()
  const icon = fileIconMap[ext] ?? '📁'

  return (
    <div className="flex flex-col items-center gap-6 w-full max-w-xl mx-auto">
      {/* Drop zone */}
      <label
        htmlFor="file-input"
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        className={`
          w-full cursor-pointer rounded-2xl border-2 border-dashed px-8 py-12
          flex flex-col items-center gap-3 transition-colors
          ${dragOver
            ? 'border-blue-500 bg-blue-50'
            : 'border-slate-300 bg-white hover:border-blue-400 hover:bg-slate-50'
          }
        `}
      >
        <div className="text-5xl select-none">
          {selectedFile ? icon : '⬆️'}
        </div>

        {selectedFile ? (
          <div className="text-center">
            <p className="font-semibold text-slate-700 break-all">{selectedFile.name}</p>
            <p className="text-sm text-slate-400 mt-1">
              {(selectedFile.size / 1024).toFixed(1)} KB
            </p>
          </div>
        ) : (
          <div className="text-center">
            <p className="font-medium text-slate-600">
              Drag &amp; drop a file here, or <span className="text-blue-600 underline">browse</span>
            </p>
            <p className="text-xs text-slate-400 mt-1">
              PDF · JPG · PNG · DOCX — max 50 MB
            </p>
          </div>
        )}

        <input
          id="file-input"
          type="file"
          accept={ACCEPTED_TYPES.join(',')}
          className="hidden"
          onChange={onInputChange}
        />
      </label>

      {/* Error */}
      {error && (
        <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-2 w-full text-center">
          {error}
        </p>
      )}

      {/* Analyse button */}
      <button
        onClick={handleSubmit}
        disabled={!selectedFile || loading}
        className={`
          w-full py-3 rounded-xl font-semibold text-white text-base transition-all
          ${selectedFile && !loading
            ? 'bg-blue-600 hover:bg-blue-700 active:scale-95 shadow-md'
            : 'bg-slate-300 cursor-not-allowed'
          }
        `}
      >
        {loading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
            Analysing…
          </span>
        ) : 'Analyse Document'}
      </button>
    </div>
  )
}
