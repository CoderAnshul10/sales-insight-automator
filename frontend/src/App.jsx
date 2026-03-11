import { useState, useRef, useCallback } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || ''

// ── Status icons ────────────────────────────────────────────────────────────
const IconUpload = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
    <polyline points="17 8 12 3 7 8"/>
    <line x1="12" y1="3" x2="12" y2="15"/>
  </svg>
)

const IconMail = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
    <polyline points="22,6 12,13 2,6"/>
  </svg>
)

const IconFile = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
    <polyline points="14 2 14 8 20 8"/>
  </svg>
)

const IconCheck = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="20 6 9 17 4 12"/>
  </svg>
)

const IconX = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
  </svg>
)

const Spinner = () => (
  <svg className="spinner" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
  </svg>
)

// ── Helpers ──────────────────────────────────────────────────────────────────
function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// ── Main App ─────────────────────────────────────────────────────────────────
export default function App() {
  const [file, setFile] = useState(null)
  const [email, setEmail] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [dragging, setDragging] = useState(false)
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')
  const fileInputRef = useRef(null)

  const handleFile = useCallback((f) => {
    if (!f) return
    const allowed = ['.csv', '.xlsx', '.xls']
    const ext = '.' + f.name.split('.').pop().toLowerCase()
    if (!allowed.includes(ext)) {
      setErrorMsg(`Unsupported format "${ext}". Please upload a .csv or .xlsx file.`)
      setStatus('error')
      return
    }
    setFile(f)
    setStatus('idle')
    setErrorMsg('')
  }, [])

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    handleFile(e.dataTransfer.files[0])
  }, [handleFile])

  const onDragOver = (e) => { e.preventDefault(); setDragging(true) }
  const onDragLeave = () => setDragging(false)

  const removeFile = () => {
    setFile(null)
    setStatus('idle')
    setErrorMsg('')
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file || !email) return

    setStatus('loading')
    setErrorMsg('')
    setResult(null)

    const formData = new FormData()
    formData.append('file', file)
    formData.append('recipient_email', email)

    const headers = {}
    if (apiKey) headers['X-API-Key'] = apiKey

    try {
      const res = await fetch(`${API_BASE}/api/v1/analyze`, {
        method: 'POST',
        headers,
        body: formData,
      })

      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail || `Server error ${res.status}`)
      }

      setResult(data)
      setStatus('success')
    } catch (err) {
      setErrorMsg(err.message || 'An unexpected error occurred.')
      setStatus('error')
    }
  }

  const reset = () => {
    setFile(null)
    setEmail('')
    setStatus('idle')
    setResult(null)
    setErrorMsg('')
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  return (
    <div className="layout">
      {/* ── Header ── */}
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-mark">R</span>
            <span className="logo-text">Rabbitt<span className="logo-ai">AI</span></span>
          </div>
          <nav className="header-nav">
            <a href="/api/docs" target="_blank" rel="noopener noreferrer" className="nav-link">
              Swagger Docs ↗
            </a>
          </nav>
        </div>
      </header>

      {/* ── Hero ── */}
      <section className="hero">
        <div className="hero-label">Sales Intelligence Tool</div>
        <h1 className="hero-title">
          Turn raw data into<br/>
          <span className="accent">executive insight.</span>
        </h1>
        <p className="hero-sub">
          Upload a CSV or Excel file. Our AI reads your sales data and delivers
          a polished briefing directly to your inbox — in seconds.
        </p>
      </section>

      {/* ── Main Card ── */}
      <main className="main">
        <div className="card">
          {status === 'success' && result ? (
            <SuccessView result={result} onReset={reset} />
          ) : (
            <form onSubmit={handleSubmit} noValidate>
              {/* Step 1: File */}
              <div className="form-section">
                <div className="step-label">
                  <span className="step-num">01</span>
                  <span>Upload your data file</span>
                </div>

                {!file ? (
                  <div
                    className={`dropzone ${dragging ? 'dropzone--active' : ''}`}
                    onDrop={onDrop}
                    onDragOver={onDragOver}
                    onDragLeave={onDragLeave}
                    onClick={() => fileInputRef.current?.click()}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => e.key === 'Enter' && fileInputRef.current?.click()}
                    aria-label="Upload file"
                  >
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".csv,.xlsx,.xls"
                      onChange={(e) => handleFile(e.target.files[0])}
                      className="sr-only"
                    />
                    <div className="dropzone-icon"><IconUpload /></div>
                    <p className="dropzone-text">
                      <strong>Drop file here</strong> or click to browse
                    </p>
                    <p className="dropzone-hint">.csv · .xlsx · .xls — max 10 MB</p>
                  </div>
                ) : (
                  <div className="file-chip">
                    <IconFile />
                    <div className="file-chip-info">
                      <span className="file-chip-name">{file.name}</span>
                      <span className="file-chip-size">{formatBytes(file.size)}</span>
                    </div>
                    <button type="button" className="file-chip-remove" onClick={removeFile} aria-label="Remove file">
                      <IconX />
                    </button>
                  </div>
                )}
              </div>

              {/* Step 2: Email */}
              <div className="form-section">
                <div className="step-label">
                  <span className="step-num">02</span>
                  <span>Delivery address</span>
                </div>
                <div className="input-group">
                  <span className="input-icon"><IconMail /></span>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="executive@company.com"
                    required
                    className="text-input"
                    autoComplete="email"
                  />
                </div>
              </div>

              {/* Optional: API Key */}
              <details className="optional-section">
                <summary className="optional-toggle">Advanced (API Key)</summary>
                <div className="input-group" style={{ marginTop: '10px' }}>
                  <input
                    type="password"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder="X-API-Key (optional)"
                    className="text-input"
                    autoComplete="off"
                  />
                </div>
              </details>

              {/* Error */}
              {status === 'error' && (
                <div className="alert alert--error">
                  <strong>Error:</strong> {errorMsg}
                </div>
              )}

              {/* Submit */}
              <button
                type="submit"
                className={`btn-submit ${status === 'loading' ? 'btn-submit--loading' : ''}`}
                disabled={!file || !email || status === 'loading'}
              >
                {status === 'loading' ? (
                  <>
                    <Spinner />
                    <span>Generating insight…</span>
                  </>
                ) : (
                  <>
                    <span>Generate & Send Brief</span>
                    <span className="btn-arrow">→</span>
                  </>
                )}
              </button>
            </form>
          )}
        </div>

        {/* How it works */}
        <div className="how-it-works">
          {[
            { n: '1', label: 'Upload', desc: 'CSV or Excel file' },
            { n: '2', label: 'Analyze', desc: 'AI reads & synthesizes' },
            { n: '3', label: 'Deliver', desc: 'Brief lands in inbox' },
          ].map(({ n, label, desc }) => (
            <div key={n} className="hiw-item">
              <span className="hiw-num">{n}</span>
              <div>
                <p className="hiw-label">{label}</p>
                <p className="hiw-desc">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </main>

      <footer className="footer">
        <p>© 2026 Rabbitt AI · <a href="/api/docs" target="_blank">API Docs</a> · Built with FastAPI + Gemini</p>
      </footer>
    </div>
  )
}

function SuccessView({ result, onReset }) {
  return (
    <div className="success-view">
      <div className="success-icon-wrap">
        <div className="success-icon"><IconCheck /></div>
      </div>
      <h2 className="success-title">Brief delivered!</h2>
      <p className="success-sub">
        Your executive summary has been sent to <strong>{result.recipient}</strong>.
      </p>
      <div className="success-meta">
        <div className="meta-row">
          <span className="meta-key">File</span>
          <span className="meta-val">{result.filename}</span>
        </div>
        <div className="meta-row">
          <span className="meta-key">Rows processed</span>
          <span className="meta-val">{result.rows_processed.toLocaleString()}</span>
        </div>
        <div className="meta-row">
          <span className="meta-key">Status</span>
          <span className="meta-val meta-val--green">✓ {result.status}</span>
        </div>
      </div>
      {result.summary_preview && (
        <div className="preview-block">
          <p className="preview-label">Preview</p>
          <p className="preview-text">{result.summary_preview}</p>
        </div>
      )}
      <button className="btn-reset" onClick={onReset}>
        Analyze another file →
      </button>
    </div>
  )
}
