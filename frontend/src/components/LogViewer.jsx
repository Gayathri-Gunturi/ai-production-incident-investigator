import React, { useEffect, useState, useCallback } from 'react'
import { getLogs } from '../services/api.js'

const SERVICES = [
  'API Gateway',
  'Authentication Service',
  'User Service',
  'Payment Service',
  'Database Service',
]
const LEVELS = ['INFO', 'WARN', 'ERROR', 'CRITICAL']

export default function LogViewer() {
  const [logs, setLogs] = useState([])
  const [service, setService] = useState('')
  const [level, setLevel] = useState('')
  const [errorsOnly, setErrorsOnly] = useState(false)
  const [anomalousOnly, setAnomalousOnly] = useState(false)
  const [loading, setLoading] = useState(false)

  const fetchLogs = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getLogs({
        service,
        level,
        errors_only: errorsOnly,
        anomalous_only: anomalousOnly,
        limit: 300,
      })
      setLogs(data)
    } finally {
      setLoading(false)
    }
  }, [service, level, errorsOnly, anomalousOnly])

  useEffect(() => {
    fetchLogs()
  }, [fetchLogs])

  return (
    <div className="panel">
      <h2>Log Viewer</h2>
      <div className="filters">
        <select value={service} onChange={(e) => setService(e.target.value)}>
          <option value="">All services</option>
          {SERVICES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select value={level} onChange={(e) => setLevel(e.target.value)}>
          <option value="">All levels</option>
          {LEVELS.map((l) => (
            <option key={l} value={l}>{l}</option>
          ))}
        </select>
        <label>
          <input type="checkbox" checked={errorsOnly} onChange={(e) => setErrorsOnly(e.target.checked)} />
          Errors only
        </label>
        <label>
          <input type="checkbox" checked={anomalousOnly} onChange={(e) => setAnomalousOnly(e.target.checked)} />
          Anomalous only
        </label>
      </div>

      {loading ? (
        <div className="empty-state">Loading logs...</div>
      ) : (
        <div style={{ maxHeight: 420, overflowY: 'auto' }}>
          <table>
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Service</th>
                <th>Level</th>
                <th>Message</th>
                <th>Response Time</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id} className={log.is_anomaly ? 'row-anomalous' : ''}>
                  <td>{log.timestamp.replace('T', ' ')}</td>
                  <td>{log.service}</td>
                  <td>{log.level}</td>
                  <td>{log.message}</td>
                  <td>{Math.round(log.response_time_ms)} ms</td>
                  <td>{log.status_code}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!logs.length && <div className="empty-state">No logs match these filters.</div>}
        </div>
      )}
    </div>
  )
}
