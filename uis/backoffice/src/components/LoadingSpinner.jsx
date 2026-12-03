import React from 'react'
import './LoadingSpinner.css'

function LoadingSpinner() {
  return (
    <div className="loading-overlay">
      <div className="spinner">
        <div className="spinner-ring"></div>
        <div className="spinner-text">Analyzing...</div>
      </div>
    </div>
  )
}

export default LoadingSpinner
