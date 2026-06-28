from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from config import get_settings
from modules.logger import logger
from schemas.appointment_schema import AppointmentCreate, AppointmentRecord


class ExcelServiceError(Exception):
    """Base exception for Excel appointment storage failures."""


class DuplicateAppointmentError(ExcelServiceError):
    """Raised when a doctor already has a booked appointment for a slot."""


class ExcelAppointmentService:
    """Stores and retrieves clinic appointments from an updatable Excel workbook."""

    HEADERS = [
        "Appointment ID",
        "Patient Name",
        "Mobile Number",
        "Appointment Date",
        "Appointment Time",
        "Doctor Name",
        "Status",
        "Created At",
    ]

    def __init__(self, workbook_path: Path | None = None) -> None:
        settings = get_settings()
        self.workbook_path = workbook_path or settings.excel_path
        self.workbook_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_workbook()

    def initialize_workbook(self) -> None:
        """Create the workbook with required columns if it does not exist yet."""
        if self.workbook_path.exists():
            return

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Appointments"
        sheet.append(self.HEADERS)
        workbook.save(self.workbook_path)
        logger.info(f"Created appointment workbook at {self.workbook_path}")

    def book_appointment(self, appointment: AppointmentCreate) -> AppointmentRecord:
        """Append a new appointment after checking for an existing active booking."""
        workbook = load_workbook(self.workbook_path)
        sheet = self._appointments_sheet(workbook)

        if self.is_slot_booked(
            doctor_name=appointment.doctor_name,
            appointment_date=appointment.appointment_date.isoformat(),
            appointment_time=appointment.appointment_time.strftime("%H:%M"),
            sheet=sheet,
        ):
            message = (
                f"Duplicate booking blocked for {appointment.doctor_name} on "
                f"{appointment.appointment_date.isoformat()} at "
                f"{appointment.appointment_time.strftime('%H:%M')}"
            )
            logger.warning(message)
            raise DuplicateAppointmentError(message)

        appointment_id = self._next_appointment_id(sheet)
        created_at = datetime.now().isoformat(timespec="seconds")

        sheet.append(
            [
                appointment_id,
                appointment.patient_name,
                appointment.mobile_number,
                appointment.appointment_date.isoformat(),
                appointment.appointment_time.strftime("%H:%M"),
                appointment.doctor_name,
                "booked",
                created_at,
            ]
        )
        workbook.save(self.workbook_path)
        logger.info(f"Booked appointment {appointment_id} for {appointment.patient_name}")

        return AppointmentRecord(
            appointment_id=appointment_id,
            patient_name=appointment.patient_name,
            mobile_number=appointment.mobile_number,
            appointment_date=appointment.appointment_date,
            appointment_time=appointment.appointment_time,
            doctor_name=appointment.doctor_name,
            status="booked",
        )

    def list_appointments(self) -> list[AppointmentRecord]:
        """Read all valid appointment rows from the workbook."""
        workbook = load_workbook(self.workbook_path)
        sheet = self._appointments_sheet(workbook)
        appointments: list[AppointmentRecord] = []

        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                continue
            try:
                appointments.append(
                    AppointmentRecord(
                        appointment_id=int(row[0]),
                        patient_name=str(row[1]),
                        mobile_number=str(row[2]),
                        appointment_date=row[3],
                        appointment_time=row[4],
                        doctor_name=str(row[5]),
                        status=str(row[6] or "booked").lower(),
                    )
                )
            except Exception as exc:
                logger.error(f"Skipped invalid appointment row {row}: {exc}")

        return appointments

    def is_slot_booked(
        self,
        doctor_name: str,
        appointment_date: str,
        appointment_time: str,
        sheet: Worksheet | None = None,
    ) -> bool:
        """Return True when a doctor/date/time already has an active booking."""
        workbook = None
        if sheet is None:
            workbook = load_workbook(self.workbook_path)
            sheet = self._appointments_sheet(workbook)

        normalized_doctor = doctor_name.strip().casefold()
        normalized_date = appointment_date.strip()
        normalized_time = appointment_time.strip()

        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                continue

            row_date = str(row[3]).strip()
            row_time = str(row[4]).strip()
            row_doctor = str(row[5]).strip().casefold()
            row_status = str(row[6] or "booked").strip().casefold()

            if (
                row_doctor == normalized_doctor
                and row_date == normalized_date
                and row_time == normalized_time
                and row_status == "booked"
            ):
                if workbook:
                    workbook.close()
                return True

        if workbook:
            workbook.close()
        return False

    def _appointments_sheet(self, workbook: Workbook) -> Worksheet:
        if "Appointments" not in workbook.sheetnames:
            sheet = workbook.create_sheet("Appointments")
            sheet.append(self.HEADERS)
            workbook.save(self.workbook_path)
            return sheet
        return workbook["Appointments"]

    @staticmethod
    def _next_appointment_id(sheet: Worksheet) -> int:
        ids: list[int] = []
        for row in sheet.iter_rows(min_row=2, max_col=1, values_only=True):
            if row[0] is not None:
                ids.append(int(row[0]))
        return max(ids, default=0) + 1
