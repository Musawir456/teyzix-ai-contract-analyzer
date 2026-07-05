from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Document, Analysis, DocumentStatus
from app.schemas import UserOut
from app.dependencies import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}/toggle-active", response_model=UserOut)
def toggle_user_active(user_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/stats")
def system_stats(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    total_users = db.query(User).count()
    total_documents = db.query(Document).count()
    total_analyses = db.query(Analysis).count()
    failed_documents = db.query(Document).filter(Document.status == DocumentStatus.FAILED).count()
    avg_risk = db.query(Analysis).all()
    avg_risk_score = round(sum(a.risk_score for a in avg_risk) / len(avg_risk), 1) if avg_risk else 0.0

    return {
        "total_users": total_users,
        "total_documents": total_documents,
        "total_analyses_completed": total_analyses,
        "failed_documents": failed_documents,
        "average_risk_score_platform_wide": avg_risk_score,
    }


@router.get("/documents")
def list_all_documents(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    docs = db.query(Document).order_by(Document.uploaded_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "owner_id": d.owner_id,
            "status": d.status.value,
            "uploaded_at": d.uploaded_at.isoformat(),
        }
        for d in docs
    ]
