"""Report request and response schemas"""
from typing import Optional
from pydantic import BaseModel


class CreateReportRequest(BaseModel):
    analysis_id: str
    title: str
    description: Optional[str] = None


class ReportResponse(BaseModel):
    id: str
    analysis_id: str
    title: str
    description: Optional[str] = None
    html_content: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        orm_mode = True
