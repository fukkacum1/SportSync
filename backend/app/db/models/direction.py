from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Direction(Base):
    __tablename__ = "directions"
    __table_args__ = (
        UniqueConstraint("branch_id", "name", name="uq_directions_branch_name"),
    )

    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    branch: Mapped["Branch"] = relationship(back_populates="directions")
    groups: Mapped[list["Group"]] = relationship(
        back_populates="direction",
        cascade="all, delete-orphan",
    )
