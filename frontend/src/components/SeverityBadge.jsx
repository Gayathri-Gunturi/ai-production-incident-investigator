import React from 'react'

const LABELS = {
  P1: 'P1 Critical',
  P2: 'P2 High',
  P3: 'P3 Medium',
  P4: 'P4 Low',
}

export default function SeverityBadge({ severity }) {
  if (!severity) return null
  return <span className={`badge badge-${severity}`}>{LABELS[severity] || severity}</span>
}
