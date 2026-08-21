"""Report API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.schemas.report import CreateReportRequest, ReportResponse
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(
    request: CreateReportRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new report from an analysis"""
    try:
        report = ReportService.create_report(
            db=db,
            user_id=user_id,
            analysis_id=request.analysis_id,
            title=request.title,
            description=request.description,
        )
        return ReportResponse(
            id=str(report.id),
            analysis_id=str(report.analysis_id),
            title=report.title,
            description=report.description,
            html_content=report.html_content,
            created_at=report.created_at.isoformat(),
            updated_at=report.updated_at.isoformat() if report.updated_at else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=list[ReportResponse])
def list_reports(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all reports for the current user (paginated, newest first)."""
    reports = ReportService.list_reports(db, user_id, limit=limit, offset=offset)
    return [
        ReportResponse(
            id=str(report.id),
            analysis_id=str(report.analysis_id),
            title=report.title,
            description=report.description,
            html_content=report.html_content[:200] if report.html_content else None,
            created_at=report.created_at.isoformat(),
            updated_at=report.updated_at.isoformat() if report.updated_at else None,
        )
        for report in reports
    ]


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific report by ID"""
    report = ReportService.get_report(db, report_id)
    if not report or str(report.user_id) != str(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    return ReportResponse(
        id=str(report.id),
        analysis_id=str(report.analysis_id),
        title=report.title,
        description=report.description,
        html_content=report.html_content,
        created_at=report.created_at.isoformat(),
        updated_at=report.updated_at.isoformat() if report.updated_at else None,
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a report"""
    success = ReportService.delete_report(db, report_id, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return None


@router.get("/{report_id}/html")
def get_report_html(
    report_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get report as HTML"""
    report = ReportService.get_report(db, report_id)
    if not report or str(report.user_id) != str(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    return {
        "html": report.html_content,
        "title": report.title,
    }


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the report as a PDF file.

    If a PDF was generated at create time, return it. Otherwise, attempt to
    generate one on the fly from the stored HTML.
    """
    report = ReportService.get_report(db, report_id)
    if not report or str(report.user_id) != str(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    pdf_bytes = report.pdf_content
    if pdf_bytes is None and report.html_content:
        pdf_bytes = ReportService.generate_pdf_from_html(report.html_content)
        if pdf_bytes:
            ReportService.store_pdf(db, report_id, user_id, pdf_bytes)

    if pdf_bytes is None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="PDF generation is not available on this server",
        )

    safe_title = "".join(c for c in report.title if c.isalnum() or c in (" ", "_", "-")).strip() or "report"
    filename = f"{safe_title[:80]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
