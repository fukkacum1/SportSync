import asyncio
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import select, text

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.db.database import async_session_maker
from app.db.models.athlete import Athlete
from app.db.models.athlete_document import AthleteDocument, AthleteDocumentType
from app.db.models.attendance_record import AttendanceRecord, AttendanceStatus
from app.db.models.group import Group
from app.db.models.training_session import TrainingSession, TrainingSessionStatus
from app.db.models.extra_training_slot import ExtraTrainingFormat
from app.schemas.extra_training import ExtraTrainingBookingCreate, ExtraTrainingSlotCreate
from app.services.extra_training import book_extra_training_slot, create_extra_training_slot
from scripts.seed_extra_training_demo import next_weekday, seed_demo_data


TZ = ZoneInfo("Europe/Moscow")

TRUNCATE_SQL = """
TRUNCATE TABLE
public.attendance_records,
public.athlete_documents,
public.extra_training_bookings,
public.extra_training_slots,
public.training_sessions,
public.group_schedule_slot_coaches,
public.group_schedule_slots,
public.group_coach_assignments,
public.athlete_group_assignments,
public.athlete_parent_links,
public.parents,
public.athletes,
public.groups,
public.directions,
public.halls,
public.staff_branch_assignments,
public.branches,
public.staff_memberships,
public.users,
public.clubs
RESTART IDENTITY CASCADE;
"""


def previous_weekday(base_date: date, weekday: int) -> date:
    days_back = (base_date.weekday() - weekday) % 7
    if days_back == 0:
        days_back = 7
    return base_date - timedelta(days=days_back)


def make_dt(target_date: date, hour: int, minute: int = 0) -> datetime:
    return datetime(
        year=target_date.year,
        month=target_date.month,
        day=target_date.day,
        hour=hour,
        minute=minute,
        tzinfo=TZ,
    )


async def reset_database() -> None:
    async with async_session_maker() as session:
        await session.execute(text(TRUNCATE_SQL))
        await session.commit()


