"""Pydantic request and response schemas for CampusMind AI API."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


CategoryType = Literal[
    "Examination",
    "Attendance",
    "Fees",
    "Scholarship",
    "Placement",
    "Hostel",
    "General enquiry",
]

LanguagePreference = Literal["auto", "en", "ta"]
TicketStatus = Literal["Open", "In Progress", "Resolved", "Closed"]


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1500, description="Student question in English or Tamil")
    language: LanguagePreference = Field(default="auto", description="Preferred response language")


class SourceReference(BaseModel):
    document_name: str
    category: str
    page_number: int
    relevance_score: float
    excerpt: str


class PipelineTrace(BaseModel):
    detected_language: str
    response_language: str
    routed_category: str
    category_confidence: float
    used_fallback_search: bool
    vector_candidates: int
    bm25_candidates: int
    reranked_count: int
    llm_provider: str
    top_score: float


class ChatResponse(BaseModel):
    answer: str
    found: bool
    suggest_ticket: bool
    category: str
    language: str
    sources: List[SourceReference] = Field(default_factory=list)
    trace: PipelineTrace
    disclaimer: str


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    category: str
    pages_extracted: int
    chunks_indexed: int
    storage_backend: str
    s3_key: Optional[str] = None
    uploaded_at: str
    message: str


class DocumentRecord(BaseModel):
    doc_id: str
    filename: str
    category: str
    pages_extracted: int
    chunks_indexed: int
    file_size_bytes: int
    storage_backend: str
    s3_key: Optional[str] = None
    uploaded_at: str


class TicketCreateRequest(BaseModel):
    student_name: str = Field(..., min_length=2, max_length=100, description="Student name (use demo name)")
    student_email: str = Field(..., min_length=5, max_length=150, description="Contact email (use demo email)")
    department: str = Field(default="B.Tech AI & DS", min_length=2, max_length=100)
    category: CategoryType = Field(default="General enquiry")
    language: Literal["en", "ta"] = Field(default="en")
    question: str = Field(..., min_length=5, max_length=2000, description="Unresolved student question")
    chatbot_note: Optional[str] = Field(default=None, max_length=1000)


class TicketUpdateRequest(BaseModel):
    status: TicketStatus
    admin_response: Optional[str] = Field(default=None, max_length=2000)


class TicketResponse(BaseModel):
    ticket_id: str
    student_name: str
    student_email: str
    department: str
    category: str
    language: str
    question: str
    chatbot_note: Optional[str] = None
    status: str
    admin_response: Optional[str] = None
    created_at: str
    updated_at: str


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=200)


class AdminLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    expires_at: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database_ok: bool
    documents_indexed: int
    chunks_indexed: int
    open_tickets: int
    embedding_model: str
    llm_provider: str
    s3_enabled: bool
    timestamp: str
