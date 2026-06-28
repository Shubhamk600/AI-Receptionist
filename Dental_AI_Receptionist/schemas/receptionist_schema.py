from typing import Literal

from pydantic import BaseModel

from schemas.ai_schema import AppointmentExtraction
from schemas.appointment_schema import AppointmentRecord


ReceptionistStatus = Literal["booked", "needs_more_info", "not_booking", "failed"]


class ReceptionistRequest(BaseModel):
    """Incoming message for the AI receptionist workflow."""

    message: str


class ReceptionistResponse(BaseModel):
    """Final response returned by the AI receptionist workflow."""

    status: ReceptionistStatus
    message: str
    extraction: AppointmentExtraction | None = None
    appointment: AppointmentRecord | None = None
    sms_sent: bool = False
    sms_message: str | None = None
    sms_sid: str | None = None
    whatsapp_sent: bool = False
    whatsapp_message: str | None = None
