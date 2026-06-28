from __future__ import annotations

from ai.gemini_service import GeminiService, GeminiServiceError
from modules.logger import logger
from schemas.receptionist_schema import ReceptionistResponse
from services.booking_service import BookingService
from services.sms_service import SMSService
from services.whatsapp_service import WhatsAppService


class ReceptionistService:
    """Coordinates AI understanding and appointment booking."""

    def __init__(
        self,
        gemini_service: GeminiService | None = None,
        booking_service: BookingService | None = None,
        sms_service: SMSService | None = None,
        whatsapp_service: WhatsAppService | None = None,
    ) -> None:
        self.gemini_service = gemini_service or GeminiService()
        self.booking_service = booking_service or BookingService()
        self.sms_service = sms_service or SMSService()
        self.whatsapp_service = whatsapp_service or WhatsAppService()

    def handle_patient_message(self, message: str) -> ReceptionistResponse:
        """Process a patient message and book an appointment when possible."""
        if not message.strip():
            return ReceptionistResponse(
                status="needs_more_info",
                message="Hello, how can I help you book a dental appointment today?",
            )

        try:
            extraction = self.gemini_service.extract_appointment_details(message)
        except GeminiServiceError as exc:
            logger.warning(f"AI receptionist could not understand message: {exc}")
            return ReceptionistResponse(
                status="failed",
                message="Sorry, I could not understand that clearly. Could you please repeat your appointment request?",
            )

        if extraction.intent != "book_appointment":
            return ReceptionistResponse(
                status="not_booking",
                message=extraction.assistant_reply,
                extraction=extraction,
            )

        if extraction.missing_fields:
            return ReceptionistResponse(
                status="needs_more_info",
                message=extraction.assistant_reply,
                extraction=extraction,
            )

        try:
            appointment_request = extraction.to_appointment_create()
        except ValueError as exc:
            logger.info(f"AI extraction incomplete: {exc}")
            return ReceptionistResponse(
                status="needs_more_info",
                message=extraction.assistant_reply,
                extraction=extraction,
            )

        booking = self.booking_service.book_appointment(appointment_request)
        if not booking.success:
            return ReceptionistResponse(
                status="failed",
                message=booking.message,
                extraction=extraction,
            )

        sms_result = self.sms_service.send_sms(
            to_number=booking.appointment.mobile_number,
            message=booking.message,
        )

        if not sms_result.success:
            logger.warning(f"Appointment booked but SMS failed: {sms_result.message}")

        whatsapp_result = self.whatsapp_service.send_appointment_notification(
            booking.appointment
        )

        if not whatsapp_result.success:
            logger.warning(
                f"Appointment booked but WhatsApp notification failed: {whatsapp_result.message}"
            )

        return ReceptionistResponse(
            status="booked",
            message=booking.message,
            extraction=extraction,
            appointment=booking.appointment,
            sms_sent=sms_result.success,
            sms_message=sms_result.message,
            sms_sid=sms_result.sid,
            whatsapp_sent=whatsapp_result.success,
            whatsapp_message=whatsapp_result.message,
        )
