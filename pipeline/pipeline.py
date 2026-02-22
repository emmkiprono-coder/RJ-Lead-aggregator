"""
Pipeline Orchestrator

Runs the full lead aggregation pipeline:
  1. Load region config
  2. Initialize connectors
  3. Ingest from all enabled sources
  4. Normalize addresses
  5. Deduplicate properties
  6. Resolve owner entities
  7. Enrich with Sunbiz (entity owners)
  8. Enrich with contact data (if enabled)
  9. Score leads
  10. Persist to database
  11. Generate run report
"""

import os
import yaml
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

from database import get_session, init_db
from models import (
    Region, Property, Owner, OwnerProperty, Contact,
    LeadScore, SourceAttribution, RunLog
)
from connectors.parcel_csv import ParcelCSVConnector
from connectors.sunbiz import SunbizConnector
from connectors.enrichment_stub import EnrichmentStubConnector
from modules import (
    normalize_address, normalize_owner_name, split_owner_name,
    EntityResolver, dedupe_properties
)
from modules.scoring import score_all_leads

logger = logging.getLogger(__name__)


class Pipeline:
    """Main pipeline orchestrator."""

    def __init__(self, region_config_path: str):
        self.config_path = region_config_path
        self.config = self._load_config(region_config_path)
        self.region_config = self.config.get("region", {})
        self.sources_config = self.config.get("data_sources", {})
        self.records: List[Dict[str, Any]] = []
        self.run_stats = {
            "started_at": None,
            "finished_at": None,
            "records_ingested": 0,
            "records_after_dedup": 0,
            "unique_owners": 0,
            "records_scored": 0,
            "records_exported": 0,
            "errors": 0,
            "source_breakdown": {},
            "missing_fields": {},
        }

    def _load_config(self, path: str) -> Dict[str, Any]:
        with open(path, "r") as f:
            return yaml.safe_load(f)

    def run(self, skip_sunbiz: bool = True, skip_enrichment: bool = True) -> List[Dict[str, Any]]:
        """Execute the full pipeline."""
        self.run_stats["started_at"] = datetime.now()
        logger.info(f"=== Pipeline starting for region: {self.region_config.get('name')} ===")

        try:
            # Step 1: Ensure DB is initialized
            init_db()

            # Step 2: Ensure region exists in DB
            region = self._ensure_region()

            # Step 3: Ingest from parcel/assessor source
            self._ingest_parcels()

            # Step 4: Deduplicate properties
            self.records = dedupe_properties(self.records)
            self.run_stats["records_after_dedup"] = len(self.records)

            # Step 5: Normalize addresses
            self._normalize_all()

            # Step 6: Entity resolution
            resolver = EntityResolver()
            self.records = resolver.resolve_owners(self.records)
            self.run_stats["unique_owners"] = len(resolver.groups)

            # Step 7: Sunbiz enrichment (entity owners)
            if not skip_sunbiz:
                self._enrich_sunbiz()

            # Step 8: Contact enrichment (if enabled)
            if not skip_enrichment:
                self._enrich_contacts()

            # Step 9: Score leads
            self.records = score_all_leads(self.records)
            self.run_stats["records_scored"] = len(self.records)

            # Step 10: Persist to database
            self._persist(region)

            # Step 11: Compute missing fields
            self._compute_missing_fields()

            self.run_stats["finished_at"] = datetime.now()
            self._log_run(region.slug, "success")

            logger.info("=== Pipeline complete ===")
            self._print_report()

            return self.records

        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            self.run_stats["errors"] += 1
            self.run_stats["finished_at"] = datetime.now()
            self._log_run(self.region_config.get("slug", "unknown"), "failed")
            raise

    def _ensure_region(self) -> Region:
        session = get_session()
        slug = self.region_config.get("slug", "unknown")
        region = session.query(Region).filter_by(slug=slug).first()
        if not region:
            region = Region(
                slug=slug,
                name=self.region_config.get("name", ""),
                county=self.region_config.get("county", ""),
                state=self.region_config.get("state", ""),
                fips_code=self.region_config.get("fips_code", ""),
                config_path=self.config_path,
                bbox_north=self.region_config.get("bounding_box", {}).get("north"),
                bbox_south=self.region_config.get("bounding_box", {}).get("south"),
                bbox_east=self.region_config.get("bounding_box", {}).get("east"),
                bbox_west=self.region_config.get("bounding_box", {}).get("west"),
            )
            session.add(region)
            session.commit()
            logger.info(f"Created region: {slug}")
        else:
            logger.info(f"Using existing region: {slug}")
        # Store slug before closing session to avoid detached instance
        region_slug = region.slug
        region_id = region.id
        session.close()
        # Return a simple object with the needed attributes
        class RegionRef:
            pass
        ref = RegionRef()
        ref.slug = region_slug
        ref.id = region_id
        return ref

    def _ingest_parcels(self):
        parcel_config = self.sources_config.get("lee_county_parcels", {})
        if not parcel_config.get("enabled", False):
            logger.info("Parcel connector disabled, skipping")
            return
        connector = ParcelCSVConnector(parcel_config, self.region_config)
        records = connector.run()
        self.records.extend(records)
        self.run_stats["records_ingested"] += len(records)
        self.run_stats["source_breakdown"]["parcel_csv"] = len(records)
        logger.info(f"Ingested {len(records)} records from parcel CSV")

    def _normalize_all(self):
        for rec in self.records:
            rec["site_address_normalized"] = normalize_address(
                rec.get("site_addr", ""),
                rec.get("site_city", ""),
                rec.get("site_state", ""),
                rec.get("site_zip", ""),
            )
            rec["mail_address_normalized"] = normalize_address(
                rec.get("owner_addr1", ""),
                rec.get("owner_city", ""),
                rec.get("owner_state", ""),
                rec.get("owner_zip", ""),
            )
            rec["name_normalized"] = normalize_owner_name(rec.get("owner_name", ""))
            name_parts = split_owner_name(rec.get("owner_name", ""))
            rec["first_name"] = name_parts.get("first_name", "")
            rec["last_name"] = name_parts.get("last_name", "")
        logger.info(f"Normalized {len(self.records)} records")

    def _enrich_sunbiz(self):
        sunbiz_config = self.sources_config.get("sunbiz", {})
        if not sunbiz_config.get("enabled", False):
            logger.info("Sunbiz connector disabled, skipping")
            return
        entity_names = set()
        for rec in self.records:
            if rec.get("is_entity") and rec.get("owner_name"):
                entity_names.add(rec["owner_name"].upper().strip())
        if not entity_names:
            logger.info("No entity owners to look up on Sunbiz")
            return
        logger.info(f"Looking up {len(entity_names)} entities on Sunbiz...")
        connector = SunbizConnector(sunbiz_config, self.region_config)
        results = connector.bulk_lookup(list(entity_names))
        for rec in self.records:
            name = (rec.get("owner_name") or "").upper().strip()
            if name in results:
                sb = results[name]
                rec["sunbiz_doc_number"] = sb.get("doc_number")
                rec["registered_agent"] = sb.get("registered_agent")
                rec["sunbiz_principal_address"] = sb.get("principal_address")
                rec["sunbiz_status"] = sb.get("status")
        self.run_stats["source_breakdown"]["sunbiz"] = len(results)

    def _enrich_contacts(self):
        enrich_config = self.sources_config.get("enrichment", {})
        if not enrich_config.get("enabled", False):
            logger.info("Enrichment connector disabled, skipping")
            return
        connector = EnrichmentStubConnector(enrich_config)
        enriched = 0
        for rec in self.records:
            if not rec.get("is_entity"):
                result = connector.enrich_owner(
                    rec.get("owner_name", ""),
                    rec.get("owner_addr1"),
                    rec.get("owner_city"),
                    rec.get("owner_state"),
                    rec.get("owner_zip"),
                )
                rec["enrichment_emails"] = result.get("emails", [])
                rec["enrichment_phones"] = result.get("phones", [])
                if result.get("emails") or result.get("phones"):
                    enriched += 1
        self.run_stats["source_breakdown"]["enrichment"] = enriched

    def _persist(self, region: Region):
        session = get_session()
        region_db = session.query(Region).filter_by(slug=region.slug).first()
        if not region_db:
            session.close()
            return
        new_count = 0
        update_count = 0
        for rec in self.records:
            prop = session.query(Property).filter_by(
                region_id=region_db.id, parcel_id=rec.get("parcel_id"),
            ).first()
            if not prop:
                prop = Property(region_id=region_db.id, parcel_id=rec.get("parcel_id"))
                session.add(prop)
                new_count += 1
            else:
                update_count += 1
            prop.site_address_line1 = rec.get("site_addr")
            prop.site_city = rec.get("site_city")
            prop.site_state = rec.get("site_state")
            prop.site_zip = rec.get("site_zip")
            prop.site_address_normalized = rec.get("site_address_normalized")
            prop.property_type = rec.get("property_type")
            prop.land_use_code = rec.get("land_use_code")
            prop.assessed_value = rec.get("assessed_value")
            prop.taxable_value = rec.get("taxable_value")
            prop.last_sale_date = rec.get("last_sale_date")
            prop.last_sale_price = rec.get("last_sale_price")
            prop.year_built = rec.get("year_built")
            prop.total_sqft = rec.get("total_sqft")
            prop.units = rec.get("units")
            prop.is_absentee = rec.get("is_absentee", False)
            prop.is_recently_purchased = rec.get("is_recently_purchased", False)
            prop.is_tax_delinquent = rec.get("is_tax_delinquent", False)
            prop.source = rec.get("source")
            prop.raw_data = rec.get("raw_data")
            session.flush()

            norm_name = rec.get("name_normalized", "")
            owner = session.query(Owner).filter_by(
                region_id=region_db.id, name_normalized=norm_name,
            ).first()
            if not owner:
                owner = Owner(
                    region_id=region_db.id,
                    full_name=rec.get("owner_name", ""),
                    name_normalized=norm_name,
                    first_name=rec.get("first_name", ""),
                    last_name=rec.get("last_name", ""),
                    is_entity=rec.get("is_entity", False),
                    mail_address_line1=rec.get("owner_addr1"),
                    mail_city=rec.get("owner_city"),
                    mail_state=rec.get("owner_state"),
                    mail_zip=rec.get("owner_zip"),
                    mail_address_normalized=rec.get("mail_address_normalized"),
                    sunbiz_doc_number=rec.get("sunbiz_doc_number"),
                    registered_agent=rec.get("registered_agent"),
                    principal_address=rec.get("sunbiz_principal_address"),
                    property_count=rec.get("property_count", 1),
                    is_multi_property_owner=rec.get("is_multi_property_owner", False),
                    source=rec.get("source"),
                )
                session.add(owner)
            else:
                owner.property_count = rec.get("property_count", owner.property_count)
                owner.is_multi_property_owner = rec.get("is_multi_property_owner", False)
                if rec.get("sunbiz_doc_number"):
                    owner.sunbiz_doc_number = rec["sunbiz_doc_number"]
                    owner.registered_agent = rec.get("registered_agent")
                    owner.principal_address = rec.get("sunbiz_principal_address")
            session.flush()

            link = session.query(OwnerProperty).filter_by(
                owner_id=owner.id, property_id=prop.id
            ).first()
            if not link:
                link = OwnerProperty(
                    owner_id=owner.id, property_id=prop.id,
                    is_primary_owner=True, source=rec.get("source"),
                )
                session.add(link)

            score = session.query(LeadScore).filter_by(property_id=prop.id).first()
            if not score:
                score = LeadScore(property_id=prop.id)
                session.add(score)
            score.total_score = rec.get("total_score", 0)
            score.absentee_score = rec.get("absentee_score", 0)
            score.multi_property_score = rec.get("multi_property_score", 0)
            score.equity_score = rec.get("equity_score", 0)
            score.tax_delinquent_score = rec.get("tax_delinquent_score", 0)
            score.commercial_score = rec.get("commercial_score", 0)
            score.contact_reachable_score = rec.get("contact_reachable_score", 0)
            score.recent_purchase_score = rec.get("recent_purchase_score", 0)
            score.long_hold_score = rec.get("long_hold_score", 0)
            score.permit_score = rec.get("permit_score", 0)
            score.score_reasons = rec.get("score_reasons", [])
            score.computed_at = datetime.now()

        session.commit()
        session.close()
        logger.info(f"Persisted to DB: {new_count} new, {update_count} updated")

    def _compute_missing_fields(self):
        fields_to_check = [
            "assessed_value", "last_sale_date", "last_sale_price",
            "year_built", "total_sqft", "units", "owner_name",
        ]
        missing = {}
        for field in fields_to_check:
            count = sum(1 for r in self.records if not r.get(field))
            if count > 0:
                missing[field] = count
        self.run_stats["missing_fields"] = missing

    def _log_run(self, region_slug: str, status: str):
        try:
            session = get_session()
            run_log = RunLog(
                region_slug=region_slug,
                started_at=self.run_stats["started_at"],
                finished_at=self.run_stats["finished_at"],
                status=status,
                records_ingested=self.run_stats["records_ingested"],
                records_new=self.run_stats.get("records_after_dedup", 0),
                records_deduped=self.run_stats["records_ingested"] - self.run_stats.get("records_after_dedup", 0),
                records_scored=self.run_stats["records_scored"],
                errors_count=self.run_stats["errors"],
                missing_fields_summary=self.run_stats["missing_fields"],
                source_summary=self.run_stats["source_breakdown"],
            )
            session.add(run_log)
            session.commit()
            session.close()
        except Exception as e:
            logger.warning(f"Failed to log run: {e}")

    def _print_report(self):
        stats = self.run_stats
        duration = 0
        if stats["finished_at"] and stats["started_at"]:
            duration = (stats["finished_at"] - stats["started_at"]).total_seconds()

        lines = [
            "",
            "=" * 66,
            "                    PIPELINE RUN REPORT",
            "=" * 66,
            f"  Region:          {self.region_config.get('name', 'Unknown')}",
            f"  Status:          SUCCESS",
            f"  Duration:        {duration:.1f}s",
            "",
            f"  Records In:      {stats['records_ingested']}",
            f"  After Dedup:     {stats['records_after_dedup']}",
            f"  Unique Owners:   {stats['unique_owners']}",
            f"  Records Scored:  {stats['records_scored']}",
            f"  Errors:          {stats['errors']}",
            "",
            "  Source Breakdown:",
        ]
        for src, count in stats.get("source_breakdown", {}).items():
            lines.append(f"    {src}: {count}")

        if stats.get("missing_fields"):
            lines.append("")
            lines.append("  Missing Fields:")
            for field, count in stats["missing_fields"].items():
                lines.append(f"    {field}: {count} records")

        if self.records:
            lines.append("")
            lines.append("  Top 5 Leads:")
            for rec in self.records[:5]:
                lines.append(
                    f"    Score {rec.get('total_score', 0):3d} | "
                    f"{rec.get('owner_name', 'N/A')[:30]:30s} | "
                    f"{rec.get('site_addr', 'N/A')[:30]:30s} | "
                    f"${rec.get('assessed_value', 0) or 0:>12,.0f}"
                )
        lines.append("=" * 66)

        report = "\n".join(lines)
        logger.info(report)
        print(report)
