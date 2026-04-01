from fastapi import APIRouter
from models.models import (
    QuestionnaireStartRequest,
    QuestionnaireAnswerRequest,
    QuestionnaireCompleteRequest
)
from core.questionnaire_engine import questionnaire_engine


router = APIRouter(prefix="/api/v1/questionnaire", tags=["questionnaire"])


@router.post("/start")
async def start_questionnaire(request: QuestionnaireStartRequest):
    result = await questionnaire_engine.start(
        tenant_id=request.tenant_id,
        user_id=request.user_id,
        company_name=request.company_name,
        industry=request.industry,
        employee_count=request.employee_count
    )
    return result


@router.post("/answer")
async def answer_question(request: QuestionnaireAnswerRequest):
    result = await questionnaire_engine.answer(
        session_id=request.session_id,
        question_id=request.question_id,
        answer=request.answer
    )
    return result


@router.post("/complete")
async def complete_questionnaire(request: QuestionnaireCompleteRequest):
    result = await questionnaire_engine.complete(session_id=request.session_id)
    return result
