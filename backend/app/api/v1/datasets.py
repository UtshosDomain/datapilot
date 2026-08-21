"""Dataset API endpoints"""
import logging
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.schemas.dataset import DatasetResponse, DatasetListResponse, DatasetProfileResponse
from app.services.dataset_service import DatasetService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _to_response(dataset) -> DatasetResponse:
    return DatasetResponse(
        id=str(dataset.id),
        name=dataset.name,
        description=dataset.description,
        file_name=dataset.file_name,
        file_format=dataset.file_format,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        uploaded_at=dataset.uploaded_at.isoformat(),
    )


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    name: str = Form(...),
    description: str = Form(None),
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a dataset file"""
    try:
        contents = file.file.read()
        DatasetService.validate_file(file.filename, len(contents))
        stored_name, file_path = DatasetService.save_upload(file.filename, contents)
        df = DatasetService.load_dataframe(file_path)
        profile = DatasetService.profile_dataframe(df)
        dataset = DatasetService.create_dataset_record(
            db=db,
            user_id=user_id,
            name=name,
            description=description,
            file_name=stored_name,
            file_format=stored_name.rsplit(".", 1)[-1].lower(),
            row_count=profile['row_count'],
            column_count=profile['column_count'],
            profile_json=profile,
        )
        return _to_response(dataset)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except Exception:
        logger.exception("Unexpected failure processing dataset upload")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process upload. Please verify the file and try again.",
        )


@router.get("/", response_model=DatasetListResponse)
def list_datasets(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List user datasets (paginated, newest first)."""
    datasets = DatasetService.list_datasets(db, user_id, limit=limit, offset=offset)
    return DatasetListResponse(datasets=[_to_response(d) for d in datasets])


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get dataset details"""
    dataset = DatasetService.get_dataset(db, dataset_id)
    if not dataset or str(dataset.user_id) != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return _to_response(dataset)


@router.get("/{dataset_id}/profile", response_model=DatasetProfileResponse)
def get_dataset_profile(
    dataset_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get dataset profile"""
    dataset = DatasetService.get_dataset(db, dataset_id)
    if not dataset or str(dataset.user_id) != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    profile = DatasetService.get_profile(db, dataset_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset profile not found")
    return DatasetProfileResponse(dataset_id=dataset_id, profile_json=profile.profile_json)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a dataset (and its stored file + profile)."""
    success = DatasetService.delete_dataset(db, dataset_id, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return None
