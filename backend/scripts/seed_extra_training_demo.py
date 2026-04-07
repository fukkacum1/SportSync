import asyncio
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import select

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.db.database import async_session_maker
from app.db.models.athlete import Athlete
from app.db.models.athlete_group_assignment import AthleteGroupAssignment
from app.db.models.athlete_parent_link import AthleteParentLink, ParentRelationType
from app.db.models.branch import Branch
from app.db.models.club import Club
from app.db.models.direction import Direction
from app.db.models.group import Group
from app.db.models.group_coach_assignment import GroupCoachAssignment, GroupCoachRole
from app.db.models.group_schedule_slot import GroupScheduleSlot, Weekday
from app.db.models.group_schedule_slot_coach import (
    GroupScheduleSlotCoach,
    ScheduleSlotCoachRole,
)
from app.db.models.hall import Hall
from app.db.models.parent import Parent
from app.db.models.staff_branch_assignment import StaffBranchAssignment
from app.db.models.staff_membership import StaffMembership, StaffRole
from app.db.models.training_session import TrainingSession, TrainingSessionStatus
from app.db.models.user import User


TZ = ZoneInfo("Europe/Moscow")


def next_weekday(base_date: date, weekday: int) -> date:
    days_ahead = (weekday - base_date.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return base_date + timedelta(days=days_ahead)


async def get_or_create_user(session, email: str, full_name: str, phone: str | None) -> User:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            hashed_password="demo-password-hash",
            full_name=full_name,
            phone=phone,
        )
        session.add(user)
        await session.flush()
    return user


async def seed_demo_data() -> dict:
    async with async_session_maker() as session:
        result = await session.execute(
            select(Club).where(Club.name == "SportSync Demo Club")
        )
        club = result.scalar_one_or_none()
        if club is None:
            club = Club(
                name="SportSync Demo Club",
                description="Демо-клуб для проверки дополнительных тренировок",
                contact_email="demo@sportsync.local",
                contact_phone="+79990000000",
                timezone="Europe/Moscow",
            )
            session.add(club)
            await session.flush()

        admin_user = await get_or_create_user(
            session,
            email="admin.demo@sportsync.local",
            full_name="Демо Администратор",
            phone="+79990000001",
        )
        coach_1_user = await get_or_create_user(
            session,
            email="coach.one@sportsync.local",
            full_name="Тренер Один",
            phone="+79990000002",
        )
        coach_2_user = await get_or_create_user(
            session,
            email="coach.two@sportsync.local",
            full_name="Тренер Два",
            phone="+79990000003",
        )

        async def get_or_create_membership(user: User, role: StaffRole) -> StaffMembership:
            membership_result = await session.execute(
                select(StaffMembership).where(
                    StaffMembership.user_id == user.id,
                    StaffMembership.club_id == club.id,
                )
            )
            membership = membership_result.scalar_one_or_none()
            if membership is None:
                membership = StaffMembership(
                    user_id=user.id,
                    club_id=club.id,
                    role=role,
                )
                session.add(membership)
                await session.flush()
            return membership

        admin_membership = await get_or_create_membership(admin_user, StaffRole.ADMIN)
        coach_1_membership = await get_or_create_membership(coach_1_user, StaffRole.COACH)
        coach_2_membership = await get_or_create_membership(coach_2_user, StaffRole.COACH)

        branch_result = await session.execute(
            select(Branch).where(
                Branch.club_id == club.id,
                Branch.name == "Центральный филиал",
            )
        )
        branch = branch_result.scalar_one_or_none()
        if branch is None:
            branch = Branch(
                club_id=club.id,
                name="Центральный филиал",
                address="Москва, ул. Спортивная, 10",
                working_hours="09:00-22:00",
                contact_phone="+79990000010",
            )
            session.add(branch)
            await session.flush()

        async def get_or_create_staff_branch_assignment(membership: StaffMembership) -> None:
            assignment_result = await session.execute(
                select(StaffBranchAssignment).where(
                    StaffBranchAssignment.staff_membership_id == membership.id,
                    StaffBranchAssignment.branch_id == branch.id,
                )
            )
            assignment = assignment_result.scalar_one_or_none()
            if assignment is None:
                session.add(
                    StaffBranchAssignment(
                        staff_membership_id=membership.id,
                        branch_id=branch.id,
                    )
                )
                await session.flush()

        await get_or_create_staff_branch_assignment(admin_membership)
        await get_or_create_staff_branch_assignment(coach_1_membership)
        await get_or_create_staff_branch_assignment(coach_2_membership)

        async def get_or_create_hall(name: str, capacity: int) -> Hall:
            hall_result = await session.execute(
                select(Hall).where(
                    Hall.branch_id == branch.id,
                    Hall.name == name,
                )
            )
            hall = hall_result.scalar_one_or_none()
            if hall is None:
                hall = Hall(
                    branch_id=branch.id,
                    name=name,
                    capacity=capacity,
                    description=f"Демо-зал {name}",
                )
                session.add(hall)
                await session.flush()
            return hall

        hall_1 = await get_or_create_hall("Зал 1", 20)
        hall_2 = await get_or_create_hall("Зал 2", 12)

        direction_result = await session.execute(
            select(Direction).where(
                Direction.branch_id == branch.id,
                Direction.name == "Акробатика",
            )
        )
        direction = direction_result.scalar_one_or_none()
        if direction is None:
            direction = Direction(
                branch_id=branch.id,
                name="Акробатика",
                description="Демо-направление",
            )
            session.add(direction)
            await session.flush()

        group_result = await session.execute(
            select(Group).where(
                Group.direction_id == direction.id,
                Group.name == "Акро 8-10",
            )
        )
        group = group_result.scalar_one_or_none()
        if group is None:
            group = Group(
                direction_id=direction.id,
                name="Акро 8-10",
                min_age=8,
                max_age=10,
                capacity=12,
                description="Демо-группа",
            )
            session.add(group)
            await session.flush()

        coach_assignment_result = await session.execute(
            select(GroupCoachAssignment).where(
                GroupCoachAssignment.group_id == group.id,
                GroupCoachAssignment.staff_membership_id == coach_1_membership.id,
            )
        )
        coach_assignment = coach_assignment_result.scalar_one_or_none()
        if coach_assignment is None:
            session.add(
                GroupCoachAssignment(
                    group_id=group.id,
                    staff_membership_id=coach_1_membership.id,
                    role=GroupCoachRole.COACH,
                )
            )
            await session.flush()

        schedule_result = await session.execute(
            select(GroupScheduleSlot).where(
                GroupScheduleSlot.group_id == group.id,
                GroupScheduleSlot.weekday == Weekday.MONDAY,
                GroupScheduleSlot.start_time == time(18, 0),
                GroupScheduleSlot.end_time == time(19, 0),
            )
        )
        schedule_slot = schedule_result.scalar_one_or_none()
        if schedule_slot is None:
            schedule_slot = GroupScheduleSlot(
                group_id=group.id,
                hall_id=hall_1.id,
                weekday=Weekday.MONDAY,
                start_time=time(18, 0),
                end_time=time(19, 0),
                activity_name="Основная тренировка",
            )
            session.add(schedule_slot)
            await session.flush()

        schedule_coach_result = await session.execute(
            select(GroupScheduleSlotCoach).where(
                GroupScheduleSlotCoach.group_schedule_slot_id == schedule_slot.id,
                GroupScheduleSlotCoach.staff_membership_id == coach_1_membership.id,
            )
        )
        schedule_coach = schedule_coach_result.scalar_one_or_none()
        if schedule_coach is None:
            session.add(
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=schedule_slot.id,
                    staff_membership_id=coach_1_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                )
            )
            await session.flush()

        next_wednesday = next_weekday(date.today(), 2)
        training_session_result = await session.execute(
            select(TrainingSession).where(
                TrainingSession.group_id == group.id,
                TrainingSession.session_date == next_wednesday,
                TrainingSession.start_time == time(20, 0),
                TrainingSession.end_time == time(21, 0),
            )
        )
        training_session = training_session_result.scalar_one_or_none()
        if training_session is None:
            training_session = TrainingSession(
                group_id=group.id,
                hall_id=hall_2.id,
                conducted_by_staff_membership_id=coach_2_membership.id,
                session_date=next_wednesday,
                start_time=time(20, 0),
                end_time=time(21, 0),
                activity_name="Спецподготовка",
                status=TrainingSessionStatus.PLANNED,
            )
            session.add(training_session)
            await session.flush()

        parent_result = await session.execute(
            select(Parent).where(
                Parent.club_id == club.id,
                Parent.phone == "+79990000020",
            )
        )
        parent = parent_result.scalar_one_or_none()
        if parent is None:
            parent = Parent(
                club_id=club.id,
                full_name="Ирина Демова",
                phone="+79990000020",
                email="parent.demo@sportsync.local",
            )
            session.add(parent)
            await session.flush()

        async def get_or_create_athlete(name: str, birth_date_value: date) -> Athlete:
            athlete_result = await session.execute(
                select(Athlete).where(
                    Athlete.club_id == club.id,
                    Athlete.full_name == name,
                )
            )
            athlete = athlete_result.scalar_one_or_none()
            if athlete is None:
                athlete = Athlete(
                    club_id=club.id,
                    full_name=name,
                    birth_date=birth_date_value,
                )
                session.add(athlete)
                await session.flush()
            return athlete

        athlete_1 = await get_or_create_athlete("Артем Демов", date(2016, 5, 14))
        athlete_2 = await get_or_create_athlete("Мария Демова", date(2015, 8, 9))

        async def ensure_parent_link(athlete: Athlete) -> None:
            link_result = await session.execute(
                select(AthleteParentLink).where(
                    AthleteParentLink.athlete_id == athlete.id,
                    AthleteParentLink.parent_id == parent.id,
                )
            )
            link = link_result.scalar_one_or_none()
            if link is None:
                session.add(
                    AthleteParentLink(
                        athlete_id=athlete.id,
                        parent_id=parent.id,
                        relation=ParentRelationType.MOTHER,
                        is_primary=True,
                        is_emergency_contact=True,
                    )
                )
                await session.flush()

        await ensure_parent_link(athlete_1)
        await ensure_parent_link(athlete_2)

        async def ensure_group_assignment(athlete: Athlete) -> None:
            assignment_result = await session.execute(
                select(AthleteGroupAssignment).where(
                    AthleteGroupAssignment.athlete_id == athlete.id,
                    AthleteGroupAssignment.group_id == group.id,
                    AthleteGroupAssignment.is_active.is_(True),
                )
            )
            assignment = assignment_result.scalar_one_or_none()
            if assignment is None:
                session.add(
                    AthleteGroupAssignment(
                        athlete_id=athlete.id,
                        group_id=group.id,
                        start_date=date.today(),
                        is_active=True,
                    )
                )
                await session.flush()

        await ensure_group_assignment(athlete_1)
        await ensure_group_assignment(athlete_2)

        await session.commit()

        next_monday = next_weekday(date.today(), 0)
        next_tuesday = next_weekday(date.today(), 1)

        return {
            "club_id": club.id,
            "branch_id": branch.id,
            "hall_ids": {
                "hall_1": hall_1.id,
                "hall_2": hall_2.id,
            },
            "staff_membership_ids": {
                "admin": admin_membership.id,
                "coach_1": coach_1_membership.id,
                "coach_2": coach_2_membership.id,
            },
            "athlete_ids": {
                "athlete_1": athlete_1.id,
                "athlete_2": athlete_2.id,
            },
            "parent_id": parent.id,
            "conflict_examples": {
                "regular_schedule_conflict": {
                    "weekday": "monday",
                    "example_date": next_monday.isoformat(),
                    "coach_staff_membership_id": coach_1_membership.id,
                    "hall_id": hall_1.id,
                    "time_range": "18:00-19:00",
                },
                "training_session_conflict": {
                    "example_date": next_wednesday.isoformat(),
                    "coach_staff_membership_id": coach_2_membership.id,
                    "hall_id": hall_2.id,
                    "time_range": "20:00-21:00",
                },
                "happy_path_example": {
                    "example_date": next_tuesday.isoformat(),
                    "coach_staff_membership_id": coach_2_membership.id,
                    "hall_id": hall_2.id,
                    "time_range": "10:00-11:00",
                },
            },
        }


async def main() -> None:
    data = await seed_demo_data()
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
