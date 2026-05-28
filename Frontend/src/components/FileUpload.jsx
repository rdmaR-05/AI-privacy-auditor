import React, { useState, useRef } from 'react'

export default function FileUpload({ file, onFile, onClear }) {
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef()

  function handleDrop(e) {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) onFile(f)
  }

  return (
    <div>
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !file && inputRef.current.click()}
        style={{
          border: `1.5px dashed ${dragging ? 'var(--accent)' : 'var(--border-bright)'}`,
          borderRadius: 12,
          padding: '2.5rem 1.5rem',
          textAlign: 'center',
          cursor: file ? 'default' : 'pointer',
          transition: 'all 0.2s',
          background: dragging ? 'rgba(37,99,235,0.06)' : 'rgba(25,41,61,0.4)',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* Scan line animation when dragging */}
        {dragging && (
          <div style={{
            position: 'absolute', left: 0, right: 0, height: 2,
            background: 'linear-gradient(90deg, transparent, var(--accent), transparent)',
            animation: 'scan 1s linear infinite',
          }} />
        )}

        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          style={{ display: 'none' }}
          onChange={e => e.target.files[0] && onFile(e.target.files[0])}
        />

        {!file ? (
          <>
            <div style={{
              width: 48, height: 48, margin: '0 auto 12px',
              background: 'var(--surface-2)',
              border: '1px solid var(--border-bright)',
              borderRadius: 12,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--accent-glow)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
            </div>
            <p style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text)', marginBottom: 4 }}>
              Drop file here or click to browse
            </p>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-dim)', fontFamily: 'var(--mono)' }}>
              .csv · .xlsx · .xls
            </p>
          </>
        ) : (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 12,
            padding: '0.75rem 1rem',
            background: 'var(--surface-2)',
            border: '1px solid var(--border-bright)',
            borderRadius: 8,
            textAlign: 'left',
          }}>
            <div style={{
              width: 36, height: 36, flexShrink: 0,
              background: 'rgba(16,185,129,0.1)',
              border: '1px solid rgba(16,185,129,0.3)',
              borderRadius: 8,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--green)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
              </svg>
            </div>
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <p style={{ fontFamily: 'var(--mono)', fontSize: '0.8rem', color: 'var(--text)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {file.name}
              </p>
              <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--mono)', marginTop: 2 }}>
                {(file.size / 1024).toFixed(1)} KB
              </p>
            </div>
            <button
              onClick={e => { e.stopPropagation(); onClear() }}
              style={{
                background: 'rgba(239,68,68,0.1)',
                border: '1px solid rgba(239,68,68,0.2)',
                color: 'var(--red)',
                borderRadius: 6,
                padding: '4px 10px',
                fontSize: '0.75rem',
                fontFamily: 'var(--sans)',
                cursor: 'pointer',
              }}
            >
              Remove
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
