const BASE_URL = 'http://127.0.0.1:8000'

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options)
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch (e) {
      // response wasn't JSON (e.g. plain text report) - ignore
    }
    throw new Error(detail)
  }
  return res
}

export async function getHealth() {
  const res = await request('/health')
  return res.json()
}

export async function uploadLogs(file) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await request('/logs/upload', { method: 'POST', body: formData })
  return res.json()
}

export async function getIncidents() {
  const res = await request('/incidents')
  return res.json()
}

export async function getIncident(id) {
  const res = await request(`/incidents/${id}`)
  return res.json()
}

export async function analyzeIncident(id) {
  const res = await request(`/incidents/${id}/analyze`, { method: 'POST' })
  return res.json()
}

export async function downloadReport(id) {
  const res = await request(`/incidents/${id}/report`)
  const text = await res.text()
  const blob = new Blob([text], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `incident_${id}_report.md`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export async function getLogs(params = {}) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== '' && v !== undefined && v !== false)
  ).toString()
  const res = await request(`/logs${query ? `?${query}` : ''}`)
  return res.json()
}
