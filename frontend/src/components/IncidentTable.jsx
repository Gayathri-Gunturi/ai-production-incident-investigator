import React from 'react'
import { useNavigate } from 'react-router-dom'
import SeverityBadge from './SeverityBadge.jsx'

function formatDuration(seconds) {
  if (seconds < 60) return `${seconds}s`
  const mins = Math.round(seconds / 60)
  return `${mins}m`
}

function formatTime(ts) {
  return ts.replace('T', ' ').slice(0, 19)
}

export default function IncidentTable({ incidents }) {
  const navigate = useNavigate()

  if (!incidents.length) {
    return <div className="empty-state">No incidents detected yet. Upload a log file to get started.</div>
  }

  return (
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Incident</th>
          <th>Severity</th>
          <th>Affected Service(s)</th>
          <th>Duration</th>
          <th>Status</th>
          <th>Time</th>
        </tr>
      </thead>
      <tbody>
        {incidents.map((inc) => (
          <tr key={inc.id} onClick={() => navigate(`/incidents/${inc.id}`)}>
            <td>#{inc.id}</td>
            <td>{inc.title}</td>
            <td><SeverityBadge severity={inc.severity} /></td>
            <td>{inc.affected_services}</td>
            <td>{formatDuration(inc.duration_seconds)}</td>
            <td>{inc.status}</td>
            <td>{formatTime(inc.start_time)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
