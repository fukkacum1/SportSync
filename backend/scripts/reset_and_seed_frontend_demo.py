import asyncio
import json
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import text

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.core.security import get_password_hash
from app.db.database import async_session_maker
from app.db.models.attendance_record import AttendanceRecord, AttendanceStatus
from app.db.models.athlete import Athlete
from app.db.models.athlete_document import AthleteDocument, AthleteDocumentType
from app.db.models.athlete_group_assignment import AthleteGroupAssignment
from app.db.models.athlete_parent_link import AthleteParentLink, ParentRelationType
from app.db.models.branch import Branch
from app.db.models.club import Club
from app.db.models.direction import Direction
from app.db.models.extra_training_booking import (
    ExtraTrainingBooking,
    ExtraTrainingBookingStatus,
)
from app.db.models.extra_training_slot import (
    ExtraTrainingFormat,
    ExtraTrainingSlot,
    ExtraTrainingSlotStatus,
)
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
from app.db.models.staff_invitation import StaffInvitation, StaffInvitationStatus
from app.db.models.staff_membership import StaffMembership, StaffRole
from app.db.models.training_session import TrainingSession, TrainingSessionStatus
from app.db.models.user import User

TZ = ZoneInfo("Europe/Moscow")
DEMO_PASSWORD = "Demo12345!"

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
public.staff_invitations,
public.staff_branch_assignments,
public.branches,
public.staff_memberships,
public.users,
public.clubs
RESTART IDENTITY CASCADE;
"""


def next_weekday(base_date: date, weekday: int) -> date:
    days_ahead = (weekday - base_date.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return base_date + timedelta(days=days_ahead)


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


def make_user(email: str, full_name: str, phone: str | None) -> User:
    return User(
        email=email.lower().strip(),
        hashed_password=get_password_hash(DEMO_PASSWORD),
        full_name=full_name,
        phone=phone,
    )


async def seed_demo_data() -> dict:
    today = date.today()
    now = datetime.now(TZ)

    next_tuesday = next_weekday(today, 1)
    next_wednesday = next_weekday(today, 2)
    next_friday = next_weekday(today, 4)
    next_saturday = next_weekday(today, 5)

    prev_tuesday = previous_weekday(today, 1)
    prev_wednesday = previous_weekday(today, 2)
    prev_thursday = previous_weekday(today, 3)
    prev_saturday = previous_weekday(today, 5)

    tomorrow = today + timedelta(days=1)

    async with async_session_maker() as session:
        club = Club(
            name="SportSync Demo Academy",
            description="Демо-клуб для проверки всех основных экранов фронта",
            contact_email="hello@sportsyncdemo.ru",
            contact_phone="+7 999 100 10 10",
            timezone="Europe/Moscow",
        )
        session.add(club)
        await session.flush()

        owner_user = make_user(
            "owner.demo@sportsyncdemo.ru",
            "Виктор Петров",
            "+7 999 100 10 11",
        )
        admin_user = make_user(
            "admin.demo@sportsyncdemo.ru",
            "Анна Смирнова",
            "+7 999 100 10 12",
        )
        coach_anna_user = make_user(
            "coach.anna@sportsyncdemo.ru",
            "Анна Орлова",
            "+7 999 100 10 13",
        )
        coach_ivan_user = make_user(
            "coach.ivan@sportsyncdemo.ru",
            "Иван Козлов",
            "+7 999 100 10 14",
        )
        coach_maria_user = make_user(
            "coach.maria@sportsyncdemo.ru",
            "Мария Белова",
            "+7 999 100 10 15",
        )
        coach_pavel_user = make_user(
            "coach.pavel@sportsyncdemo.ru",
            "Павел Соколов",
            "+7 999 100 10 16",
        )

        session.add_all(
            [
                owner_user,
                admin_user,
                coach_anna_user,
                coach_ivan_user,
                coach_maria_user,
                coach_pavel_user,
            ]
        )
        await session.flush()

        owner_membership = StaffMembership(
            user_id=owner_user.id,
            club_id=club.id,
            role=StaffRole.OWNER,
        )
        admin_membership = StaffMembership(
            user_id=admin_user.id,
            club_id=club.id,
            role=StaffRole.ADMIN,
        )
        coach_anna_membership = StaffMembership(
            user_id=coach_anna_user.id,
            club_id=club.id,
            role=StaffRole.COACH,
        )
        coach_ivan_membership = StaffMembership(
            user_id=coach_ivan_user.id,
            club_id=club.id,
            role=StaffRole.COACH,
        )
        coach_maria_membership = StaffMembership(
            user_id=coach_maria_user.id,
            club_id=club.id,
            role=StaffRole.COACH,
        )
        coach_pavel_membership = StaffMembership(
            user_id=coach_pavel_user.id,
            club_id=club.id,
            role=StaffRole.COACH,
        )

        session.add_all(
            [
                owner_membership,
                admin_membership,
                coach_anna_membership,
                coach_ivan_membership,
                coach_maria_membership,
                coach_pavel_membership,
            ]
        )
        await session.flush()

        central_branch = Branch(
            club_id=club.id,
            name="Центральный филиал",
            address="Москва, ул. Спортивная, 10",
            working_hours="08:00-22:00",
            contact_phone="+7 999 100 20 10",
        )
        north_branch = Branch(
            club_id=club.id,
            name="Северный филиал",
            address="Москва, Ленинградский проспект, 32",
            working_hours="09:00-21:00",
            contact_phone="+7 999 100 20 11",
        )
        south_branch = Branch(
            club_id=club.id,
            name="Южный филиал",
            address="Москва, Варшавское шоссе, 88",
            working_hours="09:00-22:00",
            contact_phone="+7 999 100 20 12",
        )

        session.add_all([central_branch, north_branch, south_branch])
        await session.flush()

        session.add_all(
            [
                StaffBranchAssignment(
                    staff_membership_id=owner_membership.id,
                    branch_id=central_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=owner_membership.id,
                    branch_id=north_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=owner_membership.id,
                    branch_id=south_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=admin_membership.id,
                    branch_id=central_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=admin_membership.id,
                    branch_id=north_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=admin_membership.id,
                    branch_id=south_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_anna_membership.id,
                    branch_id=central_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_anna_membership.id,
                    branch_id=south_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_ivan_membership.id,
                    branch_id=central_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_ivan_membership.id,
                    branch_id=north_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_maria_membership.id,
                    branch_id=north_branch.id,
                ),
                StaffBranchAssignment(
                    staff_membership_id=coach_pavel_membership.id,
                    branch_id=south_branch.id,
                ),
            ]
        )
        await session.flush()

        central_hall_a = Hall(
            branch_id=central_branch.id,
            name="Зал A",
            capacity=24,
            description="Большой основной зал для групповых тренировок",
        )
        central_hall_b = Hall(
            branch_id=central_branch.id,
            name="Зал B",
            capacity=14,
            description="Малый зал для предметной подготовки и индивидуальных занятий",
        )
        north_hall_a = Hall(
            branch_id=north_branch.id,
            name="Зал C",
            capacity=18,
            description="Северный универсальный зал",
        )
        north_hall_b = Hall(
            branch_id=north_branch.id,
            name="Зал D",
            capacity=10,
            description="Небольшой зал для растяжки и ОФП",
        )
        south_stage = Hall(
            branch_id=south_branch.id,
            name="Зал Stage",
            capacity=16,
            description="Южный зал для хореографии и постановки номеров",
        )

        session.add_all(
            [
                central_hall_a,
                central_hall_b,
                north_hall_a,
                north_hall_b,
                south_stage,
            ]
        )
        await session.flush()

        acro_direction = Direction(
            branch_id=central_branch.id,
            name="Акробатика",
            description="Базовая и продвинутая акробатическая подготовка",
        )
        rhythm_direction = Direction(
            branch_id=central_branch.id,
            name="Художественная гимнастика",
            description="Предметная подготовка и соревновательные программы",
        )
        stretch_direction = Direction(
            branch_id=north_branch.id,
            name="ОФП и растяжка",
            description="Растяжка, мобильность, базовая физическая подготовка",
        )
        choreo_direction = Direction(
            branch_id=south_branch.id,
            name="Хореография",
            description="Постановка номеров и работа над пластикой",
        )

        session.add_all(
            [acro_direction, rhythm_direction, stretch_direction, choreo_direction]
        )
        await session.flush()

        acro_kids = Group(
            direction_id=acro_direction.id,
            name="Акро 6-8",
            min_age=6,
            max_age=8,
            capacity=12,
            description="Младшая группа акробатики",
        )
        acro_juniors = Group(
            direction_id=acro_direction.id,
            name="Акро 9-11",
            min_age=9,
            max_age=11,
            capacity=14,
            description="Средняя группа акробатики",
        )
        rhythm_start = Group(
            direction_id=rhythm_direction.id,
            name="Rhythm Start",
            min_age=6,
            max_age=9,
            capacity=10,
            description="Стартовая группа художественной гимнастики",
        )
        rhythm_pro = Group(
            direction_id=rhythm_direction.id,
            name="Rhythm Pro",
            min_age=10,
            max_age=14,
            capacity=10,
            description="Продвинутая группа художественной гимнастики",
        )
        stretch_kids = Group(
            direction_id=stretch_direction.id,
            name="Stretch Kids",
            min_age=8,
            max_age=12,
            capacity=16,
            description="Растяжка и ОФП для детей",
        )
        choreo_teens = Group(
            direction_id=choreo_direction.id,
            name="Choreo Teens",
            min_age=11,
            max_age=15,
            capacity=12,
            description="Хореография для подростков",
        )

        session.add_all(
            [
                acro_kids,
                acro_juniors,
                rhythm_start,
                rhythm_pro,
                stretch_kids,
                choreo_teens,
            ]
        )
        await session.flush()

        session.add_all(
            [
                GroupCoachAssignment(
                    group_id=acro_kids.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=GroupCoachRole.COACH,
                ),
                GroupCoachAssignment(
                    group_id=acro_juniors.id,
                    staff_membership_id=coach_ivan_membership.id,
                    role=GroupCoachRole.COACH,
                ),
                GroupCoachAssignment(
                    group_id=acro_juniors.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=GroupCoachRole.ASSISTANT,
                ),
                GroupCoachAssignment(
                    group_id=rhythm_start.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=GroupCoachRole.COACH,
                ),
                GroupCoachAssignment(
                    group_id=rhythm_pro.id,
                    staff_membership_id=coach_ivan_membership.id,
                    role=GroupCoachRole.COACH,
                ),
                GroupCoachAssignment(
                    group_id=stretch_kids.id,
                    staff_membership_id=coach_maria_membership.id,
                    role=GroupCoachRole.COACH,
                ),
                GroupCoachAssignment(
                    group_id=choreo_teens.id,
                    staff_membership_id=coach_pavel_membership.id,
                    role=GroupCoachRole.COACH,
                ),
            ]
        )
        await session.flush()

        slot_acro_kids = GroupScheduleSlot(
            group_id=acro_kids.id,
            hall_id=central_hall_a.id,
            weekday=Weekday.MONDAY,
            start_time=time(17, 0),
            end_time=time(18, 0),
            activity_name="Акро база",
            description="Базовая акробатическая подготовка",
        )
        slot_acro_juniors = GroupScheduleSlot(
            group_id=acro_juniors.id,
            hall_id=central_hall_a.id,
            weekday=Weekday.WEDNESDAY,
            start_time=time(18, 0),
            end_time=time(19, 0),
            activity_name="Акро продвинутая",
            description="Связки, прыжки и координация",
        )
        slot_rhythm_start = GroupScheduleSlot(
            group_id=rhythm_start.id,
            hall_id=central_hall_b.id,
            weekday=Weekday.TUESDAY,
            start_time=time(16, 0),
            end_time=time(17, 0),
            activity_name="База предмета",
            description="Основы работы с предметом",
        )
        slot_rhythm_pro = GroupScheduleSlot(
            group_id=rhythm_pro.id,
            hall_id=central_hall_b.id,
            weekday=Weekday.THURSDAY,
            start_time=time(18, 0),
            end_time=time(19, 0),
            activity_name="Комбинации и прыжки",
            description="Сложные элементы и соревновательные связки",
        )
        slot_stretch_kids = GroupScheduleSlot(
            group_id=stretch_kids.id,
            hall_id=north_hall_a.id,
            weekday=Weekday.SATURDAY,
            start_time=time(11, 0),
            end_time=time(12, 0),
            activity_name="ОФП и растяжка",
            description="Работа над мобильностью и общей физической подготовкой",
        )
        slot_choreo_teens = GroupScheduleSlot(
            group_id=choreo_teens.id,
            hall_id=south_stage.id,
            weekday=Weekday.FRIDAY,
            start_time=time(17, 0),
            end_time=time(18, 0),
            activity_name="Постановка номера",
            description="Хореографическая подготовка и композиция",
        )

        session.add_all(
            [
                slot_acro_kids,
                slot_acro_juniors,
                slot_rhythm_start,
                slot_rhythm_pro,
                slot_stretch_kids,
                slot_choreo_teens,
            ]
        )
        await session.flush()

        session.add_all(
            [
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_acro_kids.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_acro_juniors.id,
                    staff_membership_id=coach_ivan_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_acro_juniors.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=ScheduleSlotCoachRole.ASSISTANT,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_rhythm_start.id,
                    staff_membership_id=coach_anna_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_rhythm_pro.id,
                    staff_membership_id=coach_ivan_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_stretch_kids.id,
                    staff_membership_id=coach_maria_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
                GroupScheduleSlotCoach(
                    group_schedule_slot_id=slot_choreo_teens.id,
                    staff_membership_id=coach_pavel_membership.id,
                    role=ScheduleSlotCoachRole.COACH,
                ),
            ]
        )
        await session.flush()

        parent_irina = Parent(
            club_id=club.id,
            full_name="Ирина Демова",
            phone="+7 999 100 30 10",
            email="irina.parent@sportsyncdemo.ru",
            notes="Предпочитает связь через Telegram",
        )
        parent_oleg = Parent(
            club_id=club.id,
            full_name="Олег Лебедев",
            phone="+7 999 100 30 11",
            email="oleg.parent@sportsyncdemo.ru",
            notes="Обычно общается по телефону",
        )
        parent_natalia = Parent(
            club_id=club.id,
            full_name="Наталья Фролова",
            phone="+7 999 100 30 12",
            email="natalia.parent@sportsyncdemo.ru",
            notes="Следит за документами детей",
        )
        parent_svetlana = Parent(
            club_id=club.id,
            full_name="Светлана Панина",
            phone="+7 999 100 30 13",
            email="svetlana.parent@sportsyncdemo.ru",
            notes="Часто записывает на доп. тренировки",
        )

        session.add_all([parent_irina, parent_oleg, parent_natalia, parent_svetlana])
        await session.flush()

        athlete_artem = Athlete(
            club_id=club.id,
            full_name="Артем Демов",
            birth_date=date(2018, 5, 14),
            notes="Хорошо включается в базовую акробатику",
        )
        athlete_maria = Athlete(
            club_id=club.id,
            full_name="Мария Демова",
            birth_date=date(2017, 8, 9),
            notes="Сильная растяжка, нужен контроль предмета",
        )
        athlete_sofia = Athlete(
            club_id=club.id,
            full_name="София Лебедева",
            birth_date=date(2016, 11, 3),
            notes="Участвует в стартовых постановках",
        )
        athlete_egor = Athlete(
            club_id=club.id,
            full_name="Егор Волков",
            birth_date=date(2015, 2, 21),
            notes="Стабильно ходит на акробатику",
        )
        athlete_polina = Athlete(
            club_id=club.id,
            full_name="Полина Фролова",
            birth_date=date(2014, 9, 12),
            notes="Подключена к ОФП и растяжке",
        )
        athlete_alisa = Athlete(
            club_id=club.id,
            full_name="Алиса Миронова",
            birth_date=date(2013, 12, 1),
            notes="Нужна мягкая подводка к нагрузке",
        )
        athlete_nikita = Athlete(
            club_id=club.id,
            full_name="Никита Орлов",
            birth_date=date(2015, 3, 18),
            notes="Хорошая координация, любит прыжки",
        )
        athlete_viktoria = Athlete(
            club_id=club.id,
            full_name="Виктория Панина",
            birth_date=date(2012, 6, 30),
            notes="Выступает в хореографических постановках",
        )

        session.add_all(
            [
                athlete_artem,
                athlete_maria,
                athlete_sofia,
                athlete_egor,
                athlete_polina,
                athlete_alisa,
                athlete_nikita,
                athlete_viktoria,
            ]
        )
        await session.flush()

        session.add_all(
            [
                AthleteParentLink(
                    athlete_id=athlete_artem.id,
                    parent_id=parent_irina.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_maria.id,
                    parent_id=parent_irina.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_sofia.id,
                    parent_id=parent_oleg.id,
                    relation=ParentRelationType.FATHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_egor.id,
                    parent_id=parent_oleg.id,
                    relation=ParentRelationType.FATHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_polina.id,
                    parent_id=parent_natalia.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_alisa.id,
                    parent_id=parent_natalia.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_nikita.id,
                    parent_id=parent_svetlana.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
                AthleteParentLink(
                    athlete_id=athlete_viktoria.id,
                    parent_id=parent_svetlana.id,
                    relation=ParentRelationType.MOTHER,
                    is_primary=True,
                    is_emergency_contact=True,
                ),
            ]
        )
        await session.flush()

        session.add_all(
            [
                AthleteGroupAssignment(
                    athlete_id=athlete_artem.id,
                    group_id=acro_kids.id,
                    start_date=today - timedelta(days=120),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_maria.id,
                    group_id=acro_kids.id,
                    start_date=today - timedelta(days=95),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_sofia.id,
                    group_id=rhythm_start.id,
                    start_date=today - timedelta(days=80),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_egor.id,
                    group_id=acro_juniors.id,
                    start_date=today - timedelta(days=140),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_polina.id,
                    group_id=stretch_kids.id,
                    start_date=today - timedelta(days=70),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_alisa.id,
                    group_id=stretch_kids.id,
                    start_date=today - timedelta(days=50),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_nikita.id,
                    group_id=acro_juniors.id,
                    start_date=today - timedelta(days=60),
                    is_active=True,
                ),
                AthleteGroupAssignment(
                    athlete_id=athlete_viktoria.id,
                    group_id=choreo_teens.id,
                    start_date=today - timedelta(days=110),
                    is_active=True,
                ),
            ]
        )
        await session.flush()

        session.add_all(
            [
                AthleteDocument(
                    athlete_id=athlete_artem.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.BIRTH_CERTIFICATE,
                    original_filename="artem_birth_certificate.pdf",
                    storage_key="demo/artem/birth_certificate.pdf",
                    mime_type="application/pdf",
                    document_number="BC-ARTEM-001",
                    issue_date=date(2018, 5, 14),
                    notes="Свидетельство о рождении",
                ),
                AthleteDocument(
                    athlete_id=athlete_artem.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.MEDICAL_CERTIFICATE,
                    original_filename="artem_medical.pdf",
                    storage_key="demo/artem/medical.pdf",
                    mime_type="application/pdf",
                    document_number="MED-ARTEM-001",
                    issue_date=today - timedelta(days=20),
                    expires_at=today + timedelta(days=180),
                    notes="Актуальная медицинская справка",
                ),
                AthleteDocument(
                    athlete_id=athlete_maria.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.MEDICAL_CERTIFICATE,
                    original_filename="maria_medical.pdf",
                    storage_key="demo/maria/medical.pdf",
                    mime_type="application/pdf",
                    document_number="MED-MARIA-001",
                    issue_date=today - timedelta(days=200),
                    expires_at=today - timedelta(days=5),
                    notes="Просроченная справка для проверки UI",
                ),
                AthleteDocument(
                    athlete_id=athlete_sofia.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.SPORTS_INSURANCE,
                    original_filename="sofia_insurance.pdf",
                    storage_key="demo/sofia/insurance.pdf",
                    mime_type="application/pdf",
                    document_number="INS-SOFIA-001",
                    issue_date=today - timedelta(days=60),
                    expires_at=today + timedelta(days=300),
                    notes="Страховка",
                ),
                AthleteDocument(
                    athlete_id=athlete_egor.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.OMS_POLICY,
                    original_filename="egor_oms.pdf",
                    storage_key="demo/egor/oms.pdf",
                    mime_type="application/pdf",
                    document_number="OMS-EGOR-001",
                    issue_date=today - timedelta(days=400),
                    notes="ОМС полис",
                ),
                AthleteDocument(
                    athlete_id=athlete_polina.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.BIRTH_CERTIFICATE,
                    original_filename="polina_birth_certificate.pdf",
                    storage_key="demo/polina/birth_certificate.pdf",
                    mime_type="application/pdf",
                    document_number="BC-POLINA-001",
                    issue_date=date(2014, 9, 12),
                    notes="Свидетельство о рождении",
                ),
                AthleteDocument(
                    athlete_id=athlete_alisa.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.MEDICAL_CERTIFICATE,
                    original_filename="alisa_medical.pdf",
                    storage_key="demo/alisa/medical.pdf",
                    mime_type="application/pdf",
                    document_number="MED-ALISA-001",
                    issue_date=today - timedelta(days=30),
                    expires_at=today + timedelta(days=120),
                    notes="Актуальная медицинская справка",
                ),
                AthleteDocument(
                    athlete_id=athlete_nikita.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.SPORTS_INSURANCE,
                    original_filename="nikita_insurance.pdf",
                    storage_key="demo/nikita/insurance.pdf",
                    mime_type="application/pdf",
                    document_number="INS-NIKITA-001",
                    issue_date=today - timedelta(days=45),
                    expires_at=today + timedelta(days=320),
                    notes="Страховка спортсмена",
                ),
                AthleteDocument(
                    athlete_id=athlete_viktoria.id,
                    uploaded_by_staff_membership_id=admin_membership.id,
                    document_type=AthleteDocumentType.BIRTH_CERTIFICATE,
                    original_filename="viktoria_birth_certificate.pdf",
                    storage_key="demo/viktoria/birth_certificate.pdf",
                    mime_type="application/pdf",
                    document_number="BC-VIKTORIA-001",
                    issue_date=date(2012, 6, 30),
                    notes="Свидетельство о рождении",
                ),
            ]
        )
        await session.flush()

        session_today_1 = TrainingSession(
            group_id=acro_kids.id,
            group_schedule_slot_id=slot_acro_kids.id,
            hall_id=central_hall_a.id,
            conducted_by_staff_membership_id=coach_anna_membership.id,
            session_date=today,
            start_time=time(17, 0),
            end_time=time(18, 0),
            activity_name="Акро база",
            notes="Плановая тренировка на сегодня",
            status=TrainingSessionStatus.PLANNED,
        )
        session_today_2 = TrainingSession(
            group_id=choreo_teens.id,
            group_schedule_slot_id=slot_choreo_teens.id,
            hall_id=south_stage.id,
            conducted_by_staff_membership_id=coach_pavel_membership.id,
            session_date=today,
            start_time=time(19, 0),
            end_time=time(20, 0),
            activity_name="Постановка номера",
            notes="Вечерняя тренировка на сегодня",
            status=TrainingSessionStatus.PLANNED,
        )
        session_tomorrow_1 = TrainingSession(
            group_id=rhythm_start.id,
            group_schedule_slot_id=slot_rhythm_start.id,
            hall_id=central_hall_b.id,
            conducted_by_staff_membership_id=coach_anna_membership.id,
            session_date=tomorrow,
            start_time=time(16, 0),
            end_time=time(17, 0),
            activity_name="База предмета",
            notes="Запланированное занятие",
            status=TrainingSessionStatus.PLANNED,
        )
        session_completed_1 = TrainingSession(
            group_id=acro_juniors.id,
            group_schedule_slot_id=slot_acro_juniors.id,
            hall_id=central_hall_a.id,
            conducted_by_staff_membership_id=coach_ivan_membership.id,
            session_date=prev_wednesday,
            start_time=time(18, 0),
            end_time=time(19, 0),
            activity_name="Акро продвинутая",
            notes="Проведённая тренировка",
            status=TrainingSessionStatus.COMPLETED,
        )
        session_completed_2 = TrainingSession(
            group_id=stretch_kids.id,
            group_schedule_slot_id=slot_stretch_kids.id,
            hall_id=north_hall_a.id,
            conducted_by_staff_membership_id=coach_maria_membership.id,
            session_date=prev_saturday,
            start_time=time(11, 0),
            end_time=time(12, 0),
            activity_name="ОФП и растяжка",
            notes="Проведённая тренировка",
            status=TrainingSessionStatus.COMPLETED,
        )
        session_completed_3 = TrainingSession(
            group_id=rhythm_start.id,
            group_schedule_slot_id=slot_rhythm_start.id,
            hall_id=central_hall_b.id,
            conducted_by_staff_membership_id=coach_anna_membership.id,
            session_date=prev_tuesday,
            start_time=time(16, 0),
            end_time=time(17, 0),
            activity_name="База предмета",
            notes="Проведённая тренировка",
            status=TrainingSessionStatus.COMPLETED,
        )
        session_canceled = TrainingSession(
            group_id=rhythm_pro.id,
            group_schedule_slot_id=slot_rhythm_pro.id,
            hall_id=central_hall_b.id,
            conducted_by_staff_membership_id=coach_ivan_membership.id,
            session_date=next_tuesday,
            start_time=time(18, 0),
            end_time=time(19, 0),
            activity_name="Комбинации и прыжки",
            notes="Отменено из-за выезда на соревнования",
            status=TrainingSessionStatus.CANCELED,
        )

        session.add_all(
            [
                session_today_1,
                session_today_2,
                session_tomorrow_1,
                session_completed_1,
                session_completed_2,
                session_completed_3,
                session_canceled,
            ]
        )
        await session.flush()

        session.add_all(
            [
                AttendanceRecord(
                    training_session_id=session_completed_1.id,
                    athlete_id=athlete_egor.id,
                    marked_by_staff_membership_id=admin_membership.id,
                    status=AttendanceStatus.PRESENT,
                    notes="Работал стабильно",
                ),
                AttendanceRecord(
                    training_session_id=session_completed_1.id,
                    athlete_id=athlete_nikita.id,
                    marked_by_staff_membership_id=admin_membership.id,
                    status=AttendanceStatus.EXCUSED,
                    notes="Пропуск по справке",
                ),
                AttendanceRecord(
                    training_session_id=session_completed_2.id,
                    athlete_id=athlete_polina.id,
                    marked_by_staff_membership_id=admin_membership.id,
                    status=AttendanceStatus.PRESENT,
                    notes="Была на месте",
                ),
                AttendanceRecord(
                    training_session_id=session_completed_2.id,
                    athlete_id=athlete_alisa.id,
                    marked_by_staff_membership_id=admin_membership.id,
                    status=AttendanceStatus.ABSENT,
                    notes="Не пришла без предупреждения",
                ),
                AttendanceRecord(
                    training_session_id=session_completed_3.id,
                    athlete_id=athlete_sofia.id,
                    marked_by_staff_membership_id=admin_membership.id,
                    status=AttendanceStatus.PRESENT,
                    notes="Уверенная работа с предметом",
                ),
            ]
        )
        await session.flush()

        session.add_all(
            [
                StaffInvitation(
                    club_id=club.id,
                    email="coach.new@sportsyncdemo.ru",
                    role=StaffRole.COACH,
                    invited_by_staff_membership_id=admin_membership.id,
                    token=uuid4().hex,
                    status=StaffInvitationStatus.PENDING,
                    expires_at=now + timedelta(days=7),
                    is_active=True,
                ),
                StaffInvitation(
                    club_id=club.id,
                    email="admin.new@sportsyncdemo.ru",
                    role=StaffRole.ADMIN,
                    invited_by_staff_membership_id=owner_membership.id,
                    token=uuid4().hex,
                    status=StaffInvitationStatus.PENDING,
                    expires_at=now + timedelta(days=10),
                    is_active=True,
                ),
                StaffInvitation(
                    club_id=club.id,
                    email=coach_pavel_user.email,
                    role=StaffRole.COACH,
                    invited_by_staff_membership_id=admin_membership.id,
                    accepted_by_user_id=coach_pavel_user.id,
                    token=uuid4().hex,
                    status=StaffInvitationStatus.ACCEPTED,
                    expires_at=now + timedelta(days=5),
                    accepted_at=now - timedelta(days=2),
                    is_active=True,
                ),
                StaffInvitation(
                    club_id=club.id,
                    email="revoked.coach@sportsyncdemo.ru",
                    role=StaffRole.COACH,
                    invited_by_staff_membership_id=owner_membership.id,
                    token=uuid4().hex,
                    status=StaffInvitationStatus.REVOKED,
                    expires_at=now + timedelta(days=3),
                    is_active=False,
                ),
                StaffInvitation(
                    club_id=club.id,
                    email="expired.admin@sportsyncdemo.ru",
                    role=StaffRole.ADMIN,
                    invited_by_staff_membership_id=owner_membership.id,
                    token=uuid4().hex,
                    status=StaffInvitationStatus.EXPIRED,
                    expires_at=now - timedelta(days=1),
                    is_active=False,
                ),
            ]
        )
        await session.flush()

        slot_future_group = ExtraTrainingSlot(
            coach_staff_membership_id=coach_maria_membership.id,
            hall_id=north_hall_a.id,
            start_at=make_dt(next_tuesday, 10, 0),
            end_at=make_dt(next_tuesday, 11, 0),
            format=ExtraTrainingFormat.GROUP,
            capacity=4,
            activity_name="Доп. растяжка",
            description="Групповая дополнительная тренировка на гибкость",
            price_amount=Decimal("900.00"),
            currency="RUB",
            status=ExtraTrainingSlotStatus.OPEN,
            is_active=True,
        )
        slot_future_individual = ExtraTrainingSlot(
            coach_staff_membership_id=coach_anna_membership.id,
            hall_id=central_hall_b.id,
            start_at=make_dt(next_wednesday, 15, 0),
            end_at=make_dt(next_wednesday, 16, 0),
            format=ExtraTrainingFormat.INDIVIDUAL,
            capacity=1,
            activity_name="Индивидуальная акробатика",
            description="Индивидуальная дополнительная тренировка",
            price_amount=Decimal("1800.00"),
            currency="RUB",
            status=ExtraTrainingSlotStatus.OPEN,
            is_active=True,
        )
        slot_future_choreo = ExtraTrainingSlot(
            coach_staff_membership_id=coach_pavel_membership.id,
            hall_id=south_stage.id,
            start_at=make_dt(next_friday, 18, 0),
            end_at=make_dt(next_friday, 19, 0),
            format=ExtraTrainingFormat.GROUP,
            capacity=6,
            activity_name="Постановка номера",
            description="Групповая доп. тренировка по хореографии",
            price_amount=Decimal("1200.00"),
            currency="RUB",
            status=ExtraTrainingSlotStatus.OPEN,
            is_active=True,
        )
        slot_completed = ExtraTrainingSlot(
            coach_staff_membership_id=coach_ivan_membership.id,
            hall_id=central_hall_a.id,
            start_at=make_dt(prev_thursday, 17, 0),
            end_at=make_dt(prev_thursday, 18, 0),
            format=ExtraTrainingFormat.GROUP,
            capacity=3,
            activity_name="Техника прыжка",
            description="Проведённая дополнительная тренировка",
            price_amount=Decimal("1100.00"),
            currency="RUB",
            status=ExtraTrainingSlotStatus.COMPLETED,
            is_active=True,
        )
        slot_canceled = ExtraTrainingSlot(
            coach_staff_membership_id=coach_ivan_membership.id,
            hall_id=north_hall_b.id,
            start_at=make_dt(next_saturday, 13, 0),
            end_at=make_dt(next_saturday, 14, 0),
            format=ExtraTrainingFormat.GROUP,
            capacity=5,
            activity_name="Отменённый интенсив",
            description="Слот отменён администратором",
            price_amount=Decimal("1000.00"),
            currency="RUB",
            status=ExtraTrainingSlotStatus.CANCELED,
            is_active=False,
        )

        session.add_all(
            [
                slot_future_group,
                slot_future_individual,
                slot_future_choreo,
                slot_completed,
                slot_canceled,
            ]
        )
        await session.flush()

        session.add_all(
            [
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_future_group.id,
                    athlete_id=athlete_polina.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.BOOKED,
                    notes="Записана администратором",
                    is_active=True,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_future_group.id,
                    athlete_id=athlete_alisa.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.BOOKED,
                    notes="Записана в одну группу с подругой",
                    is_active=True,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_future_individual.id,
                    athlete_id=athlete_artem.id,
                    booked_by_staff_membership_id=owner_membership.id,
                    status=ExtraTrainingBookingStatus.BOOKED,
                    notes="Индивидуальная доработка элементов",
                    is_active=True,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_future_choreo.id,
                    athlete_id=athlete_viktoria.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.BOOKED,
                    notes="Подготовка к выступлению",
                    is_active=True,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_future_choreo.id,
                    athlete_id=athlete_sofia.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.CANCELED,
                    canceled_at=now - timedelta(days=1),
                    cancellation_reason="Семейные обстоятельства",
                    notes="Была запись, потом отменили",
                    is_active=False,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_completed.id,
                    athlete_id=athlete_egor.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.ATTENDED,
                    notes="Посетил и хорошо отработал",
                    is_active=False,
                ),
                ExtraTrainingBooking(
                    extra_training_slot_id=slot_completed.id,
                    athlete_id=athlete_nikita.id,
                    booked_by_staff_membership_id=admin_membership.id,
                    status=ExtraTrainingBookingStatus.NO_SHOW,
                    notes="Не пришёл на тренировку",
                    is_active=False,
                ),
            ]
        )
        await session.commit()

    return {
        "status": "ok",
        "script": "reset_and_seed_frontend_demo.py",
        "club": {
            "name": "SportSync Demo Academy",
            "timezone": "Europe/Moscow",
        },
        "credentials": {
            "password_for_all_users": DEMO_PASSWORD,
            "owner": "owner.demo@sportsync.local",
            "admin": "admin.demo@sportsync.local",
            "coach_anna": "coach.anna@sportsync.local",
            "coach_ivan": "coach.ivan@sportsync.local",
            "coach_maria": "coach.maria@sportsync.local",
            "coach_pavel": "coach.pavel@sportsync.local",
        },
        "counts": {
            "staff_memberships": 6,
            "branches": 3,
            "halls": 5,
            "directions": 4,
            "groups": 6,
            "athletes": 8,
            "parents": 4,
            "athlete_documents": 8,
            "staff_invitations": 5,
            "training_sessions": 7,
            "attendance_records": 5,
            "extra_training_slots": 5,
            "extra_training_bookings": 7,
        },
    }


async def main() -> None:
    await reset_database()
    data = await seed_demo_data()
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
