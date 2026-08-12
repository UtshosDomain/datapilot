"""Dataset service for upload, metadata, and profiling"""
import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.dataset import Dataset, DatasetProfile


class DatasetService:
    """Dataset service"""

    @staticmethod
    def save_upload(file_name: str, file_contents: bytes) -> str:
        """Save uploaded file to upload directory"""
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / file_name
        with open(file_path, "wb") as f:
            f.write(file_contents)
        return str(file_path)

    @staticmethod
    def validate_file(file_name: str, file_size: int) -> None:
        """Validate upload file extension and size"""
        extension = file_name.split(".")[-1].lower()
        if extension not in settings.ALLOWED_UPLOAD_FORMATS:
            raise ValueError("Unsupported file type")
        if file_size > settings.MAX_FILE_SIZE_BYTES:
            raise ValueError("File exceeds maximum allowed size")

    @staticmethod
    def load_dataframe(file_path: str) -> pd.DataFrame:
        """Load a file into a pandas DataFrame"""
        extension = file_path.split('.')[-1].lower()
        if extension == 'csv':
            return pd.read_csv(file_path)
        if extension == 'xlsx':
            return pd.read_excel(file_path)
        if extension == 'parquet':
            return pd.read_parquet(file_path)
        raise ValueError("Unsupported file type")

    @staticmethod
    def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
        """Create a profile dictionary from a DataFrame"""
        profile = {
            'row_count': int(df.shape[0]),
            'column_count': int(df.shape[1]),
            'columns': [],
            'created_at': datetime.utcnow().isoformat() + 'Z',
        }

        for column in df.columns:
            series = df[column]
            profile['columns'].append(
                {
                    'name': str(column),
                    'dtype': str(series.dtype),
                    'null_count': int(series.isna().sum()),
                    'null_percentage': float(series.isna().mean() * 100),
                    'unique_count': int(series.nunique(dropna=True)),
                    'sample_values': series.dropna().head(5).astype(str).tolist(),
                }
            )

        return profile

    @staticmethod
    def create_dataset_record(
        db: Session,
        user_id: str,
        name: str,
        description: str,
        file_name: str,
        file_format: str,
        row_count: int,
        column_count: int,
        profile_json: dict[str, Any],
    ) -> Dataset:
        """Create dataset and profile records in the database"""
        dataset = Dataset(
            user_id=user_id,
            name=name,
            description=description,
            file_name=file_name,
            file_format=file_format,
            row_count=row_count,
            column_count=column_count,
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        dataset_profile = DatasetProfile(
            dataset_id=dataset.id,
            profile_json=profile_json,
        )
        db.add(dataset_profile)
        db.commit()
        db.refresh(dataset_profile)

        return dataset

    @staticmethod
    def get_dataset(db: Session, dataset_id: str) -> Dataset | None:
        """Get a dataset by ID"""
        return db.query(Dataset).filter(Dataset.id == dataset_id).first()

    @staticmethod
    def list_datasets(db: Session, user_id: str) -> list[Dataset]:
        """List datasets for a user"""
        return db.query(Dataset).filter(Dataset.user_id == user_id).all()

    @staticmethod
    def get_profile(db: Session, dataset_id: str) -> DatasetProfile | None:
        """Get dataset profile"""
        return db.query(DatasetProfile).filter(DatasetProfile.dataset_id == dataset_id).first()
