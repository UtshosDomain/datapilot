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
    """Create an analysis request"""
    dataset = DatasetService.get_dataset(db, request.dataset_id)
    if not dataset or dataset.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    analysis = AnalysisService.create_analysis_record(db, user_id, request.dataset_id, request.question)

    # Generate simple SQL for now; replace with LLM in Phase 4
    sql = f"SELECT * FROM dataset LIMIT 100"
    try:
        result = AnalysisService.execute_sql_on_dataset(db, analysis, sql)
        analysis = AnalysisService.update_analysis_result(db, analysis, sql, result)
    except Exception as exc:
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
