import React from 'react'
import './StatusBreakdown.css'

function StatusBreakdown({ statuses }) {
  const statusColors = {
    'OPEN': '#3498db',
    'CLOSED': '#27ae60',
    'DISCARDED': '#95a5a6',
  }

  return (
    <div className="breakdown-card">
      <h3>Incidents by Status</h3>
      <div className="breakdown-list">
        {statuses.map(status => (
          <div key={status.status} className="breakdown-row">
            <div className="row-info">
              <div className="row-label" style={{ borderLeftColor: statusColors[status.status] }}>
                {status.status}
              </div>
              <div className="row-count">{status.count} incidents</div>
            </div>
            <div className="row-percentage">{status.percentage}</div>
            <div className="row-bar">
              <div
                className="bar-fill"
                style={{ width: status.percentage, backgroundColor: statusColors[status.status] }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default StatusBreakdown
