import enum
from datetime import date

from sqlalchemy import Boolean, CheckConstraint, Date, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AthleteDocumentType(str, enum.Enum):
    BIRTH_CERTIFICATE = "birth_certificate"
    OMS_POLICY = "oms_policy"
    SPORTS_INSURANCE = "sports_insurance"
    MEDICAL_CERTIFICATE = "medical_certificate"
    OTHER = "other"


class AthleteDocument(Base):
    __tablename__ = "athlete_documents"
    __table_args__ = (
        CheckConstraint(
            "expires_at IS NULL OR issue_date IS NULL OR expires_at >= issue_date",
            name="ck_athlete_documents_expiry_not_before_issue",
        ),
    )

    athlete_id: Mapped[int] = mapped_column(
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    uploaded_by_staff_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    document_type: Mapped[AthleteDocumentType] = mapped_column(
        Enum(AthleteDocumentType, name="athlete_document_type"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    storage_key: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
    )
    mime_type: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    document_number: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    issue_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    expires_at: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    athlete: Mapped["Athlete"] = relationship(back_populates="documents")
    uploaded_by_staff_membership: Mapped["StaffMembership | None"] = relationship(
        back_populates="uploaded_documents"
    )
