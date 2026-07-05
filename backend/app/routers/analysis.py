import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, Analysis, RiskFinding, DocumentStatus, RiskSeverity, User
from app.schemas import AnalysisOut
from app.dependencies import get_current_user
from app.services.analysis_service import analyze_document
from app.services import semantic_search_service
from app.routers.documents import _get_owned_document

router = APIRouter(prefix="/analysis", tags=["AI Analysis"])


@router.post("/{document_id}/run", response_model=AnalysisOut)
def run_analysis(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = _get_owned_document(document_id, db, current_user)

    if not doc.raw_text or not doc.raw_text.strip():
        raise HTTPException(status_code=422, detail="Document has no extractable text to analyze")

    doc.status = DocumentStatus.PROCESSING
    db.commit()

    try:
        result = analyze_document(doc.raw_text)
    except Exception as e:
        doc.status = DocumentStatus.FAILED
        db.commit()
        raise HTTPException(status_code=500, detail=f"AI analysis failed: {e}")

    # Upsert analysis record
    analysis = db.query(Analysis).filter(Analysis.document_id == document_id).first()
    if analysis is None:
        analysis = Analysis(document_id=document_id)
        db.add(analysis)
    else:
        db.query(RiskFinding).filter(RiskFinding.analysis_id == analysis.id).delete()

    analysis.contract_type = result["contract_type"]
    analysis.parties_involved = json.dumps(result["parties_involved"])
    analysis.effective_date = result["effective_date"]
    analysis.expiry_date = result["expiry_date"]
    analysis.payment_terms = result["payment_terms"]
    analysis.renewal_clause = result["renewal_clause"]
    analysis.confidentiality_clause = result["confidentiality_clause"]
    analysis.termination_clause = result["termination_clause"]
    analysis.responsibilities = result["responsibilities"]
    analysis.executive_summary = result["executive_summary"]
    analysis.key_obligations = json.dumps(result["key_obligations"])
    analysis.important_dates = json.dumps(result["important_dates"])
    analysis.important_clauses = json.dumps(result["important_clauses"])
    analysis.recommended_actions = json.dumps(result["recommended_actions"])
    analysis.risk_score = result["risk_score"]

    doc.status = DocumentStatus.ANALYZED
    db.commit()
    db.refresh(analysis)

    for finding in result["risk_findings"]:
        db.add(RiskFinding(
            analysis_id=analysis.id,
            category=finding.get("category", "General"),
            description=finding.get("description", ""),
            explanation=finding.get("explanation", ""),
            severity=_safe_severity(finding.get("severity")),
            confidence_score=float(finding.get("confidence_score", 0.5)),
        ))
    db.commit()
    db.refresh(analysis)

    # Index for semantic search (non-fatal if it fails)
    try:
        semantic_search_service.index_document(document_id, doc.filename, doc.raw_text)
    except Exception:
        pass

    return _to_analysis_out(analysis)


@router.get("/{document_id}", response_model=AnalysisOut)
def get_analysis(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _get_owned_document(document_id, db, current_user)
    analysis = db.query(Analysis).filter(Analysis.document_id == document_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this document. Run analysis first.")
    return _to_analysis_out(analysis)


def _safe_severity(value: str) -> RiskSeverity:
    try:
        return RiskSeverity(value.lower())
    except (ValueError, AttributeError):
        return RiskSeverity.MEDIUM


def _to_analysis_out(analysis: Analysis) -> AnalysisOut:
    return AnalysisOut(
        document_id=analysis.document_id,
        contract_type=analysis.contract_type,
        parties_involved=json.loads(analysis.parties_involved or "[]"),
        effective_date=analysis.effective_date,
        expiry_date=analysis.expiry_date,
        payment_terms=analysis.payment_terms,
        renewal_clause=analysis.renewal_clause,
        confidentiality_clause=analysis.confidentiality_clause,
        termination_clause=analysis.termination_clause,
        responsibilities=analysis.responsibilities,
        executive_summary=analysis.executive_summary,
        key_obligations=json.loads(analysis.key_obligations or "[]"),
        important_dates=json.loads(analysis.important_dates or "[]"),
        important_clauses=json.loads(analysis.important_clauses or "[]"),
        recommended_actions=json.loads(analysis.recommended_actions or "[]"),
        risk_score=analysis.risk_score,
        risk_findings=analysis.risk_findings,
    )
