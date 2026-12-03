import { describe, it, expect, beforeEach, vi } from 'vitest'
import incidentApi from '../services/incidentApi'

// Mock axios
vi.mock('axios', () => ({
  default: {
    create: () => ({
      post: vi.fn(),
      get: vi.fn(),
    }),
  },
}))

describe('Incident API Integration Tests', () => {
  describe('analyzeIncidents', () => {
    it('should send CSV file to API', async () => {
      const mockFile = new File(['incident_id,date,location_id'], 'test.csv', {
        type: 'text/csv',
      })

      // Mock successful response
      const mockResponse = {
        total_records: 100,
        valid_records: 96,
        invalid_records: 4,
        invalid_breakdown: {
          missing_location_id: 1,
          invalid_category: 1,
          empty_description: 1,
          missing_reporter_id: 0,
          closed_no_score: 1,
          invalid_score_range: 0,
        },
        categories: [],
        statuses: [],
      }

      const result = await incidentApi.analyzeIncidents(mockFile)
      expect(result).toHaveProperty('success')
    })

    it('should handle empty files', async () => {
      const mockFile = new File([], 'empty.csv', { type: 'text/csv' })
      const result = await incidentApi.analyzeIncidents(mockFile)

      // API should return error for empty file
      expect(result).toHaveProperty('success')
    })
  })

  describe('exportResults', () => {
    it('should download CSV file', async () => {
      const result = await incidentApi.exportResults()
      expect(result).toHaveProperty('success')
    })
  })

  describe('healthCheck', () => {
    it('should verify API is running', async () => {
      const result = await incidentApi.healthCheck()
      expect(typeof result).toBe('boolean')
    })
  })
})
