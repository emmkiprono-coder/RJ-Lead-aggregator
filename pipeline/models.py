"""
Database models for Lead Aggregator.

ERD Summary:
  Region 1──* Property *──* Owner (via OwnerProperty junction)
  Owner 1──* Contact
  Property 1──1 LeadScore
  Owner 1──* SourceAttribution
  Property 1──* SourceAttribution
  RunLog (standalone)

Key design decisions:
  - OwnerProperty is a junction table allowing many-to-many (one owner
    can own multiple properties, one property can have multiple owners).
  - SourceAttribution tracks provenance per-field per-record.
  - Contacts have confidence scores and source tracking.
  - LeadScore stores the computed score + explainable breakdown.
"""

from datetime import datetime, date
from typing import Optional
import json

from sqlalchemy import (
    create_engine, Column, Integer, BigInteger, String, Float, Boolean,
    Date, DateTime, Text, ForeignKey, UniqueConstraint, Index, JSON,
    Numeric, CheckConstraint
)
from sqlalchemy.orm import declarative_base, relationship, Session
from sqlalchemy.sql import func

Base = declarative_base()


class Region(Base):
    """First-class Region object. All data is scoped to a region."""
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    county = Column(String(100))
    state = Column(String(2))
    fips_code = Column(String(10))
    config_path = Column(Text)  # path to region YAML
    bbox_north = Column(Float)
    bbox_south = Column(Float)
    bbox_east = Column(Float)
    bbox_west = Column(Float)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    properties = relationship("Property", back_populates="region")


class Property(Base):
    """A physical property/parcel."""
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False, index=True)
    parcel_id = Column(String(50), index=True)
    
    # Site (property) address - normalized
    site_address_line1 = Column(String(300))
    site_address_line2 = Column(String(200))
    site_city = Column(String(100))
    site_state = Column(String(2))
    site_zip = Column(String(10))
    site_address_normalized = Column(String(500), index=True)
    
    # Property characteristics
    property_type = Column(String(50))       # residential, commercial, multi-family, vacant, etc.
    zoning = Column(String(50))
    land_use_code = Column(String(20))
    land_use_desc = Column(String(200))
    assessed_value = Column(Numeric(14, 2))
    taxable_value = Column(Numeric(14, 2))
    market_value = Column(Numeric(14, 2))
    last_sale_date = Column(Date)
    last_sale_price = Column(Numeric(14, 2))
    year_built = Column(Integer)
    total_sqft = Column(Integer)
    lot_sqft = Column(Integer)
    units = Column(Integer)
    bedrooms = Column(Integer)
    bathrooms = Column(Float)
    legal_description = Column(Text)
    
    # Flags
    is_absentee = Column(Boolean, default=False)
    is_tax_delinquent = Column(Boolean, default=False)
    is_recently_purchased = Column(Boolean, default=False)  # within 12 months
    has_recent_permits = Column(Boolean, default=False)
    
    # Metadata
    source = Column(String(100))
    ingested_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    raw_data = Column(JSON)  # store original record for audit

    # Relationships
    region = relationship("Region", back_populates="properties")
    owner_links = relationship("OwnerProperty", back_populates="property")
    lead_score = relationship("LeadScore", back_populates="property", uselist=False)
    source_attributions = relationship("SourceAttribution", back_populates="property")

    __table_args__ = (
        UniqueConstraint("region_id", "parcel_id", name="uq_region_parcel"),
        Index("ix_prop_zip", "site_zip"),
        Index("ix_prop_type", "property_type"),
    )


