from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException, Query, status

from schemas.appointment_schema import AppointmentCreate, AppointmentRecord
from schemas.booking_schema import BookingResponse, SlotAvailabilityResponse
from services.booking_service import BookingService


router = APIRouter(prefix="/bookings", tags=["Bookings"])


def get_booking_service() -> BookingService:
    """FastAPI dependency for the booking business service."""
    return BookingService()


@router.post(
    "",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Book a dental appointment",
)
def create_booking(
    appointment: AppointmentCreate,
    booking_service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    result = booking_service.book_appointment(appointment)
    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=result.message,
        )
    return result


@router.get(
    "",
    response_model=list[AppointmentRecord],
    summary="List all appointments",
)
def list_bookings(
    booking_service: BookingService = Depends(get_booking_service),
) -> list[AppointmentRecord]:
    return booking_service.list_appointments()


@router.get(
    "/availability",
    response_model=SlotAvailabilityResponse,
    summary="Check appointment slot availability",
)
def check_availability(
    appointment_date: date = Query(..., description="Appointment date in YYYY-MM-DD format"),
    appointment_time: time = Query(..., description="Appointment time in HH:MM format"),
    doctor_name: str | None = Query(None, description="Doctor name. Defaults to configured doctor."),
    booking_service: BookingService = Depends(get_booking_service),
) -> SlotAvailabilityResponse:
    return booking_service.check_slot_availability(
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        doctor_name=doctor_name,
    )

