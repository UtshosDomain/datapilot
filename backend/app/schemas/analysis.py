"""Analysis request and response schemas"""
from typing import Optional
from pydantic import BaseModel


class CreateAnalysisRequest(BaseModel):
    dataset_id: str
    question: str


class AnalysisResponse(BaseModel):
    id: str
    dataset_id: str
    question: str
    status: str
    sql_query: Optional[str] = None
    result_json: Optional[dict] = None
    chart_json: Optional[dict] = None
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        orm_mode = True
