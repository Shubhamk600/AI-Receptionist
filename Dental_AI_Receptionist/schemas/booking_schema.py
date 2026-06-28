from pydantic import BaseModel

from schemas.appointment_schema import AppointmentRecord


class BookingResponse(BaseModel):
    """Standard response returned by the booking service."""

    success: bool
    message: str
    appointment: AppointmentRecord | None = None


class SlotAvailabilityResponse(BaseModel):
    """Represents whether a requested appointment slot can be booked."""

    available: bool
    message: str

