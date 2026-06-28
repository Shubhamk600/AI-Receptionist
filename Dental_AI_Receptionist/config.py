from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
import os

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==========================
    # Application
    # ==========================
    app_name: str = "Dental AI Receptionist"
    app_version: str = "1.0.0"
    app_env: str = Field(
        default="development",
        pattern="^(development|testing|production)$",
    )
    debug: bool = False

    host: str = "127.0.0.1"
    port: int = 8000

    # ==========================
    # Clinic Details
    # ==========================
    clinic_name: str = "Bright Smile Dental Clinic"

    doctor_name: str = "Dr. Kashid"
    doctor_specialization: str = "Dentist"

    clinic_phone_number: str = ""

    clinic_open_time: str = "09:00"
    clinic_close_time: str = "18:00"

    lunch_start_time: str = "13:00"
    lunch_end_time: str = "14:00"

    appointment_slot_minutes: int = 30

    working_days: str = (
        "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday"
    )

    timezone: str = "Asia/Kolkata"

    # ==========================
    # Excel
    # ==========================
    excel_path: Path = BASE_DIR / "database" / "appointments.xlsx"

    # ==========================
    # Logs
    # ==========================
    log_level: str = "INFO"
    log_file_path: Path = BASE_DIR / "logs" / "app.log"

    # ==========================
    # Gemini
    # ==========================
    gemini_api_key= os.getenv("GEMINI_API_KEY")
    gemini_model: str = "gemini-2.5-flash"

    # ==========================
    # Twilio
    # ==========================
    twilio_account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    twilio_auth_token= os.getenv("TWILIO_AUTH_TOKEN")
    twilio_phone_number= os.getenv("TWILIO_PHONE_NUMBER")

    # Public URL (ngrok/Cloudflare Tunnel)
    public_base_url: str = ""

    # ==========================
    # Doctor WhatsApp
    # ==========================
    doctor_whatsapp_number: str = "+919967600601"

    whatsapp_profile_path: Path = (
        BASE_DIR / "whatsapp_profile"
    )

    whatsapp_wait_seconds: int = 20

    # ==========================
    # Runtime Directories
    # ==========================
    def ensure_directories(self) -> None:
        self.excel_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_file_path.parent.mkdir(parents=True, exist_ok=True)
        self.whatsapp_profile_path.mkdir(
            parents=True,
            exist_ok=True,
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings