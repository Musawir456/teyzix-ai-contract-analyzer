import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, Float, Text, ForeignKey, Enum, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    file_type = Column(String(10), nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED)
    raw_text = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="documents")
    analysis = relationship("Analysis", back_populates="document", uselist=False,
                             cascade="all, delete-orphan")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, unique=True)

    contract_type = Column(String(150), nullable=True)
    parties_involved = Column(Text, nullable=True)       # JSON string list
    effective_date = Column(String(50), nullable=True)
    expiry_date = Column(String(50), nullable=True)
    payment_terms = Column(Text, nullable=True)
    renewal_clause = Column(Text, nullable=True)
    confidentiality_clause = Column(Text, nullable=True)
    termination_clause = Column(Text, nullable=True)
    responsibilities = Column(Text, nullable=True)

    executive_summary = Column(Text, nullable=True)
    key_obligations = Column(Text, nullable=True)          # JSON string list
    important_dates = Column(Text, nullable=True)          # JSON string list
    important_clauses = Column(Text, nullable=True)        # JSON string list
    recommended_actions = Column(Text, nullable=True)      # JSON string list

    risk_score = Column(Float, default=0.0)  # 0-100 overall risk score
    processed_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="analysis")
    risk_findings = relationship("RiskFinding", back_populates="analysis",
                                  cascade="all, delete-orphan")


class RiskSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RiskFinding(Base):
    __tablename__ = "risk_findings"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False)

    category = Column(String(100), nullable=False)   # e.g. "Missing Clause", "High-Risk Condition"
    description = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    severity = Column(Enum(RiskSeverity), default=RiskSeverity.MEDIUM)
    confidence_score = Column(Float, default=0.0)     # 0-1

    analysis = relationship("Analysis", back_populates="risk_findings")
