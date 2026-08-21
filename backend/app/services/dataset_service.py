"""Dataset service for upload, metadata, and profiling"""
import logging
import os
import re
import uuid
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.dataset import Dataset, DatasetProfile
from app.utils.ids import coerce_uuid


logger = logging.getLogger(__name__)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")

# ---------------------------------------------------------------------------
# DataFrame cache (Phase 9 performance)
#
# Re-parsing an uploaded file from disk for every SQL execution is the
# hottest path in the analysis pipeline. This tiny LRU caches parsed
# DataFrames keyed by (path, mtime_ns, size) so repeated queries against the
# same dataset skip disk I/O entirely, while edits/replace uploads (new
# inode stats) invalidate automatically. Bounded to keep memory predictable.
# ---------------------------------------------------------------------------

_DATAFRAME_CACHE_MAX = 8
_dataframe_cache: "OrderedDict[tuple, pd.DataFrame]" = OrderedDict()


def _dataframe_cache_key(file_path: str) -> tuple | None:
    try:
        stat = os.stat(file_path)
    except OSError:
        return None
    return (str(Path(file_path).resolve()), stat.st_mtime_ns, stat.st_size)


def _dataframe_cache_get(file_path: str) -> pd.DataFrame | None:
    key = _dataframe_cache_key(file_path)
    if key is None:
        return None
    df = _dataframe_cache.get(key)
    if df is not None:
        _dataframe_cache.move_to_end(key)
    return df


def _dataframe_cache_put(file_path: str, df: pd.DataFrame) -> None:
    key = _dataframe_cache_key(file_path)
    if key is None:
        return
    _dataframe_cache[key] = df
    _dataframe_cache.move_to_end(key)
    while len(_dataframe_cache) > _DATAFRAME_CACHE_MAX:
        _dataframe_cache.popitem(last=False)


def dataframe_cache_clear() -> None:
    """Test/diagnostic helper: empty the DataFrame cache."""
    _dataframe_cache.clear()


class DatasetService:
    """Dataset service"""

    @staticmethod
    def _safe_filename(file_name: str) -> str:
        """Sanitize an uploaded filename for safe filesystem storage."""
        # Strip any directory components the browser may have provided.
        base = Path(file_name).name
        sanitized = _SAFE_FILENAME_RE.sub("_", base).strip("._")
        return sanitized or "upload"

    @staticmethod
    def _split_extension(file_name: str) -> tuple[str, str]:
        """Return (stem, extension) with the extension lowercased.

        Returns an empty extension when the file has none, so callers can
        reject it explicitly instead of silently accepting anything.
        """
        path = Path(file_name)
        return path.stem, path.suffix.lower().lstrip(".")

    @staticmethod
    def save_upload(file_name: str, file_contents: bytes) -> tuple[str, str]:
        """Save an upload to disk and return (stored_filename, absolute_path).

        A short UUID prefix is added to avoid collisions between repeated
        uploads of the same filename.
        """
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = DatasetService._safe_filename(file_name)
        stored_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
        file_path = upload_dir / stored_name
        with open(file_path, "wb") as f:
            f.write(file_contents)
        return stored_name, str(file_path)

    @staticmethod
    def validate_file(file_name: str, file_size: int) -> None:
        """Validate upload file extension and size"""
        _, extension = DatasetService._split_extension(file_name)
        if not extension:
            raise ValueError("File must have an extension")
        if extension not in settings.ALLOWED_UPLOAD_FORMATS:
            raise ValueError(
                f"Unsupported file type '{extension}'. "
                f"Allowed: {', '.join(settings.ALLOWED_UPLOAD_FORMATS)}"
            )
        if file_size <= 0:
            raise ValueError("Uploaded file is empty")
        if file_size > settings.MAX_FILE_SIZE_BYTES:
            raise ValueError("File exceeds maximum allowed size")

    @staticmethod
    def load_dataframe(file_path: str, use_cache: bool = False) -> pd.DataFrame:
        """Load a file into a pandas DataFrame.

        Raises ``ValueError`` with an operator-friendly message when the
        file cannot be parsed, instead of leaking raw pandas exceptions.
        """
        _, extension = DatasetService._split_extension(file_path)

        if use_cache:
            cached = _dataframe_cache_get(file_path)
            if cached is not None:
                return cached

        try:
            if extension == 'csv':
                df = pd.read_csv(file_path)
            elif extension == 'xlsx':
                df = pd.read_excel(file_path)
            elif extension == 'parquet':
                df = pd.read_parquet(file_path)
            else:
                raise ValueError(f"Unsupported file type '{extension}'")
        except pd.errors.EmptyDataError as exc:
            # Subclasses ValueError, so handle before the pass-through below.
            logger.warning("Empty dataset file %s", file_path)
            raise ValueError(
                "The uploaded file contains no data. It appears to be empty."
            ) from exc
        except ValueError:
            # Our own messages (e.g. unsupported type) pass through as-is.
            raise
        except Exception as exc:
            logger.warning("Failed to parse dataset file %s: %s", file_path, exc)
            friendly = {
                "csv": "Could not parse the CSV file. It may be malformed.",
                "xlsx": "Could not parse the Excel file. It may be corrupt or password-protected.",
                "parquet": "Could not parse the Parquet file. It may be corrupt.",
            }.get(extension, "Could not parse the uploaded file.")
            raise ValueError(friendly) from exc

        if use_cache:
            _dataframe_cache_put(file_path, df)
        return df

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
            user_id=coerce_uuid(user_id),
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
        """Get a dataset by ID (None for malformed IDs)."""
        try:
            dataset_uuid = coerce_uuid(dataset_id)
        except ValueError:
            return None
        return db.query(Dataset).filter(Dataset.id == dataset_uuid).first()

    @staticmethod
    def list_datasets(
        db: Session, user_id: str, limit: int = 100, offset: int = 0
    ) -> list[Dataset]:
        """List datasets for a user (paginated, newest first)."""
        try:
            user_uuid = coerce_uuid(user_id)
        except ValueError:
            return []
        return (
            db.query(Dataset)
            .filter(Dataset.user_id == user_uuid)
            .order_by(Dataset.uploaded_at.desc())
            .offset(max(offset, 0))
            .limit(min(max(limit, 1), 200))
            .all()
        )

    @staticmethod
    def get_profile(db: Session, dataset_id: str) -> DatasetProfile | None:
        """Get dataset profile (None for malformed IDs)."""
        try:
            dataset_uuid = coerce_uuid(dataset_id)
        except ValueError:
            return None
        return (
            db.query(DatasetProfile)
            .filter(DatasetProfile.dataset_id == dataset_uuid)
            .first()
        )

    @staticmethod
    def delete_dataset(db: Session, dataset_id: str, user_id: str) -> bool:
        """Delete a dataset and its profile. Returns False if not found / not owned."""
        dataset = DatasetService.get_dataset(db, dataset_id)
        if not dataset or str(dataset.user_id) != str(user_id):
            return False

        # Best-effort cleanup of the underlying file.
        try:
            file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
            if file_path.exists():
                file_path.unlink()
        except OSError:
            # Storage cleanup failures shouldn't block DB deletion.
            pass

        db.delete(dataset)
        db.commit()
        return True
