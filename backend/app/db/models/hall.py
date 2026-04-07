from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Hall(Base):
    __tablename__ = "halls"
    __table_args__ = (
        UniqueConstraint("branch_id", "name", name="uq_halls_branch_name"),
        CheckConstraint("capacity IS NULL OR capacity > 0", name="ck_halls_capacity_positive"),
    )

    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    branch: Mapped["Branch"] = relationship(back_populates="halls")
    schedule_slots: Mapped[list["GroupScheduleSlot"]] = relationship(
        back_populates="hall",
    )
    training_sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="hall"
    )
    extra_training_slots: Mapped[list["ExtraTrainingSlot"]] = relationship(
        back_populates="hall"
    )