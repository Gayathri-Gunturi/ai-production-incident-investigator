import React from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from 'recharts'

const SEVERITY_COLORS = { P1: '#ef4444', P2: '#f97316', P3: '#eab308', P4: '#64748b' }
const AXIS_COLOR = '#8b93a7'

export function SeverityDistributionChart({ incidents }) {
  const counts = { P1: 0, P2: 0, P3: 0, P4: 0 }
  incidents.forEach((inc) => {
    if (inc.severity && counts[inc.severity] !== undefined) counts[inc.severity]++
  })
  const data = Object.entries(counts)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }))

  if (!data.length) return <div className="empty-state">No data yet.</div>

  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
          {data.map((entry) => (
            <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name]} />
          ))}
        </Pie>
        <Tooltip contentStyle={{ background: '#131722', border: '1px solid #232838' }} />
      </PieChart>
    </ResponsiveContainer>
  )
}

export function ErrorsByServiceChart({ incidents }) {
  const counts = {}
  incidents.forEach((inc) => {
    inc.affected_services.split(', ').forEach((svc) => {
      counts[svc] = (counts[svc] || 0) + inc.error_count
    })
  })
  const data = Object.entries(counts).map(([service, errors]) => ({ service, errors }))

  if (!data.length) return <div className="empty-state">No data yet.</div>

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#232838" />
        <XAxis dataKey="service" tick={{ fill: AXIS_COLOR, fontSize: 11 }} interval={0} angle={-15} textAnchor="end" height={60} />
        <YAxis tick={{ fill: AXIS_COLOR, fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#131722', border: '1px solid #232838' }} />
        <Bar dataKey="errors" fill="#ef4444" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export function IncidentsOverTimeChart({ incidents }) {
  const data = [...incidents]
    .sort((a, b) => new Date(a.start_time) - new Date(b.start_time))
    .map((inc) => ({
      time: inc.start_time.slice(11, 16),
      events: inc.event_count,
    }))

  if (!data.length) return <div className="empty-state">No data yet.</div>

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#232838" />
        <XAxis dataKey="time" tick={{ fill: AXIS_COLOR, fontSize: 11 }} />
        <YAxis tick={{ fill: AXIS_COLOR, fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#131722', border: '1px solid #232838' }} />
        <Line type="monotone" dataKey="events" stroke="#4f8bff" strokeWidth={2} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  )
}

export function ResponseTimeTrendChart({ logs }) {
  const data = logs.map((log) => ({
    time: log.timestamp.slice(11, 19),
    response_time_ms: log.response_time_ms,
  }))

  if (!data.length) return <div className="empty-state">No data yet.</div>

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#232838" />
        <XAxis dataKey="time" tick={{ fill: AXIS_COLOR, fontSize: 10 }} interval={Math.ceil(data.length / 8)} />
        <YAxis tick={{ fill: AXIS_COLOR, fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#131722', border: '1px solid #232838' }} />
        <Line type="monotone" dataKey="response_time_ms" stroke="#22c55e" strokeWidth={1.5} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  )
}
