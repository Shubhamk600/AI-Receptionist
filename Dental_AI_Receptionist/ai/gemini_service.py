from __future__ import annotations

import json
from json import JSONDecodeError

from google import genai
from pydantic import ValidationError

from ai.prompt_manager import PromptManager
from config import get_settings
from modules.logger import logger
from schemas.ai_schema import AppointmentExtraction


class GeminiServiceError(Exception):
    """Raised when Gemini cannot return usable structured data."""


class GeminiService:

    def __init__(self, prompt_manager: PromptManager | None = None) -> None:
        self.settings = get_settings()
        self.prompt_manager = prompt_manager or PromptManager()

        api_key = self.settings.gemini_api_key.get_secret_value()

        if not api_key:
            raise GeminiServiceError(
                "GEMINI_API_KEY is missing in .env"
            )

        self.client = genai.Client(api_key=api_key)

    def extract_appointment_details(
        self,
        patient_message: str,
    ) -> AppointmentExtraction:

        if not patient_message.strip():
            raise GeminiServiceError(
                "Patient message cannot be empty."
            )

        prompt = self.prompt_manager.appointment_extraction_prompt(
            patient_message
        )

        try:

            response = self.client.models.generate_content(
                model=self.settings.gemini_model_name,
                contents=prompt,
            )

            raw_text = self._extract_response_text(response)

            payload = self._parse_json(raw_text)

            extraction = AppointmentExtraction.model_validate(
                payload
            )

            logger.info(
                f"Gemini intent: {extraction.intent}"
            )

            return extraction

        except (
            JSONDecodeError,
            ValidationError,
            GeminiServiceError,
        ):
            raise

        except Exception as exc:

            logger.exception(exc)

            raise GeminiServiceError(
                "Gemini failed to understand request."
            ) from exc

    @staticmethod
    def _extract_response_text(response) -> str:

        if not response.text:
            raise GeminiServiceError(
                "Empty response from Gemini."
            )

        return response.text.strip()

    @staticmethod
    def _parse_json(raw_text: str) -> dict:

        cleaned = raw_text.strip()

        if cleaned.startswith("```"):
            cleaned = (
                cleaned.replace("```json", "")
                .replace("```", "")
                .strip()
            )

        data = json.loads(cleaned)

        if not isinstance(data, dict):
            raise GeminiServiceError(
                "Gemini must return JSON."
            )

        return data