import React from 'react'
import { HashRouter, Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard.jsx'
import IncidentDetails from './pages/IncidentDetails.jsx'

export default function App() {
  return (
    <HashRouter>
      <div className="app-shell">
        <header className="app-header">
          <h1>Production Incident Center</h1>
          <p>AI-assisted production monitoring and incident investigation</p>
        </header>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/incidents/:id" element={<IncidentDetails />} />
        </Routes>
      </div>
    </HashRouter>
  )
}
