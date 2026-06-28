from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field, field_validator


AppointmentStatus = Literal["booked", "cancelled"]


class AppointmentCreate(BaseModel):
    """Validated appointment data accepted by the booking workflow."""

    patient_name: str = Field(..., min_length=2, max_length=80)
    mobile_number: str = Field(..., min_length=7, max_length=20)
    appointment_date: date
    appointment_time: time
    doctor_name: str = Field(..., min_length=2, max_length=80)

    @field_validator("patient_name", "doctor_name")
    @classmethod
    def normalize_names(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Name cannot be empty")
        return cleaned

    @field_validator("mobile_number")
    @classmethod
    def normalize_mobile_number(cls, value: str) -> str:
        cleaned = value.strip().replace(" ", "")
        allowed_chars = set("+0123456789")
        if any(char not in allowed_chars for char in cleaned):
            raise ValueError("Mobile number can contain only digits and an optional +")
        if cleaned.count("+") > 1 or ("+" in cleaned and not cleaned.startswith("+")):
            raise ValueError("+ is allowed only at the beginning of the mobile number")
        return cleaned


class AppointmentRecord(AppointmentCreate):
    """Appointment row returned from the Excel workbook."""

    appointment_id: int
    status: AppointmentStatus = "booked"

