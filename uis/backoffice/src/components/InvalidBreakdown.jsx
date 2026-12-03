import React from 'react'
import './InvalidBreakdown.css'

function InvalidBreakdown({ breakdown }) {
  const reasons = [
    { key: 'missing_location_id', label: 'Missing location_id' },
    { key: 'invalid_category', label: 'Invalid or missing category' },
    { key: 'empty_description', label: 'Empty or short description' },
    { key: 'missing_reporter_id', label: 'Missing reporter_id' },
    { key: 'closed_no_score', label: 'Closed case, no score' },
    { key: 'invalid_score_range', label: 'Invalid satisfaction score' },
  ]

  return (
    <div className="invalid-breakdown">
      <h3>Invalid Records Breakdown</h3>
      <div className="breakdown-items">
        {reasons.map(reason => (
          <div key={reason.key} className="breakdown-item">
            <div className="item-label">{reason.label}</div>
            <div className="item-count">{breakdown[reason.key]}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default InvalidBreakdown
