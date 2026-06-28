from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field

from schemas.appointment_schema import AppointmentCreate


AIIntent = Literal["book_appointment", "ask_question", "unknown"]


class AppointmentExtraction(BaseModel):
    """Structured output expected from Gemini after reading a patient message."""

    intent: AIIntent = "unknown"
    patient_name: str | None = None
    mobile_number: str | None = None
    appointment_date: date | None = None
    appointment_time: time | None = None
    doctor_name: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    assistant_reply: str

    def to_appointment_create(self) -> AppointmentCreate:
        """Convert complete extraction data into a booking request."""
        missing = [
            field_name
            for field_name in (
                "patient_name",
                "mobile_number",
                "appointment_date",
                "appointment_time",
                "doctor_name",
            )
            if getattr(self, field_name) is None
        ]
        if missing:
            raise ValueError(f"Cannot create appointment. Missing fields: {', '.join(missing)}")

        return AppointmentCreate(
            patient_name=self.patient_name,
            mobile_number=self.mobile_number,
            appointment_date=self.appointment_date,
            appointment_time=self.appointment_time,
            doctor_name=self.doctor_name,
        )

