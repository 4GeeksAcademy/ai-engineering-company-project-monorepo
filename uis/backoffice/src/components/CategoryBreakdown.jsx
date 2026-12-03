import React from 'react'
import './CategoryBreakdown.css'

function CategoryBreakdown({ categories }) {
  return (
    <div className="breakdown-card">
      <h3>Incidents by Category</h3>
      <div className="breakdown-list">
        {categories.map(cat => (
          <div key={cat.category} className="breakdown-row">
            <div className="row-info">
              <div className="row-label">{cat.category}</div>
              <div className="row-count">{cat.count} incidents</div>
            </div>
            <div className="row-percentage">{cat.percentage}</div>
            <div className="row-bar">
              <div
                className="bar-fill"
                style={{ width: cat.percentage }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default CategoryBreakdown
