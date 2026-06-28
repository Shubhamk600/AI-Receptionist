from __future__ import annotations

from datetime import date, datetime, time

from config import get_settings
from modules.logger import logger
from schemas.appointment_schema import AppointmentCreate, AppointmentRecord
from schemas.booking_schema import BookingResponse, SlotAvailabilityResponse
from services.excel_service import DuplicateAppointmentError, ExcelAppointmentService


class BookingService:
    """Business layer for appointment booking decisions."""

    def __init__(self, excel_service: ExcelAppointmentService | None = None) -> None:
        self.settings = get_settings()
        self.excel_service = excel_service or ExcelAppointmentService()

    def check_slot_availability(
        self,
        appointment_date: date,
        appointment_time: time,
        doctor_name: str | None = None,
    ) -> SlotAvailabilityResponse:
        """Check whether a doctor is available for a specific date and time."""
        doctor = doctor_name or self.settings.doctor_name

        if self._is_past_slot(appointment_date, appointment_time):
            return SlotAvailabilityResponse(
                available=False,
                message="This appointment slot is in the past. Please choose a future slot.",
            )

        is_booked = self.excel_service.is_slot_booked(
            doctor_name=doctor,
            appointment_date=appointment_date.isoformat(),
            appointment_time=appointment_time.strftime("%H:%M"),
        )

        if is_booked:
            return SlotAvailabilityResponse(
                available=False,
                message=f"{doctor} is already booked for this slot.",
            )

        return SlotAvailabilityResponse(
            available=True,
            message=f"{doctor} is available for this slot.",
        )

    def book_appointment(self, appointment: AppointmentCreate) -> BookingResponse:
        """Book an appointment and return a clean response for API or AI callers."""
        availability = self.check_slot_availability(
            appointment_date=appointment.appointment_date,
            appointment_time=appointment.appointment_time,
            doctor_name=appointment.doctor_name,
        )
        if not availability.available:
            logger.info(f"Booking rejected for {appointment.patient_name}: {availability.message}")
            return BookingResponse(success=False, message=availability.message)

        try:
            record = self.excel_service.book_appointment(appointment)
        except DuplicateAppointmentError as exc:
            logger.warning(f"Duplicate booking attempt: {exc}")
            return BookingResponse(success=False, message="This slot is already booked.")
        except Exception as exc:
            logger.exception(f"Unexpected booking failure: {exc}")
            return BookingResponse(
                success=False,
                message="Sorry, we could not complete the booking. Please try again.",
            )

        return BookingResponse(
            success=True,
            message=self.build_patient_confirmation(record),
            appointment=record,
        )

    def list_appointments(self) -> list[AppointmentRecord]:
        """Return all appointments currently stored in Excel."""
        return self.excel_service.list_appointments()

    def build_patient_confirmation(self, appointment: AppointmentRecord) -> str:
        """Create confirmation text for voice, SMS, and API responses."""
        formatted_date = appointment.appointment_date.strftime("%d %B %Y")
        formatted_time = appointment.appointment_time.strftime("%I:%M %p")

        return (
            f"Your appointment at {self.settings.clinic_name} is confirmed with "
            f"{appointment.doctor_name} on {formatted_date} at {formatted_time}. "
            f"Thank you, {appointment.patient_name}."
        )

    @staticmethod
    def _is_past_slot(appointment_date: date, appointment_time: time) -> bool:
        appointment_datetime = datetime.combine(appointment_date, appointment_time)
        return appointment_datetime < datetime.now()
