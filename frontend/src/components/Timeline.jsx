import React from 'react'

function itemClass(label) {
  if (label === 'Anomaly detected') return 'timeline-item anomaly'
  if (label === 'Error rate returned to normal') return 'timeline-item recovery'
  return 'timeline-item'
}

export default function Timeline({ entries }) {
  if (!entries || !entries.length) {
    return <div className="empty-state">No timeline data available.</div>
  }

  return (
    <div className="timeline">
      {entries.map((entry, i) => (
        <div key={i} className={itemClass(entry.label)}>
          <div className="timeline-time">{entry.time}</div>
          <div className="timeline-label">{entry.label} &mdash; {entry.service}</div>
          <div className="timeline-detail">
            {entry.message} (HTTP {entry.status_code}, {Math.round(entry.response_time_ms)} ms)
          </div>
        </div>
      ))}
    </div>
  )
}
