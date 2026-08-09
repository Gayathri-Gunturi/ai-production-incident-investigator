import React from 'react'

export default function Remediation({ investigation }) {
  return (
    <div className="actions-grid">
      <div>
        <h3>Immediate Actions</h3>
        <ol>
          {investigation.immediate_actions.map((action, i) => (
            <li key={i}>{action}</li>
          ))}
        </ol>
      </div>
      <div>
        <h3>Preventive Actions</h3>
        <ol>
          {investigation.preventive_actions.map((action, i) => (
            <li key={i}>{action}</li>
          ))}
        </ol>
      </div>
    </div>
  )
}
