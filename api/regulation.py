from fastapi import APIRouter
from models.models import RegulationMatchRequest, RegulationSearchRequest
from core.regulation_matcher import regulation_matcher


router = APIRouter(prefix="/api/v1/regulation", tags=["regulation"])


@router.post("/match")
async def match_regulations(request: RegulationMatchRequest):
    matched = await regulation_matcher.match(answers=request.answers)
    return {"matched_regulations": matched}


@router.post("/search")
async def search_regulations(request: RegulationSearchRequest):
    results = await regulation_matcher.search(
        query=request.query,
        filters=request.filters
    )
    return {"results": results}
