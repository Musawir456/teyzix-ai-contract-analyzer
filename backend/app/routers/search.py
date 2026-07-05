from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Document
from app.schemas import SemanticSearchQuery, SemanticSearchResult
from app.dependencies import get_current_user
from app.services import semantic_search_service

router = APIRouter(prefix="/search", tags=["Semantic Search"])


@router.post("", response_model=list[SemanticSearchResult])
def semantic_search(
    payload: SemanticSearchQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Restrict search to documents the user owns (or all, if admin + no doc filter)
    owned_ids = {d.id for d in db.query(Document.id).filter(Document.owner_id == current_user.id).all()}

    try:
        raw_results = semantic_search_service.search(
            query=payload.query,
            document_id=payload.document_id,
            top_k=payload.top_k * 3,  # over-fetch, then filter by ownership below
        )
    except Exception as e:
        # The embedding model is downloaded on first use - if the environment has
        # no internet access at that moment, surface a clear, actionable error
        # instead of a raw 500.
        raise HTTPException(
            status_code=503,
            detail=(
                "Semantic search is temporarily unavailable (embedding model could "
                "not be loaded). Ensure the server has internet access on first run "
                f"to download the embedding model. Details: {e}"
            ),
        )

    filtered = [r for r in raw_results if r["document_id"] in owned_ids or current_user.role.value == "admin"]
    return filtered[: payload.top_k]
