from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, Analysis, RiskFinding, User
from app.schemas import DashboardStats
from app.dependencies import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardStats)
def get_dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    documents = db.query(Document).filter(Document.owner_id == current_user.id).all()
    doc_ids = [d.id for d in documents]

    analyses = db.query(Analysis).filter(Analysis.document_id.in_(doc_ids)).all() if doc_ids else []

    total_documents = len(documents)
    average_risk_score = round(sum(a.risk_score for a in analyses) / len(analyses), 1) if analyses else 0.0
    high_risk_documents = sum(1 for a in analyses if a.risk_score >= 70)

    analysis_ids = [a.id for a in analyses]
    findings = db.query(RiskFinding).filter(RiskFinding.analysis_id.in_(analysis_ids)).all() if analysis_ids else []
    risk_counter = Counter(f.category for f in findings)
    frequently_detected_risks = [
        {"category": cat, "count": count} for cat, count in risk_counter.most_common(10)
    ]

    recent_activity = [
        {
            "document_id": d.id,
            "filename": d.filename,
            "status": d.status.value,
            "uploaded_at": d.uploaded_at.isoformat(),
        }
        for d in sorted(documents, key=lambda x: x.uploaded_at, reverse=True)[:10]
    ]

    return DashboardStats(
        total_documents=total_documents,
        average_risk_score=average_risk_score,
        high_risk_documents=high_risk_documents,
        frequently_detected_risks=frequently_detected_risks,
        recent_activity=recent_activity,
    )
