"""Dataset request and response schemas"""
from typing import Optional
from pydantic import BaseModel, Field


class DatasetResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    file_name: str
    file_format: str
    row_count: int
    column_count: int
    uploaded_at: str

    class Config:
        orm_mode = True


class DatasetProfileResponse(BaseModel):
    dataset_id: str
    profile_json: dict

    class Config:
        orm_mode = True


class DatasetListResponse(BaseModel):
    datasets: list[DatasetResponse]
