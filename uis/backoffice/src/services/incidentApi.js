import axios from 'axios'

// Use Vite's import.meta.env instead of process.env
// In development, the Vite proxy handles /api -> http://localhost:8000
// In production, use relative URLs or configure VITE_API_URL
const API_BASE_URL = import.meta.env.VITE_API_URL || ''

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
})

export const incidentApi = {
  /**
   * Analyze a CSV file containing incident reports
   * @param {File} file - CSV file to analyze
   * @returns {Promise<Object>} Analysis results
   */
  async analyzeIncidents(file) {
    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await client.post('/api/incidents/analyze', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || error.message || 'Unknown error occurred',
      }
    }
  },

  /**
   * Download the latest analysis as CSV
   * @returns {Promise<Blob>} CSV file content
   */
  async exportResults() {
    try {
      const response = await client.get('/api/incidents/results/export', {
        responseType: 'blob',
      })
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || error.message || 'Unknown error occurred',
      }
    }
  },

  /**
   * Check API health
   * @returns {Promise<boolean>} API is healthy
   */
  async healthCheck() {
    try {
      const response = await client.get('/health')
      return response.data?.status === 'ok'
    } catch {
      return false
    }
  },
}

export default incidentApi
