import enum

from sqlalchemy import Boolean, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ParentRelationType(str, enum.Enum):
    MOTHER = "mother"
    FATHER = "father"
    GUARDIAN = "guardian"
    OTHER = "other"


class AthleteParentLink(Base):
    __tablename__ = "athlete_parent_links"
    __table_args__ = (
        UniqueConstraint(
            "athlete_id",
            "parent_id",
            name="uq_athlete_parent_links_athlete_parent",
        ),
    )

    athlete_id: Mapped[int] = mapped_column(
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    relation: Mapped[ParentRelationType] = mapped_column(
        Enum(ParentRelationType, name="parent_relation_type"),
        nullable=False,
        default=ParentRelationType.GUARDIAN,
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_emergency_contact: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    athlete: Mapped["Athlete"] = relationship(back_populates="parent_links")
    parent: Mapped["Parent"] = relationship(back_populates="athlete_links")
