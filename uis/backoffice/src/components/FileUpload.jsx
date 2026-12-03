import React, { useState } from 'react'
import './FileUpload.css'

function FileUpload({ onFileSelect, isLoading, fileInputRef }) {
  const [dragActive, setDragActive] = useState(false)

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)

    const files = e.dataTransfer.files
    if (files && files.length > 0) {
      const file = files[0]
      if (file.type === 'text/csv' || file.name.endsWith('.csv')) {
        onFileSelect(file)
      } else {
        alert('Please upload a CSV file')
      }
    }
  }

  const handleChange = (e) => {
    const files = e.target.files
    if (files && files.length > 0) {
      onFileSelect(files[0])
    }
  }

  const handleClick = () => {
    fileInputRef.current?.click()
  }

  return (
    <div className="file-upload">
      <div
        className={`upload-area ${dragActive ? 'active' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={handleClick}
      >
        <div className="upload-content">
          <div className="upload-icon">📁</div>
          <h2>Upload Incident CSV</h2>
          <p className="upload-text">Drag and drop your CSV file here, or click to select</p>
          <p className="file-hint">Supported format: CSV (UTF-8 encoded)</p>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          onChange={handleChange}
          disabled={isLoading}
          className="file-input"
        />
      </div>

      <div className="upload-info">
        <h3>What to upload:</h3>
        <ul>
          <li>CSV file with incident data</li>
          <li>UTF-8 encoding required</li>
          <li>Must include all required columns</li>
          <li>Supports files with 100+ records</li>
        </ul>
      </div>
    </div>
  )
}

export default FileUpload
