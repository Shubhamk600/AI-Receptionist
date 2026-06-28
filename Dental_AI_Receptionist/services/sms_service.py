from __future__ import annotations

from dataclasses import dataclass

from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from config import get_settings
from modules.logger import logger


class SMSServiceError(Exception):
    """Raised when SMS cannot be sent."""


@dataclass(frozen=True)
class SMSResult:
    """Result returned after attempting to send an SMS."""

    success: bool
    message: str
    sid: str | None = None


class SMSService:
    """Sends patient SMS notifications using Twilio."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Client | None = None

    def send_sms(self, to_number: str, message: str) -> SMSResult:
        """Send an SMS message to a patient phone number."""
        try:
            self._validate_message_request(to_number, message)
            twilio_message = self._get_client().messages.create(
                body=message,
                from_=self.settings.twilio_phone_number,
                to=to_number,
            )
            logger.info(f"SMS sent to {to_number}. SID: {twilio_message.sid}")
            return SMSResult(
                success=True,
                message="SMS sent successfully.",
                sid=twilio_message.sid,
            )
        except SMSServiceError as exc:
            logger.warning(f"SMS not sent: {exc}")
            return SMSResult(success=False, message=str(exc))
        except TwilioRestException as exc:
            logger.error(f"Twilio SMS error for {to_number}: {exc}")
            return SMSResult(success=False, message=f"Twilio error: {exc.msg}")
        except Exception as exc:
            logger.exception(f"Unexpected SMS failure for {to_number}: {exc}")
            return SMSResult(success=False, message="Unexpected SMS sending failure.")

    def _get_client(self) -> Client:
        if self._client is not None:
            return self._client

        account_sid = self.settings.twilio_account_sid.get_secret_value()
        auth_token = self.settings.twilio_auth_token.get_secret_value()

        if not account_sid or not auth_token:
            raise SMSServiceError("Twilio credentials are not configured in .env.")

        if not account_sid.startswith("AC"):
            raise SMSServiceError("TWILIO_ACCOUNT_SID should start with 'AC'.")

        self._client = Client(account_sid, auth_token)
        return self._client

    def _validate_message_request(self, to_number: str, message: str) -> None:
        if not self.settings.twilio_phone_number:
            raise SMSServiceError("TWILIO_PHONE_NUMBER is not configured in .env.")

        if not to_number.strip():
            raise SMSServiceError("Recipient phone number cannot be empty.")

        if not to_number.startswith("+"):
            raise SMSServiceError("Recipient phone number must use E.164 format, for example +919876543210.")

        if not message.strip():
            raise SMSServiceError("SMS message cannot be empty.")
