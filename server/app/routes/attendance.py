
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import engine
from app.routes.auth import require_role

router = APIRouter(prefix="/attendance", tags=["Attendance"])


class AttendanceCreate(BaseModel):
    student_id: int
    subject_id: int
    date: date
    status: Literal["present", "absent", "late"]


@router.post("/")
def create_attendance(
    data: AttendanceCreate,
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.begin() as conn:

        student = conn.execute(
            text("""
                SELECT id
                FROM users
                WHERE id = :student_id AND role = 'student'
            """),
            {"student_id": data.student_id}
        ).first()

        if not student:
            raise HTTPException(
                status_code=404,
                detail="Student not found"
            )

        subject = conn.execute(
            text("""
                SELECT id, teacher_id
                FROM subjects
                WHERE id = :subject_id
            """),
            {"subject_id": data.subject_id}
        ).mappings().first()

        if not subject:
            raise HTTPException(
                status_code=404,
                detail="Subject not found"
            )

        if user["role"] == "teacher" and subject["teacher_id"] != user["id"]:
            raise HTTPException(
                status_code=403,
                detail="You can only mark attendance for your own subjects"
            )

        existing = conn.execute(
            text("""
                SELECT id
                FROM attendance
                WHERE student_id = :student_id
                AND subject_id = :subject_id
                AND date = :date
            """),
            {
                "student_id": data.student_id,
                "subject_id": data.subject_id,
                "date": data.date
            }
        ).first()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Attendance already exists for this student, subject and date"
            )

        new_id = conn.execute(
            text("""
                INSERT INTO attendance
                (student_id, subject_id, date, status, marked_by)
                VALUES
                (:student_id, :subject_id, :date, :status, :marked_by)
                RETURNING id
            """),
            {
                "student_id": data.student_id,
                "subject_id": data.subject_id,
                "date": data.date,
                "status": data.status,
                "marked_by": user["id"]
            }
        ).scalar()

    return {
        "id": new_id,
        "student_id": data.student_id,
        "subject_id": data.subject_id,
        "date": data.date,
        "status": data.status,
        "marked_by": user["id"],
        "message": "Attendance marked successfully"
    }


@router.get("/")
def list_attendance(
    user: dict = Depends(require_role("admin", "teacher"))
):
    with engine.connect() as conn:

        if user["role"] == "admin":
            rows = conn.execute(
                text("""
                    SELECT
                        attendance.id,
                        attendance.student_id,
                        students.name AS student_name,
                        attendance.subject_id,
                        subjects.name AS subject_name,
                        attendance.date,
                        attendance.status,
                        attendance.marked_by
                    FROM attendance
                    JOIN users AS students
                        ON attendance.student_id = students.id
                    JOIN subjects
                        ON attendance.subject_id = subjects.id
                    ORDER BY attendance.date DESC, attendance.id
                """)
            ).mappings().all()

        else:
            rows = conn.execute(
                text("""
                    SELECT
                        attendance.id,
                        attendance.student_id,
                        students.name AS student_name,
                        attendance.subject_id,
                        subjects.name AS subject_name,
                        attendance.date,
                        attendance.status,
                        attendance.marked_by
                    FROM attendance
                    JOIN users AS students
                        ON attendance.student_id = students.id
                    JOIN subjects
                        ON attendance.subject_id = subjects.id
                    WHERE subjects.teacher_id = :teacher_id
                    ORDER BY attendance.date DESC, attendance.id
                """),
                {"teacher_id": user["id"]}
            ).mappings().all()

    return list(rows)
