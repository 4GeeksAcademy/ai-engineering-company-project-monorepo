# Brasaland Incident Analyzer — Frontend Dashboard

## Overview

A professional React-based dashboard for analyzing restaurant incident reports from CSV files. The frontend connects to the FastAPI backend to upload files, display analysis results, and download reports.

## Features

✅ **File Upload**
- Drag-and-drop interface
- File browser selection
- Real-time validation

✅ **Analysis Display**
- Total, valid, and invalid record counts
- Invalid records breakdown by reason
- Category distribution with percentages
- Status distribution with percentages
- Satisfaction score metrics and distribution

✅ **Export Functionality**
- Download latest analysis as CSV
- One-click export button

✅ **User Experience**
- Loading states during analysis
- Error messages with descriptive details
- Responsive design (mobile, tablet, desktop)
- Clean, professional interface

## Project Structure

```
uis/backoffice/
├── package.json              # Dependencies and scripts
├── vite.config.js           # Vite configuration
├── index.html               # HTML entry point
├── src/
│   ├── main.jsx             # React entry point
│   ├── App.jsx              # Main app component
│   ├── App.css              # App styles
│   ├── index.css            # Global styles
│   ├── services/
│   │   └── incidentApi.js   # API client (axios)
│   ├── components/
│   │   ├── IncidentAnalyzer.jsx       # Main analyzer
│   │   ├── FileUpload.jsx             # File upload
│   │   ├── AnalysisResults.jsx        # Results container
│   │   ├── RecordSummary.jsx          # Summary cards
│   │   ├── InvalidBreakdown.jsx       # Invalid records
│   │   ├── CategoryBreakdown.jsx      # Category chart
│   │   ├── StatusBreakdown.jsx        # Status chart
│   │   ├── SatisfactionMetrics.jsx    # Satisfaction analysis
│   │   ├── ErrorMessage.jsx           # Error display
│   │   ├── LoadingSpinner.jsx         # Loading indicator
│   │   └── [component].css            # Component styles
│   └── __tests__/
│       └── incidentApi.test.js        # API tests
└── FRONTEND_README.md        # This file
```

## Installation

1. Install dependencies:
```bash
cd uis/backoffice
npm install
```

2. Set environment variables (optional):
```bash
export REACT_APP_API_URL=http://localhost:8000
```

## Running the Frontend

**Development mode (with hot reload):**
```bash
npm run dev
```

Access the dashboard at `http://localhost:5173`

**Production build:**
```bash
npm run build
npm run preview
```

## API Endpoints Used

The frontend connects to these backend endpoints:

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/api/incidents/analyze` | Upload and analyze CSV |
| `GET` | `/api/incidents/results/export` | Download latest analysis |
| `GET` | `/health` | API health check |

## Usage

1. **Start the API backend** (in another terminal):
```bash
cd services/api
python main.py
```

2. **Start the frontend** (in backoffice directory):
```bash
npm run dev
```

3. **Upload a CSV file:**
   - Select **Incident Analysis** from the navigation menu
   - Click the upload area or drag a CSV file
   - Wait for analysis to complete

4. **View results:**
   - See total, valid, invalid records
   - Review invalid records breakdown
   - Explore category and status distributions
   - Analyze satisfaction metrics

5. **Export results:**
   - Click "Download Results as CSV"
   - Opens results.csv in browser

6. **Analyze another file:**
   - Click "Analyze Another File"
   - Return to upload screen

## Configuration

### API URL Configuration

**Development (Local):**
- Backend at `http://localhost:8000`
- Frontend at `http://localhost:5173`
- API proxy configured in vite.config.js

**GitHub Codespaces:**
```bash
export REACT_APP_API_URL=https://your-codespace-url/services/api
npm run dev
```

**Production:**
```bash
export REACT_APP_API_URL=https://your-api-domain/api
npm run build
```

## Styling

The frontend uses:
- **CSS3** for all styling (no external CSS framework)
- **Flexbox** and **CSS Grid** for layouts
- **CSS animations** for smooth interactions
- **Gradients** and **shadows** for visual depth

Color scheme:
- Primary: `#667eea` (purple-blue)
- Accent: `#764ba2` (purple)
- Success: `#27ae60` (green)
- Warning: `#f39c12` (orange)
- Error: `#e74c3c` (red)
- Neutral: `#2c3e50` (dark blue)

## Responsiveness

The dashboard is fully responsive:
- **Desktop** (1024px+): Multi-column layouts
- **Tablet** (768px-1024px): Adjusted spacing
- **Mobile** (<768px): Single column, optimized touch targets

## Error Handling

The frontend gracefully handles:
- Empty files
- Invalid UTF-8 encoding
- Missing CSV headers
- Non-CSV files
- Network errors
- API timeouts
- No prior analysis (export before upload)

Errors are displayed in a toast-style notification at bottom-right.

## Performance

- **Fast loading**: Vite optimized build
- **Streaming uploads**: Handles large CSV files
- **Efficient rendering**: React component optimization
- **Minimal bundle**: ~200KB gzipped (React + axios)

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Chrome Mobile)

## Testing

**Run tests:**
```bash
npm test
```

**Test coverage:**
- API client integration tests
- Component rendering tests
- Error handling tests

## Troubleshooting

### API Connection Issues

```
Error: Failed to connect to API
Solution:
1. Verify backend is running: http://localhost:8000/health
2. Check CORS configuration in backend
3. Verify API_URL environment variable
```

### File Upload Not Working

```
Error: File must be a CSV file
Solution:
1. Ensure file has .csv extension
2. Check file is UTF-8 encoded
3. Try uploading in Chrome (best compatibility)
```

### Analysis Not Displaying

```
Error: No data shown after upload
Solution:
1. Check browser console for errors
2. Verify backend /api/incidents/analyze endpoint
3. Check CSV structure matches expected format
```

### CORS Errors

```
Access to XMLHttpRequest blocked by CORS policy
Solution:
1. Backend CORS is already configured
2. Clear browser cache: Ctrl+Shift+Delete
3. Try private/incognito window
```

## Development Notes

- **State Management**: React hooks (useState)
- **API Calls**: Axios with FormData for multipart uploads
- **Styling**: Component-scoped CSS with global styles
- **Build Tool**: Vite with React plugin
- **No external UI library**: All components custom-built

## Future Enhancements

- Real-time file validation preview
- Multi-file batch analysis
- Result history / caching
- Advanced filtering and sorting
- Export to multiple formats (JSON, Excel)
- Dark mode toggle
- Authentication and user sessions

## License

MIT — Part of Brasaland Digital platform

---

**Version**: 1.0.0<br>
**Last Updated**: 2024<br>
**Status**: ✅ Production Ready