class Owner(Base):
    """A property owner (individual or entity)."""
    __tablename__ = "owners"

    id = Column(Integer, primary_key=True)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False, index=True)
    
    # Name
    full_name = Column(String(300), nullable=False)
    name_normalized = Column(String(300), index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    is_entity = Column(Boolean, default=False)  # LLC, Corp, Trust, etc.
    entity_type = Column(String(50))             # LLC, CORP, TRUST, PARTNERSHIP, etc.
    
    # Mailing address
    mail_address_line1 = Column(String(300))
    mail_address_line2 = Column(String(200))
    mail_city = Column(String(100))
    mail_state = Column(String(2))
    mail_zip = Column(String(10))
    mail_address_normalized = Column(String(500))
    
    # Sunbiz / entity data
    sunbiz_doc_number = Column(String(50))
    registered_agent = Column(String(300))
    principal_address = Column(Text)
    
    # Aggregate flags
    property_count = Column(Integer, default=1)
    is_multi_property_owner = Column(Boolean, default=False)
    is_investor = Column(Boolean, default=False)
    
    # Metadata
    source = Column(String(100))
    ingested_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    property_links = relationship("OwnerProperty", back_populates="owner")
    contacts = relationship("Contact", back_populates="owner")
    source_attributions = relationship("SourceAttribution", back_populates="owner")

    __table_args__ = (
        Index("ix_owner_name_norm", "name_normalized"),
        Index("ix_owner_region", "region_id"),
    )


class OwnerProperty(Base):
    """Junction table: owner <-> property (many-to-many)."""
    __tablename__ = "owner_properties"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("owners.id"), nullable=False, index=True)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False, index=True)
    ownership_pct = Column(Float)
    is_primary_owner = Column(Boolean, default=True)
    source = Column(String(100))
    ingested_at = Column(DateTime, default=func.now())

    owner = relationship("Owner", back_populates="property_links")
    property = relationship("Property", back_populates="owner_links")

    __table_args__ = (
        UniqueConstraint("owner_id", "property_id", name="uq_owner_property"),
    )


class Contact(Base):
    """Contact information for an owner (email, phone)."""
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("owners.id"), nullable=False, index=True)
    contact_type = Column(String(20), nullable=False)  # "email" or "phone"
    value = Column(String(200), nullable=False)
    confidence_score = Column(Float, default=0.0,
                              info={"description": "0.0 to 1.0"})
    source = Column(String(100))
    is_verified = Column(Boolean, default=False)
    is_do_not_contact = Column(Boolean, default=False)
    ingested_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    owner = relationship("Owner", back_populates="contacts")

    __table_args__ = (
        UniqueConstraint("owner_id", "contact_type", "value", name="uq_owner_contact"),
        CheckConstraint("contact_type IN ('email', 'phone')", name="ck_contact_type"),
    )


class LeadScore(Base):
    """Computed lead score for a property-owner pair."""
    __tablename__ = "lead_scores"

    id = Column(Integer, primary_key=True)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False,
                         unique=True, index=True)
    
    total_score = Column(Integer, default=0,
                         info={"description": "0-100 composite score"})
    
    # Score breakdown (explainable)
    absentee_score = Column(Integer, default=0)
    multi_property_score = Column(Integer, default=0)
    equity_score = Column(Integer, default=0)
    tax_delinquent_score = Column(Integer, default=0)
    commercial_score = Column(Integer, default=0)
    contact_reachable_score = Column(Integer, default=0)
    recent_purchase_score = Column(Integer, default=0)
    long_hold_score = Column(Integer, default=0)
    permit_score = Column(Integer, default=0)
    
    # Human-readable explanation
    score_reasons = Column(JSON)  # list of reason strings
    
    computed_at = Column(DateTime, default=func.now())

    property = relationship("Property", back_populates="lead_score")


class SourceAttribution(Base):
    """Tracks where each field value came from."""
    __tablename__ = "source_attributions"

    id = Column(Integer, primary_key=True)
    property_id = Column(Integer, ForeignKey("properties.id"), index=True)
    owner_id = Column(Integer, ForeignKey("owners.id"), index=True)
    field_name = Column(String(100), nullable=False)
    source_name = Column(String(100), nullable=False)
    source_url = Column(Text)
    fetched_at = Column(DateTime, default=func.now())
    confidence = Column(Float, default=1.0)

    property = relationship("Property", back_populates="source_attributions")
    owner = relationship("Owner", back_populates="source_attributions")


class RunLog(Base):
    """Logging for each pipeline run."""
    __tablename__ = "run_logs"

    id = Column(Integer, primary_key=True)
    region_slug = Column(String(100), nullable=False)
    started_at = Column(DateTime, default=func.now())
    finished_at = Column(DateTime)
    status = Column(String(20), default="running")  # running, success, failed
    records_ingested = Column(Integer, default=0)
    records_new = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    records_deduped = Column(Integer, default=0)
    records_scored = Column(Integer, default=0)
    records_exported = Column(Integer, default=0)
    errors_count = Column(Integer, default=0)
    missing_fields_summary = Column(JSON)
    source_summary = Column(JSON)
    log_text = Column(Text)
