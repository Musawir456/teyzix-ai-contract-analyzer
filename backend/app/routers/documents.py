import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, DocumentStatus, User
from app.schemas import DocumentOut
from app.config import settings
from app.dependencies import get_current_user
from app.utils.file_validation import validate_upload
from app.services import document_parser

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentOut, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ext = validate_upload(file)

    # Store with a UUID-based name to avoid collisions/path traversal issues
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = settings.UPLOAD_DIR / stored_name
    with open(stored_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    document = Document(
        owner_id=current_user.id,
        filename=file.filename,
        stored_path=str(stored_path),
        file_type=ext,
        status=DocumentStatus.UPLOADED,
    )

    try:
        document.raw_text = document_parser.extract_text(str(stored_path), ext)
    except ValueError as e:
        document.status = DocumentStatus.FAILED
        db.add(document)
        db.commit()
        db.refresh(document)
        raise HTTPException(status_code=422, detail=str(e))

    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Document).filter(Document.owner_id == current_user.id).order_by(Document.uploaded_at.desc()).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = _get_owned_document(document_id, db, current_user)
    return doc


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = _get_owned_document(document_id, db, current_user)

    from app.services import semantic_search_service
    semantic_search_service.delete_document_index(document_id)

    Path(doc.stored_path).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()


def _get_owned_document(document_id: int, db: Session, current_user: User) -> Document:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.owner_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this document")
    return doc
