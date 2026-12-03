import React from 'react'
import IncidentAnalyzer from './components/IncidentAnalyzer'
import './App.css'

function App() {
  return (
    <div className="app">
      <header className="app-header">
        <div className="header-container">
          <h1>🍗 Brasaland Incident Analyzer</h1>
          <p className="subtitle">Restaurant Operations Dashboard</p>
          <nav className="app-nav" aria-label="Main navigation">
            <a href="#incident-analysis" aria-current="page">Incident Analysis</a>
          </nav>
        </div>
      </header>

      <main id="incident-analysis" className="app-main" tabIndex="-1">
        <IncidentAnalyzer />
      </main>

      <footer className="app-footer">
        <p>&copy; 2024 Brasaland Digital. All rights reserved.</p>
      </footer>
    </div>
  )
}

export default App
