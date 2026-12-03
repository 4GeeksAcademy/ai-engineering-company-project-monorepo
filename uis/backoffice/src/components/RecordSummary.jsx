import React from 'react'
import './RecordSummary.css'

function RecordSummary({ results }) {
  const validPercentage = results.total_records > 0
    ? ((results.valid_records / results.total_records) * 100).toFixed(1)
    : 0

  const invalidPercentage = results.total_records > 0
    ? ((results.invalid_records / results.total_records) * 100).toFixed(1)
    : 0

  return (
    <div className="record-summary">
      <div className="summary-card total">
        <div className="card-icon">📊</div>
        <div className="card-content">
          <div className="card-label">Total Records</div>
          <div className="card-value">{results.total_records}</div>
        </div>
      </div>

      <div className="summary-card valid">
        <div className="card-icon">✓</div>
        <div className="card-content">
          <div className="card-label">Valid Records</div>
          <div className="card-value">{results.valid_records}</div>
          <div className="card-percentage">{validPercentage}%</div>
        </div>
      </div>

      <div className="summary-card invalid">
        <div className="card-icon">⚠</div>
        <div className="card-content">
          <div className="card-label">Invalid Records</div>
          <div className="card-value">{results.invalid_records}</div>
          <div className="card-percentage">{invalidPercentage}%</div>
        </div>
      </div>
    </div>
  )
}

export default RecordSummary
