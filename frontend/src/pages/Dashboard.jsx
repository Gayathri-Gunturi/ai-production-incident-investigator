import React, { useEffect, useState, useRef } from 'react'
import MetricCard from '../components/MetricCard.jsx'
import IncidentTable from '../components/IncidentTable.jsx'
import LogViewer from '../components/LogViewer.jsx'
import {
  SeverityDistributionChart,
  ErrorsByServiceChart,
  IncidentsOverTimeChart,
  ResponseTimeTrendChart,
} from '../components/Charts.jsx'
import { getIncidents, uploadLogs, getLogs } from '../services/api.js'

export default function Dashboard() {
  const [incidents, setIncidents] = useState([])
  const [recentLogs, setRecentLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [uploadMessage, setUploadMessage] = useState('')
  const fileInputRef = useRef(null)

  const loadIncidents = async () => {
    setLoading(true)
    try {
      const data = await getIncidents()
      setIncidents(data)
      const logs = await getLogs({ limit: 200 })
      setRecentLogs(logs)
    } catch (err) {
      setUploadMessage(`Could not reach the API: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadIncidents()
  }, [])

  const handleUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true)
    setUploadMessage('')
    try {
      const result = await uploadLogs(file)
      setUploadMessage(result.message)
      await loadIncidents()
    } catch (err) {
      setUploadMessage(`Upload failed: ${err.message}`)
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const totalIncidents = incidents.length
  const criticalIncidents = incidents.filter((i) => i.severity === 'P1').length
  const anomaliesDetected = incidents.reduce((sum, i) => sum + i.event_count, 0)
  const affectedServices = new Set(
    incidents.flatMap((i) => i.affected_services.split(', '))
  ).size

  return (
    <>
      <div className="upload-bar">
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          onChange={handleUpload}
          disabled={uploading}
          id="upload-input"
          style={{ display: 'none' }}
        />
        <button onClick={() => fileInputRef.current.click()} disabled={uploading}>
          {uploading ? 'Analyzing logs...' : 'Upload Log CSV'}
        </button>
        {uploadMessage && <span style={{ fontSize: 13, color: 'var(--text-dim)' }}>{uploadMessage}</span>}
      </div>

      <div className="metric-grid">
        <MetricCard label="Total Incidents" value={totalIncidents} />
        <MetricCard label="Critical Incidents" value={criticalIncidents} />
        <MetricCard label="Anomalies Detected" value={anomaliesDetected} />
        <MetricCard label="Affected Services" value={affectedServices} />
      </div>

      <div className="charts-grid">
        <div className="panel">
          <h2>Severity Distribution</h2>
          <SeverityDistributionChart incidents={incidents} />
        </div>
        <div className="panel">
          <h2>Errors by Service</h2>
          <ErrorsByServiceChart incidents={incidents} />
        </div>
        <div className="panel">
          <h2>Incidents Over Time</h2>
          <IncidentsOverTimeChart incidents={incidents} />
        </div>
        <div className="panel">
          <h2>Response Time Trend</h2>
          <ResponseTimeTrendChart logs={recentLogs} />
        </div>
      </div>

      <div className="panel">
        <h2>Incident Overview</h2>
        {loading ? <div className="empty-state">Loading incidents...</div> : <IncidentTable incidents={incidents} />}
      </div>

      <LogViewer />
    </>
  )
}
