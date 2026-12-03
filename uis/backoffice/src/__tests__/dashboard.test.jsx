import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import App from '../App'
import AnalysisResults from '../components/AnalysisResults'
import SatisfactionMetrics from '../components/SatisfactionMetrics'

describe('Dashboard', () => {
  it('provides navigation to the incident analysis page', () => {
    const html = renderToStaticMarkup(<App />)
    expect(html).toContain('aria-label="Main navigation"')
    expect(html).toContain('href="#incident-analysis"')
    expect(html).toContain('id="incident-analysis"')
  })

  it('shows all invalid reasons when no records are invalid', () => {
    const results = {
      total_records: 0,
      valid_records: 0,
      invalid_records: 0,
      invalid_breakdown: {
        missing_location_id: 0,
        invalid_category: 0,
        empty_description: 0,
        missing_reporter_id: 0,
        closed_no_score: 0,
        invalid_score_range: 0,
      },
      categories: [],
      statuses: [],
      closed_records: 0,
      scored_records: 0,
      average_satisfaction_score: null,
      satisfaction_distribution: [],
    }
    const html = renderToStaticMarkup(<AnalysisResults results={results} />)
    expect(html).toContain('Invalid Records Breakdown')
    expect(html.match(/class="breakdown-item"/g)).toHaveLength(6)
    expect(html.match(/class="item-count">0</g)).toHaveLength(6)

    results.invalid_records = 1
    results.invalid_breakdown.invalid_category = 1
    const mixedHtml = renderToStaticMarkup(<AnalysisResults results={results} />)
    expect(mixedHtml.match(/class="breakdown-item"/g)).toHaveLength(6)
    expect(mixedHtml.match(/class="item-count">0</g)).toHaveLength(5)
    expect(mixedHtml.match(/class="item-count">1</g)).toHaveLength(1)
  })

  it('uses the displayed share for bar widths, including zero scores', () => {
    const distribution = [{ score: 1, count: 1 }, { score: 2, count: 2 }]
    const html = renderToStaticMarkup(
      <SatisfactionMetrics closedRecords={3} scoredRecords={3} averageScore={null} distribution={distribution} />,
    )
    expect(html).toContain('width:33.3%')
    expect(html).toContain('>33.3%<')
    expect(html).toContain('width:66.7%')
    expect(html).toContain('>66.7%<')

    const emptyHtml = renderToStaticMarkup(
      <SatisfactionMetrics closedRecords={0} scoredRecords={0} averageScore={null} distribution={[{ score: 1, count: 0 }]} />,
    )
    expect(emptyHtml).toContain('width:0.0%')
    expect(emptyHtml).toContain('>0.0%<')
  })
})
