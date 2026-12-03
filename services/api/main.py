"""
Brasaland Incident Analyzer API
Phase 2: FastAPI backend for incident CSV analysis and export
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
import io
import csv
import sys
from pathlib import Path

# Add shared module to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.brasaland_analysis import (
    analyze_csv_bytes,
    result_to_csv_rows,
    ValidationResult
)


# Pydantic models for API responses
class InvalidRecordsBreakdown(BaseModel):
    missing_location_id: int
    invalid_category: int
    empty_description: int
    missing_reporter_id: int
    closed_no_score: int
    invalid_score_range: int


class CategoryBreakdown(BaseModel):
    category: str
    count: int
    percentage: str


class StatusBreakdown(BaseModel):
    status: str
    count: int
    percentage: str


class SatisfactionScore(BaseModel):
    score: int
    count: int
    label: str


class AnalysisResponse(BaseModel):
    total_records: int
    valid_records: int
    invalid_records: int
    invalid_breakdown: InvalidRecordsBreakdown
    categories: List[CategoryBreakdown]
    statuses: List[StatusBreakdown]
    closed_records: int
    scored_records: int
    average_satisfaction_score: Optional[float]
    satisfaction_distribution: List[SatisfactionScore]


class ErrorResponse(BaseModel):
    error: str
    details: Optional[str] = None


# Store last successful analysis result
last_analysis: Optional[ValidationResult] = None


def calculate_percentages(count: int, total: int) -> str:
    """Calculate and format percentage"""
    if total == 0:
        return "0.0%"
    return f"{(count / total) * 100:.1f}%"


def validation_result_to_response(result: ValidationResult) -> AnalysisResponse:
    """Convert ValidationResult to API response"""

    categories = []
    for category, count in sorted(result.category_counts.items()):
        percentage = calculate_percentages(count, result.valid_records)
        categories.append(CategoryBreakdown(
            category=category,
            count=count,
            percentage=percentage
        ))

    statuses = []
    for status in ['OPEN', 'CLOSED', 'DISCARDED']:
        count = result.status_counts[status]
        percentage = calculate_percentages(count, result.valid_records)
        statuses.append(StatusBreakdown(
            status=status,
            count=count,
            percentage=percentage
        ))

    score_labels = {
        1: "Very dissatisfied",
        2: "Dissatisfied",
        3: "Neutral",
        4: "Satisfied",
        5: "Very satisfied"
    }

    satisfaction_dist = []
    for score in [1, 2, 3, 4, 5]:
        count = result.score_distribution[score]
        satisfaction_dist.append(SatisfactionScore(
            score=score,
            count=count,
            label=score_labels[score]
        ))

    avg_score = None
    if result.satisfaction_scores:
        avg_score = sum(result.satisfaction_scores) / len(result.satisfaction_scores)

    return AnalysisResponse(
        total_records=result.total_records,
        valid_records=result.valid_records,
        invalid_records=result.invalid_records,
        invalid_breakdown=InvalidRecordsBreakdown(
            missing_location_id=result.missing_location_id,
            invalid_category=result.invalid_category,
            empty_description=result.empty_description,
            missing_reporter_id=result.missing_reporter_id,
            closed_no_score=result.closed_no_score,
            invalid_score_range=result.invalid_score_range
        ),
        categories=categories,
        statuses=statuses,
        closed_records=result.status_counts['CLOSED'],
        scored_records=len(result.satisfaction_scores),
        average_satisfaction_score=avg_score,
        satisfaction_distribution=satisfaction_dist
    )


# Create FastAPI app
app = FastAPI(
    title="Brasaland Incident Analyzer API",
    description="API for analyzing restaurant incident reports from CSV files",
    version="2.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "Brasaland Incident Analyzer API"}


@app.post("/api/test/reset")
async def reset_state():
    """Reset API state (for testing only)"""
    global last_analysis
    last_analysis = None
    return {"status": "reset"}


@app.post("/api/incidents/analyze", response_model=AnalysisResponse)
async def analyze_incidents(file: UploadFile = File(...)):
    """
    Analyze a CSV file containing incident reports.

    Accepts multipart/form-data with CSV file.
    Returns full analysis as JSON.
    """
    global last_analysis

    # Validate file type
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file provided"
        )

    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="File must be a CSV file"
        )

    try:
        # Read file content
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        # Analyze CSV
        result, error = analyze_csv_bytes(content)

        if error:
            raise HTTPException(
                status_code=400,
                detail=error
            )

        # Store last successful analysis
        last_analysis = result

        # Convert to response format
        return validation_result_to_response(result)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.get("/api/incidents/results/export")
async def export_results():
    """
    Download the latest successful analysis as results.csv
    """
    global last_analysis

    if last_analysis is None:
        raise HTTPException(
            status_code=400,
            detail="No analysis available. Upload and analyze a CSV file first."
        )

    try:
        # Generate CSV rows
        rows = result_to_csv_rows(last_analysis)

        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerows(rows)

        # Convert to bytes
        csv_bytes = output.getvalue().encode('utf-8')

        # Return as file download
        return StreamingResponse(
            io.BytesIO(csv_bytes),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=results.csv"}
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating export: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
