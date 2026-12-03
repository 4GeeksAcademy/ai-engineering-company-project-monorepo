import React from 'react'
import './ErrorMessage.css'

function ErrorMessage({ message }) {
  return (
    <div className="error-message">
      <div className="error-icon">✗</div>
      <div className="error-content">
        <div className="error-title">Analysis Failed</div>
        <div className="error-text">{message}</div>
      </div>
    </div>
  )
}

export default ErrorMessage
