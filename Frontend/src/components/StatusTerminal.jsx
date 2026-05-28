import React, { useEffect, useRef } from 'react'

const STATUS_COLORS = {
  idle: 'var(--text-dim)',
  running: 'var(--accent-glow)',
  success: 'var(--green)',
  error: 'var(--red)',
}

export default function StatusTerminal({ status, logs }) {
  const bottomRef = useRef()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  if (status === 'idle' && logs.length === 0) return null

  return (
    <div style={{
      marginTop: '1rem',
      border: '1px solid var(--border)',
      borderRadius: 10,
      overflow: 'hidden',
      animation: 'fadeUp 0.3s ease both',
    }}>
      {/* Terminal title bar */}
      <div style={{
        padding: '8px 14px',
        background: 'var(--surface)',
        borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', gap: 8,
      }}>
        <div style={{ display: 'flex', gap: 5 }}>
          {['#ff5f57','#ffbd2e','#28c941'].map(c => (
            <div key={c} style={{ width: 10, height: 10, borderRadius: '50%', background: c, opacity: 0.8 }} />
          ))}
        </div>
        <span style={{ marginLeft: 4, fontSize: '0.72rem', fontFamily: 'var(--mono)', color: 'var(--text-muted)' }}>
          analysis log
        </span>
        {status === 'running' && (
          <div style={{
            marginLeft: 'auto',
            width: 14, height: 14,
            border: '2px solid var(--border-bright)',
            borderTopColor: 'var(--accent)',
            borderRadius: '50%',
            animation: 'spin 0.8s linear infinite',
          }} />
        )}
        {status !== 'running' && status !== 'idle' && (
          <span style={{
            marginLeft: 'auto',
            fontSize: '0.72rem',
            fontFamily: 'var(--mono)',
            color: STATUS_COLORS[status],
            fontWeight: 500,
          }}>
            {status}
          </span>
        )}
      </div>

      {/* Log output */}
      <div style={{
        background: 'var(--navy)',
        padding: '0.75rem 1rem',
        maxHeight: 180,
        overflowY: 'auto',
        fontFamily: 'var(--mono)',
        fontSize: '0.75rem',
        lineHeight: 1.8,
      }}>
        {logs.map((line, i) => (
          <div key={i} style={{ color: line.startsWith('[error]') ? 'var(--red)' : line.startsWith('[ok]') ? 'var(--green)' : 'var(--text-muted)' }}>
            <span style={{ color: 'var(--text-dim)', userSelect: 'none' }}>{'>'} </span>
            {line}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
