from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Group(Base):
    __tablename__ = "groups"
    __table_args__ = (
        UniqueConstraint("direction_id", "name", name="uq_groups_direction_name"),
        CheckConstraint("min_age >= 0", name="ck_groups_min_age_positive"),
        CheckConstraint("max_age >= min_age", name="ck_groups_max_age_gte_min_age"),
        CheckConstraint("capacity > 0", name="ck_groups_capacity_positive"),
    )

    direction_id: Mapped[int] = mapped_column(
        ForeignKey("directions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    min_age: Mapped[int] = mapped_column(Integer, nullable=False)
    max_age: Mapped[int] = mapped_column(Integer, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    direction: Mapped["Direction"] = relationship(back_populates="groups")
    coach_assignments: Mapped[list["GroupCoachAssignment"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    schedule_slots: Mapped[list["GroupScheduleSlot"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    athlete_assignments: Mapped[list["AthleteGroupAssignment"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    training_sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )