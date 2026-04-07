from sqlalchemy import or_, select
import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.db.database import async_session_maker
from app.db.models.extra_training_slot import (
    ExtraTrainingFormat,
    ExtraTrainingSlot,
    ExtraTrainingSlotStatus,
)
from app.schemas.extra_training import (
    ExtraTrainingBookingCancel,
    ExtraTrainingBookingCreate,
    ExtraTrainingSlotCreate,
)
from app.services.extra_training import (
    book_extra_training_slot,
    cancel_extra_training_booking,
    create_extra_training_slot,
    get_extra_training_booking_by_id,
    get_extra_training_slot_by_id,
    list_extra_training_bookings,
    list_extra_training_slots,
)
from scripts.seed_extra_training_demo import seed_demo_data


TZ = ZoneInfo("Europe/Moscow")


def next_weekday_at(weekday: int, hour: int, minute: int = 0) -> datetime:
    now = datetime.now(TZ)
    days_ahead = (weekday - now.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    target_date = (now + timedelta(days=days_ahead)).date()
    return datetime(
        year=target_date.year,
        month=target_date.month,
        day=target_date.day,
        hour=hour,
        minute=minute,
        tzinfo=TZ,
    )

async def find_free_extra_slot_start(
    session,
    coach_staff_membership_id: int,
    hall_id: int,
    weekday: int,
    start_hour: int,
    duration_hours: int = 1,
) -> datetime:
    candidate_start = next_weekday_at(weekday, start_hour, 0).replace(
        second=0,
        microsecond=0,
    )

    for offset in range(0, 12):
        start_at = candidate_start + timedelta(hours=offset)
        end_at = start_at + timedelta(hours=duration_hours)

        result = await session.execute(
            select(ExtraTrainingSlot).where(
                ExtraTrainingSlot.is_active.is_(True),
                ExtraTrainingSlot.status != ExtraTrainingSlotStatus.CANCELED,
                or_(
                    ExtraTrainingSlot.coach_staff_membership_id == coach_staff_membership_id,
                    ExtraTrainingSlot.hall_id == hall_id,
                ),
                ExtraTrainingSlot.start_at < end_at,
                ExtraTrainingSlot.end_at > start_at,
            )
        )
        conflict = result.scalar_one_or_none()

        if conflict is None:
            return start_at

    raise RuntimeError("Не удалось подобрать свободное время для smoke test")


async def main() -> None:
    data = await seed_demo_data()

    async with async_session_maker() as session:
        happy_start = await find_free_extra_slot_start(
            session=session,
            coach_staff_membership_id=data["staff_membership_ids"]["coach_2"],
            hall_id=data["hall_ids"]["hall_2"],
            weekday=1,
            start_hour=10,
        )
        happy_end = happy_start + timedelta(hours=1)

        slot = await create_extra_training_slot(
            db=session,
            data=ExtraTrainingSlotCreate(
                coach_staff_membership_id=data["staff_membership_ids"]["coach_2"],
                hall_id=data["hall_ids"]["hall_2"],
                start_at=happy_start,
                end_at=happy_end,
                format=ExtraTrainingFormat.INDIVIDUAL,
                capacity=1,
                activity_name="Индивидуальная акробатика",
                price_amount="1500.00",
                currency="RUB",
            ),
        )

        slot_read = await get_extra_training_slot_by_id(session, slot.id)
        assert slot_read.available_places == 1

        slots = await list_extra_training_slots(
            db=session,
            coach_staff_membership_id=data["staff_membership_ids"]["coach_2"],
            start_from=happy_start - timedelta(hours=1),
            start_to=happy_end + timedelta(hours=1),
        )
        assert any(item.id == slot.id for item in slots)

        booking = await book_extra_training_slot(
            db=session,
            data=ExtraTrainingBookingCreate(
                extra_training_slot_id=slot.id,
                athlete_id=data["athlete_ids"]["athlete_1"],
                booked_by_parent_id=data["parent_id"],
            ),
        )

        booking_read = await get_extra_training_booking_by_id(session, booking.id)
        assert booking_read.extra_training_slot_id == slot.id

        try:
            await book_extra_training_slot(
                db=session,
                data=ExtraTrainingBookingCreate(
                    extra_training_slot_id=slot.id,
                    athlete_id=data["athlete_ids"]["athlete_1"],
                    booked_by_parent_id=data["parent_id"],
                ),
            )
            raise AssertionError("Ожидалась ошибка при повторной записи того же спортсмена")
        except ValueError:
            pass

        try:
            await book_extra_training_slot(
                db=session,
                data=ExtraTrainingBookingCreate(
                    extra_training_slot_id=slot.id,
                    athlete_id=data["athlete_ids"]["athlete_2"],
                    booked_by_parent_id=data["parent_id"],
                ),
            )
            raise AssertionError("Ожидалась ошибка переполнения слота")
        except ValueError:
            pass

        monday_conflict_start = next_weekday_at(0, 18, 30)
        monday_conflict_end = next_weekday_at(0, 19, 30)
        try:
            await create_extra_training_slot(
                db=session,
                data=ExtraTrainingSlotCreate(
                    coach_staff_membership_id=data["staff_membership_ids"]["coach_1"],
                    hall_id=data["hall_ids"]["hall_1"],
                    start_at=monday_conflict_start,
                    end_at=monday_conflict_end,
                    format=ExtraTrainingFormat.GROUP,
                    capacity=4,
                    activity_name="Конфликт с основным расписанием",
                ),
            )
            raise AssertionError("Ожидалась ошибка конфликта с основным расписанием")
        except ValueError:
            pass

        await cancel_extra_training_booking(
            db=session,
            booking_id=booking.id,
            data=ExtraTrainingBookingCancel(cancellation_reason="Тестовая отмена"),
            cancel_deadline_hours=1,
        )

        bookings = await list_extra_training_bookings(
            db=session,
            extra_training_slot_id=slot.id,
        )
        assert any(item.id == booking.id for item in bookings)

        print("Smoke test extra training: OK")


if __name__ == "__main__":
    asyncio.run(main())
