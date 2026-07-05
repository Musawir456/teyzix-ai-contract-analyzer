from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, ConfigDict


# ---------- Auth ----------
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Documents ----------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    file_type: str
    status: str
    uploaded_at: datetime


# ---------- Risk findings ----------
class RiskFindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    category: str
    description: str
    explanation: Optional[str] = None
    severity: str
    confidence_score: float


# ---------- Analysis ----------
class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    document_id: int
    contract_type: Optional[str] = None
    parties_involved: Optional[List[str]] = None
    effective_date: Optional[str] = None
    expiry_date: Optional[str] = None
    payment_terms: Optional[str] = None
    renewal_clause: Optional[str] = None
    confidentiality_clause: Optional[str] = None
    termination_clause: Optional[str] = None
    responsibilities: Optional[str] = None

    executive_summary: Optional[str] = None
    key_obligations: Optional[List[str]] = None
    important_dates: Optional[List[str]] = None
    important_clauses: Optional[List[str]] = None
    recommended_actions: Optional[List[str]] = None

    risk_score: float
    risk_findings: List[RiskFindingOut] = []


class SemanticSearchQuery(BaseModel):
    query: str
    document_id: Optional[int] = None  # None = search across all of the user's documents
    top_k: int = 5


class SemanticSearchResult(BaseModel):
    document_id: int
    filename: str
    snippet: str
    relevance_score: float


# ---------- Dashboard ----------
class DashboardStats(BaseModel):
    total_documents: int
    average_risk_score: float
    high_risk_documents: int
    frequently_detected_risks: List[dict]
    recent_activity: List[dict]
