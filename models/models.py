from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ReportType(str, Enum):
    INTERNAL = "internal"
    BRAND = "brand"
    GOVERNMENT = "government"
    CUSTOMER = "customer"


class QuestionType(str, Enum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    TEXT = "text"
    NUMBER = "number"


class ChatRequest(BaseModel):
    tenant_id: str
    user_id: str
    session_id: Optional[str] = None
    message: str
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]] = []
    actions: List[Dict[str, Any]] = []


class QuestionnaireStartRequest(BaseModel):
    tenant_id: str
    user_id: str
    company_name: str
    industry: str
    employee_count: int


class QuestionnaireAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    answer: Any


class QuestionnaireCompleteRequest(BaseModel):
    session_id: str


class RegulationMatchRequest(BaseModel):
    answers: List[Dict[str, Any]]


class RegulationSearchRequest(BaseModel):
    query: str
    filters: Optional[Dict[str, Any]] = None


class ReportGenerateRequest(BaseModel):
    tenant_id: str
    report_type: ReportType
    period: Dict[str, str]
    tasks: List[Dict[str, Any]] = []


class EmbedRegulationRequest(BaseModel):
    regulations: List[Dict[str, Any]]


class EmbedKnowledgeRequest(BaseModel):
    knowledge_items: List[Dict[str, Any]]


class Regulation(BaseModel):
    id: str
    title: str
    category: str
    content: str
    law_type: Optional[str] = None
    region: Optional[str] = None


class ComplianceProfile(BaseModel):
    regulation_id: str
    title: str
    matched_rules: List[str] = []
