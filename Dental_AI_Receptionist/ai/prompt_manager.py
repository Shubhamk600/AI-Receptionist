from __future__ import annotations

from datetime import date, timedelta

from config import get_settings


class PromptManager:
    """Builds prompts used by the dental receptionist AI."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def appointment_extraction_prompt(self, patient_message: str, today: date | None = None) -> str:
        """Prompt Gemini to extract booking details as strict JSON."""
        current_date = today or date.today()
        upcoming_weekdays = self._upcoming_weekdays(current_date)

        return f"""
You are an AI receptionist for {self.settings.clinic_name}.
Your task is to extract dental appointment booking details from the patient's message.

Today is {current_date.isoformat()}.
Default clinic doctor name is exactly: {self.settings.doctor_name}.
Upcoming weekday calendar:
{upcoming_weekdays}

Rules:
- Return only valid JSON.
- Do not include markdown.
- Do not invent missing patient details.
- If the patient gives a relative date like tomorrow, convert it using today's date.
- If the patient says "next Monday", "next Tuesday", or another weekday, use the upcoming occurrence of that weekday after today.
- Do not skip an extra week unless the patient explicitly says "the Monday after next" or gives a later date.
- Use appointment_date format YYYY-MM-DD.
- Use appointment_time format HH:MM using 24-hour time.
- If the patient does not explicitly mention a doctor's name, set doctor_name to exactly "{self.settings.doctor_name}".
- Do not invent or substitute another doctor name.
- If a required field is missing, set it to null and include it in missing_fields.

Required JSON shape:
{{
  "intent": "book_appointment" | "ask_question" | "unknown",
  "patient_name": string | null,
  "mobile_number": string | null,
  "appointment_date": string | null,
  "appointment_time": string | null,
  "doctor_name": string | null,
  "missing_fields": [string],
  "assistant_reply": string
}}

Patient message:
{patient_message}
""".strip()

    @staticmethod
    def _upcoming_weekdays(today: date) -> str:
        lines = []
        for offset in range(1, 8):
            day = today + timedelta(days=offset)
            lines.append(f"- {day.strftime('%A')}: {day.isoformat()}")
        return "\n".join(lines)
