from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import RAGServiceDep
from app.schemas.profile import (
    SkillGapRequest,
    SkillGapResponse,
)
from app.services.skill_gap_service import calculate_skill_gap


router = APIRouter(
    prefix="/api/v1/profile",
    tags=["Student Profile"],
)


@router.post(
    "/skill-gap",
    response_model=SkillGapResponse,
    summary="Compare declared student skills with ESCO requirements",
)
async def skill_gap(
    request: SkillGapRequest,
    rag_service: RAGServiceDep,
):

    occupation = rag_service.get_occupation_document(
        request.occupation_uri
    )

    if occupation is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ESCO occupation not found.",
        )

    return calculate_skill_gap(
        occupation,
        request.skills,
    )
