"""Analysis API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.schemas.analysis import CreateAnalysisRequest, AnalysisResponse
from app.services.analysis_service import AnalysisService
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("/", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
def create_analysis(
    request: CreateAnalysisRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create an analysis request with LLM-generated SQL"""
    dataset = DatasetService.get_dataset(db, request.dataset_id)
    if not dataset or dataset.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    analysis = AnalysisService.create_analysis_record(db, user_id, request.dataset_id, request.question)

    try:
        # Generate SQL using LLM
        sql = AnalysisService.generate_sql_from_question(db, request.dataset_id, request.question)
        # Execute the generated SQL
        result = AnalysisService.execute_sql_on_dataset(db, analysis, sql)
        # Update analysis with results
        analysis = AnalysisService.update_analysis_result(db, analysis, sql, result)
    except Exception as exc:
        analysis.status = "failed"
        db.add(analysis)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return AnalysisResponse(
        id=analysis.id,
        dataset_id=analysis.dataset_id,
        question=analysis.question,
        status=analysis.status,
        sql_query=analysis.sql_query,
        result_json=analysis.result_json,
        created_at=analysis.created_at.isoformat(),
        updated_at=analysis.updated_at.isoformat() if analysis.updated_at else None,
    )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
    analysis_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get analysis results by ID"""
    analysis = AnalysisService.get_analysis(db, analysis_id)
    if not analysis or analysis.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")

    return AnalysisResponse(
        id=analysis.id,
        dataset_id=analysis.dataset_id,
        question=analysis.question,
        status=analysis.status,
        sql_query=analysis.sql_query,
        result_json=analysis.result_json,
        created_at=analysis.created_at.isoformat(),
        updated_at=analysis.updated_at.isoformat() if analysis.updated_at else None,
    )
