import React, { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import SeverityBadge from '../components/SeverityBadge.jsx'
import Timeline from '../components/Timeline.jsx'
import RootCause from '../components/RootCause.jsx'
import Remediation from '../components/Remediation.jsx'
import { getIncident, analyzeIncident, downloadReport } from '../services/api.js'

export default function IncidentDetails() {
  const { id } = useParams()
  const [incident, setIncident] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generatingSummary, setGeneratingSummary] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const data = await getIncident(id)
      setIncident(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [id])

  const handleGenerateSummary = async () => {
    setGeneratingSummary(true)
    try {
      const investigation = await analyzeIncident(id)
      setIncident((prev) => ({ ...prev, investigation }))
    } catch (err) {
      setError(err.message)
    } finally {
      setGeneratingSummary(false)
    }
  }

  const handleDownloadReport = async () => {
    try {
      await downloadReport(id)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <div className="empty-state">Loading incident...</div>
  if (error) return <div className="empty-state">{error}</div>
  if (!incident) return null

  const inv = incident.investigation
  const durationLabel =
    incident.duration_seconds < 60
      ? `${incident.duration_seconds}s`
      : `${Math.round(incident.duration_seconds / 60)}m`

  return (
    <>
      <Link to="/" className="back-link">&larr; Back to Dashboard</Link>

      <div className="panel">
        <div className="incident-header">
          <div>
            <h2>#{incident.id} &mdash; {incident.title}</h2>
            <SeverityBadge severity={incident.severity} />
          </div>
          <div>
            <button onClick={handleDownloadReport} className="secondary">Download Incident Report</button>
          </div>
        </div>
        <div className="incident-meta">
          <span>Status: <strong>{incident.status}</strong></span>
          <span>Duration: <strong>{durationLabel}</strong></span>
          <span>Affected Services: <strong>{incident.affected_services}</strong></span>
          <span>Events: <strong>{incident.event_count}</strong></span>
          <span>Errors: <strong>{incident.error_count}</strong></span>
        </div>
      </div>

      <div className="panel">
        <h2>Incident Timeline</h2>
        <Timeline entries={inv ? inv.timeline : []} />
      </div>

      {inv && (
        <div className="panel">
          <h2>Investigation</h2>
          <RootCause investigation={inv} />
        </div>
      )}

      {inv && (
        <div className="panel">
          <h2>Recommended Actions</h2>
          <Remediation investigation={inv} />
        </div>
      )}

      {inv && (
        <div className="panel">
          <h2>AI Incident Summary</h2>
          <button onClick={handleGenerateSummary} disabled={generatingSummary}>
            {generatingSummary ? 'Generating...' : 'Generate AI Incident Summary'}
          </button>
          {inv.ai_summary && <div className="ai-summary-box">{inv.ai_summary}</div>}
        </div>
      )}
    </>
  )
}
