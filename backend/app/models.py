from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Experiment(Base):
    """Experiment metadata, hypothesis, and dataset provenance."""

    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    hypothesis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dataset_source: Mapped[str] = mapped_column(String(512), nullable=False)
    control_label: Mapped[str] = mapped_column(String(64), nullable=False, default="No E-Mail")
    treatment_label: Mapped[str] = mapped_column(String(64), nullable=False, default="Mens E-Mail")
    excluded_groups: Mapped[str] = mapped_column(String(256), nullable=False, default="Womens E-Mail")
    original_record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    included_record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    excluded_record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_treatment_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    assignments: Mapped[list["CustomerAssignment"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )
    outcomes: Mapped[list["ConversionOutcome"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )
    computed_results: Mapped[list["ComputedResult"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )


class CustomerAssignment(Base):
    """Customer pre-treatment attributes and randomized experiment assignment."""

    __tablename__ = "customer_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[str] = mapped_column(String(64), nullable=False)
    variant: Mapped[str] = mapped_column(String(32), nullable=False)  # control | treatment
    raw_segment: Mapped[str] = mapped_column(String(64), nullable=False)  # No E-Mail | Mens E-Mail
    recency: Mapped[int] = mapped_column(Integer, nullable=False)
    recency_group: Mapped[str] = mapped_column(String(32), nullable=False)
    history_segment: Mapped[str] = mapped_column(String(64), nullable=False)
    history: Mapped[float] = mapped_column(Float, nullable=False)
    mens_history: Mapped[bool] = mapped_column(Boolean, nullable=False)
    womens_history: Mapped[bool] = mapped_column(Boolean, nullable=False)
    previous_purchase_behavior: Mapped[str] = mapped_column(String(64), nullable=False)
    zip_code: Mapped[str] = mapped_column(String(32), nullable=False)
    newbie: Mapped[bool] = mapped_column(Boolean, nullable=False)
    customer_type: Mapped[str] = mapped_column(String(32), nullable=False)  # New | Returning
    channel: Mapped[str] = mapped_column(String(32), nullable=False)  # Phone | Web | Multichannel

    experiment: Mapped["Experiment"] = relationship(back_populates="assignments")
    outcome: Mapped["ConversionOutcome"] = relationship(
        back_populates="assignment", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("experiment_id", "customer_id", name="uq_exp_customer"),
        Index("ix_assign_exp_variant", "experiment_id", "variant"),
        Index("ix_assign_exp_channel", "experiment_id", "channel"),
        Index("ix_assign_exp_cust_type", "experiment_id", "customer_type"),
        Index("ix_assign_exp_hist_seg", "experiment_id", "history_segment"),
        Index("ix_assign_exp_recency_grp", "experiment_id", "recency_group"),
    )


class ConversionOutcome(Base):
    """Post-treatment customer conversion and spend outcomes."""

    __tablename__ = "conversion_outcomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False
    )
    assignment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("customer_assignments.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    visit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    converted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    spend: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    experiment: Mapped["Experiment"] = relationship(back_populates="outcomes")
    assignment: Mapped["CustomerAssignment"] = relationship(back_populates="outcome")

    __table_args__ = (
        Index("ix_outcomes_exp_conv", "experiment_id", "converted"),
    )


class ComputedResult(Base):
    """Cached statistical, segment, uplift, and recommendation payloads."""

    __tablename__ = "computed_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False
    )
    result_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    experiment: Mapped["Experiment"] = relationship(back_populates="computed_results")

    __table_args__ = (
        Index("ix_results_exp_type", "experiment_id", "result_type", unique=True),
    )
