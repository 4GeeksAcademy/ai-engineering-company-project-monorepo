import React from 'react'
import RecordSummary from './RecordSummary'
import InvalidBreakdown from './InvalidBreakdown'
import CategoryBreakdown from './CategoryBreakdown'
import StatusBreakdown from './StatusBreakdown'
import SatisfactionMetrics from './SatisfactionMetrics'
import './AnalysisResults.css'

function AnalysisResults({ results }) {
  return (
    <div className="analysis-results">
      <RecordSummary results={results} />

      <InvalidBreakdown breakdown={results.invalid_breakdown} />

      <div className="results-grid">
        <CategoryBreakdown categories={results.categories} />
        <StatusBreakdown statuses={results.statuses} />
      </div>

      <SatisfactionMetrics
        closedRecords={results.closed_records}
        scoredRecords={results.scored_records}
        averageScore={results.average_satisfaction_score}
        distribution={results.satisfaction_distribution}
      />
    </div>
  )
}

export default AnalysisResults
