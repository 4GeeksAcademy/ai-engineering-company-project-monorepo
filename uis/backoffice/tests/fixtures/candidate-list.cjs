/**
 * CommonJS fixture for Playwright browser tests.
 * Mirrors the TypeScript fixture in candidate-list.ts.
 */
const candidateList = {
  data: [{
    id: "fixture-1",
    full_name: "Test Candidate",
    email: "candidate@example.test",
    phone: "555-0100",
    position: "Test Engineer",
    linkedin_url: null,
    cv_url: null,
    status: "in_progress",
    stage: "technical_interview",
    experience_years: 3,
    notes_count: 0,
    applied_at: "2026-01-10T00:00:00Z",
    updated_at: "2026-01-10T00:00:00Z",
  }],
  total: 3,
  page: 1,
  limit: 1,
};

module.exports = { candidateList };
