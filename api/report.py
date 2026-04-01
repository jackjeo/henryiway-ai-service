from fastapi import APIRouter
from models.models import ReportGenerateRequest
from core.report_generator import report_generator


router = APIRouter(prefix="/api/v1/report", tags=["report"])


@router.post("/generate")
async def generate_report(request: ReportGenerateRequest):
    result = await report_generator.generate(
        tenant_id=request.tenant_id,
        report_type=request.report_type,
        period=request.period,
        tasks=request.tasks
    )
    return result
