import React from 'react'

export default function Header() {
  return (
    <header style={{
      padding: '2rem 2.5rem 1.5rem',
      borderBottom: '1px solid var(--border)',
      display: 'flex',
      alignItems: 'center',
      gap: '1rem',
      animation: 'fadeUp 0.5s ease both',
    }}>
      <div style={{
        width: 48, height: 48,
        background: 'linear-gradient(135deg, #1d4ed8, #2563eb)',
        borderRadius: 12,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        flexShrink: 0,
        boxShadow: '0 0 20px rgba(37,99,235,0.3)',
      }}>
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          <polyline points="9 12 11 14 15 10"/>
        </svg>
      </div>

      <div>
        <h1 style={{ fontSize: '1.25rem', fontWeight: 800, letterSpacing: '-0.3px', color: 'var(--text)' }}>
          Privacy Compliance Auditor
        </h1>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 2, fontFamily: 'var(--mono)' }}>
          RAG-powered · GDPR · HIPAA · CCPA
        </p>
      </div>

      <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6 }}>
        <span style={{
          width: 7, height: 7, borderRadius: '50%',
          background: 'var(--green)',
          display: 'inline-block',
          animation: 'pulse-ring 2s infinite',
        }} />
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--mono)' }}>system ready</span>
      </div>
    </header>
  )
}
