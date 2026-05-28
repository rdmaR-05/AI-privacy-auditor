import React, { useState } from 'react'
import Header from './components/Header.jsx'
import FileUpload from './components/FileUpload.jsx'
import PdfResult from './components/PdfResult.jsx'
import StatusTerminal from './components/StatusTerminal.jsx'

// ─── Config ───────────────────────────────────────────────────
const DEFAULT_API = 'http://localhost:8000'

// ─── Small reusable styled bits ───────────────────────────────
function Label({ children }) {
  return (
    <p style={{
      fontSize: '0.7rem', fontWeight: 600, letterSpacing: '0.08em',
      textTransform: 'uppercase', color: 'var(--text-muted)',
      marginBottom: 6, fontFamily: 'var(--sans)',
    }}>
      {children}
    </p>
  )
}

function MonoInput({ placeholder, value, onChange, type = 'text' }) {
  const [focused, setFocused] = useState(false)
  return (
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      style={{
        width: '100%',
        padding: '0.6rem 0.85rem',
        background: 'var(--navy)',
        border: `1px solid ${focused ? 'var(--accent)' : 'var(--border-bright)'}`,
        borderRadius: 8,
        color: 'var(--text)',
        fontSize: '0.78rem',
        fontFamily: 'var(--mono)',
        outline: 'none',
        transition: 'border-color 0.15s',
        caretColor: 'var(--accent)',
      }}
    />
  )
}

function TabButton({ active, onClick, children }) {
  return (
    <button
      onClick={onClick}
      style={{
        padding: '6px 18px',
        borderRadius: 6,
        fontFamily: 'var(--sans)',
        fontWeight: 600,
        fontSize: '0.82rem',
        border: active ? '1px solid var(--accent)' : '1px solid transparent',
        background: active ? 'rgba(37,99,235,0.12)' : 'transparent',
        color: active ? 'var(--accent-glow)' : 'var(--text-muted)',
        transition: 'all 0.15s',
        cursor: 'pointer',
      }}
    >
      {children}
    </button>
  )
}

