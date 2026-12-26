"""SQLAlchemy 2.0 bitemporal GST legal schema and audit log models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class LegalDocument(Base):
    """Primary Indian GST statute, rulebook, notification, circular, or ruling PDF."""

    __tablename__ = "legal_documents"

    doc_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="public", index=True)
    doc_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    doc_number: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    local_pdf_path: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    provisions: Mapped[list[ProvisionVersion]] = relationship(
        back_populates="document",
        foreign_keys="ProvisionVersion.doc_id",
        cascade="all, delete-orphan",
    )


class ProvisionVersion(Base):
    """Point-in-time versioned statutory clause linked to Qdrant chunk + PDF bounding box."""

    __tablename__ = "provision_versions"
    __table_args__ = (
        Index("ix_prov_citation_dates", "citation_key", "effective_from", "effective_to"),
        Index("ix_prov_current", "citation_key", "is_current"),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="public", index=True)
    doc_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("legal_documents.doc_id", ondelete="CASCADE"), nullable=False
    )
    act_or_rule: Mapped[str] = mapped_column(String(128), nullable=False)
    citation_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    section_or_rule: Mapped[str] = mapped_column(String(128), nullable=False)
    parent_heading: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version_num: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Bitemporal / effective validity interval (NULL effective_to => active)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")

    amended_by_doc_id: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("legal_documents.doc_id", ondelete="SET NULL"), nullable=True
    )

    chunk_id: Mapped[str] = mapped_column(String(160), nullable=False, unique=True, index=True)
    text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    page_no: Mapped[int] = mapped_column(Integer, nullable=False)
    bbox_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    footnotes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped[LegalDocument] = relationship(
        back_populates="provisions", foreign_keys=[doc_id]
    )


class AmendmentEdge(Base):
    """Directed regulatory graph edge from Notification/Circular to target GST provision."""

    __tablename__ = "amendment_edges"
    __table_args__ = (Index("ix_edge_target_date", "target_citation_key", "effective_date"),)

    edge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_doc_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("legal_documents.doc_id", ondelete="CASCADE"), nullable=False
    )
    target_citation_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    relation: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class QueryAuditLog(Base):
    """Immutable compliance query trace storing latency breakdown and cited chunks."""

    __tablename__ = "query_audit_logs"

    audit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="public", index=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_date_int: Mapped[int] = mapped_column(Integer, nullable=False)
    cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    retrieved_chunk_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    latency_ms_json: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=False, default=dict)
    model_used: Mapped[str] = mapped_column(String(64), nullable=False, default="retrieval_only")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CbicSyncItem(Base):
    """Tracked CBIC / GST Council notification PDF discovered and synced bitemporally."""

    __tablename__ = "cbic_sync_items"

    sync_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_portal: Mapped[str] = mapped_column(String(64), nullable=False, default="cbic")
    doc_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    doc_number: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_citations: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    local_pdf_path: Mapped[str] = mapped_column(Text, nullable=False, default="")
    chunks_indexed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="discovered")
    error_message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CitationFeedback(Base):
    """Human-in-the-loop (HITL) citation / outdated-law flag isolated per firm tenant."""

    __tablename__ = "citation_feedback"

    feedback_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="public", index=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    citation_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    reason: Mapped[str] = mapped_column(String(64), nullable=False, default="wrong_citation")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", index=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
