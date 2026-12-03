import React from 'react'
import './SatisfactionMetrics.css'

function SatisfactionMetrics({
  closedRecords,
  scoredRecords,
  averageScore,
  distribution,
}) {
  const satisfactionLabels = {
    1: 'Very Dissatisfied',
    2: 'Dissatisfied',
    3: 'Neutral',
    4: 'Satisfied',
    5: 'Very Satisfied',
  }

  const satisfactionColors = {
    1: '#e74c3c',
    2: '#e67e22',
    3: '#f39c12',
    4: '#3498db',
    5: '#27ae60',
  }

  return (
    <div className="satisfaction-metrics">
      <h3>Satisfaction Analysis (Closed Cases)</h3>

      <div className="satisfaction-summary">
        <div className="metric-box">
          <div className="metric-label">Closed Cases</div>
          <div className="metric-value">{closedRecords}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Scored Cases</div>
          <div className="metric-value">{scoredRecords}</div>
        </div>
        <div className="metric-box average">
          <div className="metric-label">Average Score</div>
          <div className="metric-value">
            {averageScore !== null ? averageScore.toFixed(2) : 'N/A'}
            <span className="metric-unit"> / 5.00</span>
          </div>
        </div>
      </div>

      <div className="satisfaction-distribution">
        <div className="distribution-title">Score Distribution</div>
        {distribution.map(item => {
          const percentage = scoredRecords > 0
            ? ((item.count / scoredRecords) * 100).toFixed(1)
            : '0.0'
          return (
            <div key={item.score} className="distribution-item">
              <div className="distribution-left">
                <div
                  className="score-badge"
                  style={{ backgroundColor: satisfactionColors[item.score] }}
                >
                  {item.score}
                </div>
                <div className="score-info">
                  <div className="score-label">{satisfactionLabels[item.score]}</div>
                  <div className="score-count">{item.count} records</div>
                </div>
              </div>
              <div className="distribution-right">
                <div className="distribution-bar">
                  <div
                    className="distribution-fill"
                    style={{
                      width: `${percentage}%`,
                      backgroundColor: satisfactionColors[item.score],
                    }}
                  />
                </div>
                <div className="percentage">
                  {percentage}%
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default SatisfactionMetrics