// ─── Main App ─────────────────────────────────────────────────
export default function App() {
  const [tab, setTab] = useState('file')        // 'file' | 'mongo'
  const [file, setFile] = useState(null)
  const [mongoUri, setMongoUri] = useState('')
  const [outputPath, setOutputPath] = useState('')
  const [apiBase, setApiBase] = useState(DEFAULT_API)

  const [status, setStatus] = useState('idle')  // idle | running | success | error
  const [logs, setLogs] = useState([])
  const [pdfUrl, setPdfUrl] = useState(null)
  const [pdfFilename, setPdfFilename] = useState(null)

  function addLog(line) {
    setLogs(prev => [...prev, line])
  }

  function reset() {
    setStatus('idle')
    setLogs([])
    setPdfUrl(null)
    setPdfFilename(null)
  }

  async function runAnalysis() {
    reset()

    if (tab === 'file' && !file) { alert('Please select a CSV or Excel file.'); return }
    if (tab === 'mongo' && !mongoUri.trim()) { alert('Please enter a MongoDB URI.'); return }

    setStatus('running')
    const base = apiBase.replace(/\/$/, '')

    try {
      addLog('Connecting to ' + base + ' ...')
      let response

      if (tab === 'file') {
        addLog('Uploading file: ' + file.name)
        const fd = new FormData()
        fd.append('file', file)
        if (outputPath.trim()) fd.append('output_path', outputPath.trim())

        response = await fetch(`${base}/analyze/file`, { method: 'POST', body: fd })
      } else {
        addLog('Sending MongoDB URI...')
        response = await fetch(`${base}/analyze/mongo`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ uri: mongoUri.trim(), output_path: outputPath.trim() || null }),
        })
      }

      addLog('Response: HTTP ' + response.status)

      if (!response.ok) {
        const txt = await response.text()
        throw new Error(`Server error ${response.status}: ${txt}`)
      }

      const contentType = response.headers.get('content-type') || ''

      if (contentType.includes('pdf') || contentType.includes('octet-stream')) {
        addLog('Receiving PDF blob...')
        const blob = await response.blob()
        const url = URL.createObjectURL(blob)
        const cd = response.headers.get('content-disposition') || ''
        const name = cd.match(/filename="?([^";\n]+)"?/)?.[1] || 'compliance_report.pdf'
        addLog('[ok] Report ready: ' + name)
        setPdfUrl(url)
        setPdfFilename(name)
        setStatus('success')
      } else {
        const data = await response.json()
        addLog('[ok] Analysis complete. Risk level: ' + (data.risk_level || 'N/A'))
        addLog('PDF saved server-side: ' + (data.output_path || outputPath || 'reports/'))
        addLog('(Backend did not return the PDF as a stream — see setup notes)')
        setStatus('success')
      }
    } catch (err) {
      addLog('[error] ' + err.message)
      if (err.message.includes('fetch')) {
        addLog('[error] Could not reach server. Is it running? Is CORS enabled?')
      }
      setStatus('error')
    }
  }

  const canRun = status !== 'running' && (tab === 'file' ? !!file : !!mongoUri.trim())

  return (
    <div style={{ maxWidth: 860, margin: '0 auto', minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Header />

      <main style={{ flex: 1, padding: '2rem 2.5rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', alignItems: 'start' }}>

          {/* ── LEFT COLUMN: Input form ── */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', animation: 'fadeUp 0.5s ease 0.1s both' }}>

            {/* API Base URL */}
            <div style={{
              padding: '0.85rem 1rem',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 10,
            }}>
              <Label>Backend URL</Label>
              <MonoInput
                placeholder="http://localhost:8000"
                value={apiBase}
                onChange={setApiBase}
              />
            </div>

            {/* Input type tabs */}
            <div style={{
              padding: '1rem',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 10,
            }}>
              <div style={{ display: 'flex', gap: 6, marginBottom: '1rem' }}>
                <TabButton active={tab === 'file'} onClick={() => { setTab('file'); reset() }}>
                  File Upload
                </TabButton>
                <TabButton active={tab === 'mongo'} onClick={() => { setTab('mongo'); reset() }}>
                  MongoDB URI
                </TabButton>
              </div>

              {tab === 'file' && (
                <FileUpload
                  file={file}
                  onFile={f => { setFile(f); reset() }}
                  onClear={() => { setFile(null); reset() }}
                />
              )}

              {tab === 'mongo' && (
                <div>
                  <Label>Connection string</Label>
                  <MonoInput
                    placeholder="mongodb+srv://user:pass@cluster.mongodb.net/db"
                    value={mongoUri}
                    onChange={v => { setMongoUri(v); reset() }}
                  />
                  <p style={{ marginTop: 6, fontSize: '0.7rem', color: 'var(--text-dim)', fontFamily: 'var(--mono)' }}>
                    mongodb:// and mongodb+srv:// supported
                  </p>
                </div>
              )}
            </div>

            {/* Output path */}
            <div style={{
              padding: '0.85rem 1rem',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 10,
            }}>
              <Label>Output PDF path <span style={{ textTransform: 'none', fontWeight: 400, opacity: 0.6 }}>(optional)</span></Label>
              <MonoInput
                placeholder="reports/my_report.pdf"
                value={outputPath}
                onChange={setOutputPath}
              />
              <p style={{ marginTop: 6, fontSize: '0.7rem', color: 'var(--text-dim)', fontFamily: 'var(--mono)' }}>
                leave blank to use default reports/ directory
              </p>
            </div>

            {/* Run button */}
            <button
              onClick={runAnalysis}
              disabled={!canRun}
              style={{
                padding: '0.9rem',
                background: canRun ? 'var(--accent)' : 'var(--surface-2)',
                color: canRun ? 'white' : 'var(--text-dim)',
                border: canRun ? 'none' : '1px solid var(--border)',
                borderRadius: 10,
                fontFamily: 'var(--sans)',
                fontWeight: 800,
                fontSize: '0.95rem',
                letterSpacing: '0.02em',
                cursor: canRun ? 'pointer' : 'not-allowed',
                display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10,
                transition: 'all 0.15s',
                boxShadow: canRun ? '0 0 20px rgba(37,99,235,0.25)' : 'none',
              }}
              onMouseOver={e => canRun && (e.currentTarget.style.opacity = '0.88')}
              onMouseOut={e => (e.currentTarget.style.opacity = '1')}
            >
              {status === 'running' ? (
                <>
                  <div style={{
                    width: 16, height: 16,
                    border: '2px solid rgba(255,255,255,0.3)',
                    borderTopColor: 'white',
                    borderRadius: '50%',
                    animation: 'spin 0.7s linear infinite',
                  }} />
                  Analyzing...
                </>
              ) : (
                <>
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                  </svg>
                  Run Compliance Analysis
                </>
              )}
            </button>

            <StatusTerminal status={status} logs={logs} />
          </div>

          {/* ── RIGHT COLUMN: Result / Placeholder ── */}
          <div style={{ animation: 'fadeUp 0.5s ease 0.2s both' }}>
            {!pdfUrl ? (
              <div style={{
                height: '100%', minHeight: 420,
                border: '1px dashed var(--border)',
                borderRadius: 12,
                display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center',
                gap: 12, padding: '2rem',
                color: 'var(--text-dim)',
              }}>
                <div style={{
                  width: 64, height: 64,
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 16,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  opacity: 0.6,
                }}>
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--text-dim)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                    <polyline points="14 2 14 8 20 8"/>
                    <line x1="16" y1="13" x2="8" y2="13"/>
                    <line x1="16" y1="17" x2="8" y2="17"/>
                    <polyline points="10 9 9 9 8 9"/>
                  </svg>
                </div>
                <p style={{ fontSize: '0.85rem', fontFamily: 'var(--mono)', textAlign: 'center', lineHeight: 1.7 }}>
                  Report will appear here<br />
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-dim)', opacity: 0.6 }}>
                    preview + download after analysis
                  </span>
                </p>

                {/* What the report includes */}
                <div style={{
                  marginTop: '1rem',
                  width: '100%',
                  padding: '0.85rem',
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 8,
                  fontSize: '0.72rem',
                  fontFamily: 'var(--mono)',
                  lineHeight: 2,
                  color: 'var(--text-muted)',
                }}>
                  {['Executive summary', 'Risk level assessment', 'Sensitive field analysis', 'Regulatory violations', 'Attack vector mapping', 'Compliance methodology'].map(item => (
                    <div key={item} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ color: 'var(--accent-glow)', fontSize: '0.6rem' }}>◆</span>
                      {item}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <PdfResult pdfUrl={pdfUrl} filename={pdfFilename} />
            )}
          </div>
        </div>
      </main>

      <footer style={{
        padding: '1rem 2.5rem',
        borderTop: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        fontSize: '0.7rem',
        fontFamily: 'var(--mono)',
        color: 'var(--text-dim)',
      }}>
        <span>privacy-auditor · RAG + LLM analysis</span>
        <span>GDPR · HIPAA · CCPA · PDPA</span>
      </footer>
    </div>
  )
}