async def enrich_demo_data(base_data: dict) -> dict:
    async with async_session_maker() as session:
        athlete_1 = await session.get(Athlete, base_data["athlete_ids"]["athlete_1"])
        athlete_2 = await session.get(Athlete, base_data["athlete_ids"]["athlete_2"])

        group_result = await session.execute(
            select(Group).where(Group.name == "Акро 8-10")
        )
        group = group_result.scalar_one()

        docs = [
            AthleteDocument(
                athlete_id=athlete_1.id,
                uploaded_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                document_type=AthleteDocumentType.BIRTH_CERTIFICATE,
                original_filename="artem_birth_certificate.pdf",
                storage_key="demo/artem/birth_certificate.pdf",
                mime_type="application/pdf",
                document_number="BC-ARTEM-001",
                issue_date=date(2016, 5, 14),
                expires_at=None,
                notes="Свидетельство о рождении Артема",
            ),
            AthleteDocument(
                athlete_id=athlete_1.id,
                uploaded_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                document_type=AthleteDocumentType.MEDICAL_CERTIFICATE,
                original_filename="artem_medical_certificate.pdf",
                storage_key="demo/artem/medical_certificate.pdf",
                mime_type="application/pdf",
                document_number="MED-ARTEM-001",
                issue_date=date.today() - timedelta(days=10),
                expires_at=date.today() + timedelta(days=180),
                notes="Медицинская справка Артема",
            ),
            AthleteDocument(
                athlete_id=athlete_2.id,
                uploaded_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                document_type=AthleteDocumentType.SPORTS_INSURANCE,
                original_filename="maria_insurance.pdf",
                storage_key="demo/maria/insurance.pdf",
                mime_type="application/pdf",
                document_number="INS-MARIA-001",
                issue_date=date.today() - timedelta(days=30),
                expires_at=date.today() + timedelta(days=335),
                notes="Спортивная страховка Марии",
            ),
            AthleteDocument(
                athlete_id=athlete_2.id,
                uploaded_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                document_type=AthleteDocumentType.MEDICAL_CERTIFICATE,
                original_filename="maria_medical_certificate.pdf",
                storage_key="demo/maria/medical_certificate.pdf",
                mime_type="application/pdf",
                document_number="MED-MARIA-001",
                issue_date=date.today() - timedelta(days=200),
                expires_at=date.today() - timedelta(days=5),
                notes="Просроченная медицинская справка Марии для проверки уведомлений",
            ),
        ]
        session.add_all(docs)

        completed_session_date = previous_weekday(date.today(), 0)
        completed_session = TrainingSession(
            group_id=group.id,
            hall_id=base_data["hall_ids"]["hall_1"],
            conducted_by_staff_membership_id=base_data["staff_membership_ids"]["coach_1"],
            session_date=completed_session_date,
            start_time=time(18, 0),
            end_time=time(19, 0),
            activity_name="Основная тренировка",
            status=TrainingSessionStatus.COMPLETED,
            notes="Демо проведенная тренировка",
        )
        session.add(completed_session)
        await session.flush()

        session.add_all(
            [
                AttendanceRecord(
                    training_session_id=completed_session.id,
                    athlete_id=athlete_1.id,
                    marked_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                    status=AttendanceStatus.PRESENT,
                    notes="Был на тренировке",
                ),
                AttendanceRecord(
                    training_session_id=completed_session.id,
                    athlete_id=athlete_2.id,
                    marked_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                    status=AttendanceStatus.EXCUSED,
                    notes="Пропуск по уважительной причине",
                ),
            ]
        )

        await session.commit()

    async with async_session_maker() as session:
        next_tuesday = next_weekday(date.today(), 1)
        next_thursday = next_weekday(date.today(), 3)

        slot_1 = await create_extra_training_slot(
            db=session,
            data=ExtraTrainingSlotCreate(
                coach_staff_membership_id=base_data["staff_membership_ids"]["coach_2"],
                hall_id=base_data["hall_ids"]["hall_2"],
                start_at=make_dt(next_tuesday, 10, 0),
                end_at=make_dt(next_tuesday, 11, 0),
                format=ExtraTrainingFormat.INDIVIDUAL,
                capacity=1,
                activity_name="Индивидуальная акробатика",
                description="Индивидуальная дополнительная тренировка",
                price_amount="1500.00",
                currency="RUB",
            ),
        )

        slot_2 = await create_extra_training_slot(
            db=session,
            data=ExtraTrainingSlotCreate(
                coach_staff_membership_id=base_data["staff_membership_ids"]["coach_1"],
                hall_id=base_data["hall_ids"]["hall_1"],
                start_at=make_dt(next_thursday, 17, 0),
                end_at=make_dt(next_thursday, 18, 0),
                format=ExtraTrainingFormat.GROUP,
                capacity=4,
                activity_name="Дополнительная растяжка",
                description="Групповая дополнительная тренировка",
                price_amount="900.00",
                currency="RUB",
            ),
        )

        booking_1 = await book_extra_training_slot(
            db=session,
            data=ExtraTrainingBookingCreate(
                extra_training_slot_id=slot_1.id,
                athlete_id=base_data["athlete_ids"]["athlete_1"],
                booked_by_parent_id=base_data["parent_id"],
                notes="Запись родителем",
            ),
        )

        booking_2 = await book_extra_training_slot(
            db=session,
            data=ExtraTrainingBookingCreate(
                extra_training_slot_id=slot_2.id,
                athlete_id=base_data["athlete_ids"]["athlete_2"],
                booked_by_staff_membership_id=base_data["staff_membership_ids"]["admin"],
                notes="Запись администратором",
            ),
        )

    return {
        **base_data,
        "documents_created": 4,
        "completed_training_session_date": completed_session_date.isoformat(),
        "extra_training_slot_ids": {
            "slot_1": slot_1.id,
            "slot_2": slot_2.id,
        },
        "extra_training_booking_ids": {
            "booking_1": booking_1.id,
            "booking_2": booking_2.id,
        },
    }


async def main() -> None:
    await reset_database()
    base_data = await seed_demo_data()
    full_data = await enrich_demo_data(base_data)
    print(json.dumps(full_data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
