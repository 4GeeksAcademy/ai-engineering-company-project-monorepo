import React, { useState, useRef } from 'react'
import incidentApi from '../services/incidentApi'
import FileUpload from './FileUpload'
import AnalysisResults from './AnalysisResults'
import ErrorMessage from './ErrorMessage'
import LoadingSpinner from './LoadingSpinner'
import './IncidentAnalyzer.css'

function IncidentAnalyzer() {
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [fileName, setFileName] = useState(null)
  const fileInputRef = useRef(null)

  const handleFileSelect = async (file) => {
    setError(null)
    setLoading(true)
    setFileName(file.name)

    const response = await incidentApi.analyzeIncidents(file)

    if (response.success) {
      setResults(response.data)
    } else {
      setError(response.error)
      setResults(null)
    }

    setLoading(false)
  }

  const handleExport = async () => {
    setError(null)
    setLoading(true)

    const response = await incidentApi.exportResults()

    if (response.success) {
      const url = window.URL.createObjectURL(response.data)
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', 'results.csv')
      document.body.appendChild(link)
      link.click()
      link.parentNode.removeChild(link)
      window.URL.revokeObjectURL(url)
    } else {
      setError(response.error)
    }

    setLoading(false)
  }

  const handleReset = () => {
    setResults(null)
    setError(null)
    setFileName(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className="incident-analyzer">
      <div className="analyzer-container">
        {!results ? (
          <FileUpload
            onFileSelect={handleFileSelect}
            isLoading={loading}
            fileInputRef={fileInputRef}
          />
        ) : (
          <div className="results-section">
            <div className="results-header">
              <div>
                <h2>Analysis Complete ✓</h2>
                <p className="file-info">File analyzed: <strong>{fileName}</strong></p>
              </div>
              <button className="btn-reset" onClick={handleReset}>
                Analyze Another File
              </button>
            </div>

            <AnalysisResults results={results} />

            <div className="export-section">
              <button
                className="btn-export"
                onClick={handleExport}
                disabled={loading}
              >
                {loading ? 'Downloading...' : '📥 Download Results as CSV'}
              </button>
            </div>
          </div>
        )}

        {error && <ErrorMessage message={error} />}
        {loading && <LoadingSpinner />}
      </div>
    </div>
  )
}

export default IncidentAnalyzer
