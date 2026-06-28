from fastapi import APIRouter, Depends

from schemas.receptionist_schema import ReceptionistRequest, ReceptionistResponse
from services.receptionist_service import ReceptionistService


router = APIRouter(prefix="/receptionist", tags=["AI Receptionist"])


def get_receptionist_service() -> ReceptionistService:
    """FastAPI dependency for the AI receptionist workflow."""
    return ReceptionistService()


@router.post(
    "/message",
    response_model=ReceptionistResponse,
    summary="Process a patient message with the AI receptionist",
)
def handle_patient_message(
    request: ReceptionistRequest,
    receptionist_service: ReceptionistService = Depends(get_receptionist_service),
) -> ReceptionistResponse:
    return receptionist_service.handle_patient_message(request.message)
