from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config import get_settings
from modules.logger import logger
from schemas.appointment_schema import AppointmentRecord


class WhatsAppServiceError(Exception):
    """Raised when WhatsApp Web notification cannot be sent."""


@dataclass(frozen=True)
class WhatsAppResult:
    """Result returned after attempting a WhatsApp notification."""

    success: bool
    message: str


class WhatsAppService:
    """Sends doctor notifications through WhatsApp Web using Selenium."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def send_appointment_notification(self, appointment: AppointmentRecord) -> WhatsAppResult:
        """Send a formatted appointment notification to the configured doctor."""
        message = self.build_doctor_message(appointment)
        return self.send_message(self.settings.doctor_whatsapp_number, message)

    def send_message(self, phone_number: str, message: str) -> WhatsAppResult:
        """Open WhatsApp Web and send a message to a phone number."""
        driver = None
        try:
            self._validate_request(phone_number, message)
            driver = self._create_driver()
            url = self._build_whatsapp_url(phone_number, message)
            driver.get(url)

            wait = WebDriverWait(driver, self.settings.whatsapp_wait_seconds)
            message_box = wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, "//div[@contenteditable='true' and @role='textbox']")
                )
            )
            message_box.send_keys(Keys.ENTER)
            logger.info(f"WhatsApp notification sent to {phone_number}")
            return WhatsAppResult(success=True, message="WhatsApp notification sent successfully.")
        except WhatsAppServiceError as exc:
            logger.warning(f"WhatsApp notification not sent: {exc}")
            return WhatsAppResult(success=False, message=str(exc))
        except TimeoutException:
            error_message = (
                "WhatsApp Web was not ready. Scan the QR code if shown, then try again."
            )
            logger.error(error_message)
            return WhatsAppResult(success=False, message=error_message)
        except WebDriverException as exc:
            logger.error(f"WhatsApp Selenium error: {exc}")
            return WhatsAppResult(success=False, message="Could not control browser for WhatsApp Web.")
        except Exception as exc:
            logger.exception(f"Unexpected WhatsApp notification failure: {exc}")
            return WhatsAppResult(success=False, message="Unexpected WhatsApp notification failure.")
        finally:
            if driver is not None:
                driver.quit()

    def build_doctor_message(self, appointment: AppointmentRecord) -> str:
        """Build a concise message for the doctor."""
        formatted_date = appointment.appointment_date.strftime("%d %B %Y")
        formatted_time = appointment.appointment_time.strftime("%I:%M %p")
        return (
            f"New dental appointment booked.\n"
            f"Patient: {appointment.patient_name}\n"
            f"Mobile: {appointment.mobile_number}\n"
            f"Date: {formatted_date}\n"
            f"Time: {formatted_time}\n"
            f"Doctor: {appointment.doctor_name}"
        )

    def _create_driver(self) -> webdriver.Chrome:
        options = Options()
        options.add_argument(f"--user-data-dir={self.settings.whatsapp_profile_path}")
        options.add_argument("--profile-directory=Default")
        options.add_argument("--start-maximized")
        service = Service()
        return webdriver.Chrome(service=service, options=options)

    @staticmethod
    def _build_whatsapp_url(phone_number: str, message: str) -> str:
        normalized_number = phone_number.replace("+", "").replace(" ", "")
        return f"https://web.whatsapp.com/send?phone={normalized_number}&text={quote(message)}"

    def _validate_request(self, phone_number: str, message: str) -> None:
        if not phone_number.strip():
            raise WhatsAppServiceError("DOCTOR_WHATSAPP_NUMBER is not configured in .env.")

        if not phone_number.startswith("+"):
            raise WhatsAppServiceError("Doctor WhatsApp number must use E.164 format, for example +919876543210.")

        if not message.strip():
            raise WhatsAppServiceError("WhatsApp message cannot be empty.")
