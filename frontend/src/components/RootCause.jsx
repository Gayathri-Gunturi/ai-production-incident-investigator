import React from 'react'

export default function RootCause({ investigation }) {
  return (
    <>
      <div className="root-cause-card">
        <div className="label">Likely Root Cause</div>
        {investigation.likely_root_cause}
      </div>

      <h3 style={{ fontSize: 13, textTransform: 'uppercase', color: 'var(--text-dim)', letterSpacing: '0.05em' }}>
        Evidence
      </h3>
      <div className="evidence-grid">
        {investigation.evidence.map((item, i) => (
          <div key={i} className="evidence-card">{item}</div>
        ))}
      </div>

      <h3 style={{ fontSize: 13, textTransform: 'uppercase', color: 'var(--text-dim)', letterSpacing: '0.05em' }}>
        Confidence
      </h3>
      <div style={{ fontSize: 22, fontWeight: 700 }}>{investigation.confidence}%</div>
      <div className="confidence-bar-track">
        <div className="confidence-bar-fill" style={{ width: `${investigation.confidence}%` }} />
      </div>
      <p style={{ fontSize: 13, color: 'var(--text-dim)' }}>
        Heuristic confidence based on how many independent signals (error-message keywords,
        HTTP status code patterns) support this hypothesis. Not a statistical guarantee.
      </p>
    </>
  )
}
