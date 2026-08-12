"""Dataset API endpoints"""
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.schemas.dataset import DatasetResponse, DatasetListResponse, DatasetProfileResponse
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    name: str = Form(...),
    description: str = Form(None),
    file: UploadFile = File(...),
    authorization: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a dataset file"""
    user_id = authorization

    try:
        contents = file.file.read()
        DatasetService.validate_file(file.filename, len(contents))
        file_path = DatasetService.save_upload(file.filename, contents)
        df = DatasetService.load_dataframe(file_path)
        profile = DatasetService.profile_dataframe(df)
        dataset = DatasetService.create_dataset_record(
            db=db,
            user_id=user_id,
            name=name,
            description=description,
            file_name=file.filename,
            file_format=file.filename.split('.')[-1].lower(),
            row_count=profile['row_count'],
            column_count=profile['column_count'],
            profile_json=profile,
        )
        return DatasetResponse(
            id=dataset.id,
            name=dataset.name,
            description=dataset.description,
            file_name=dataset.file_name,
            file_format=dataset.file_format,
            row_count=dataset.row_count,
            column_count=dataset.column_count,
            uploaded_at=dataset.uploaded_at.isoformat(),
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error))


@router.get("/", response_model=DatasetListResponse)
def list_datasets(
    authorization: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List user datasets"""
    user_id = authorization
    datasets = DatasetService.list_datasets(db, user_id)
    return DatasetListResponse(datasets=datasets)


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: str,
    authorization: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get dataset details"""
    dataset = DatasetService.get_dataset(db, dataset_id)
    if not dataset or dataset.user_id != authorization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return DatasetResponse(
        id=dataset.id,
        name=dataset.name,
        description=dataset.description,
        file_name=dataset.file_name,
        file_format=dataset.file_format,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        uploaded_at=dataset.uploaded_at.isoformat(),
    )


@router.get("/{dataset_id}/profile", response_model=DatasetProfileResponse)
def get_dataset_profile(
    dataset_id: str,
    authorization: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get dataset profile"""
    dataset = DatasetService.get_dataset(db, dataset_id)
    if not dataset or dataset.user_id != authorization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    profile = DatasetService.get_profile(db, dataset_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset profile not found")
    return DatasetProfileResponse(dataset_id=dataset_id, profile_json=profile.profile_json)
