from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.dependencies import get_current_user
from app.routers.documents import _get_owned_document
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{document_id}/pdf")
def download_pdf_report(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = _get_owned_document(document_id, db, current_user)
    analysis = _get_analysis_or_404(document_id, db)
    path = report_service.generate_pdf_report(doc.filename, analysis)
    return FileResponse(path, filename=f"Risk_Report_{doc.filename}.pdf", media_type="application/pdf")


@router.get("/{document_id}/docx")
def download_docx_report(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = _get_owned_document(document_id, db, current_user)
    analysis = _get_analysis_or_404(document_id, db)
    path = report_service.generate_docx_report(doc.filename, analysis)
    return FileResponse(
        path, filename=f"Risk_Report_{doc.filename}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


def _get_analysis_or_404(document_id: int, db: Session) -> Analysis:
    analysis = db.query(Analysis).filter(Analysis.document_id == document_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found. Run analysis first.")
    return analysis
