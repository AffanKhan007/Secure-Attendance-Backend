from datetime import date

from pydantic import BaseModel


class AttendanceReportItem(BaseModel):
    date: date
    user_id: str
    full_name: str
    status: str
    worked_seconds: int
    overtime_seconds: int
