#!/usr/bin/env python3
"""
Lead Aggregator CLI

Commands:
  init-db          Initialize the database
  set-region       Set/switch the active region
  run-ingestion    Run the full pipeline
  show-top-leads   Display top scored leads
  export-leads     Export leads to CSV or JSON
  show-stats       Show run statistics
"""

import os
import sys
import logging
import click
from datetime import datetime
from tabulate import tabulate

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import init_db, get_session
from models import Region, Property, Owner, LeadScore, RunLog
from pipeline import Pipeline
from modules.exporter import export_csv, export_json

# Default config path
DEFAULT_REGION_CONFIG = "config/regions/fort_myers.yaml"
STATE_FILE = ".active_region"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/pipeline.log", mode="a"),
    ],
)
logger = logging.getLogger("cli")


def _ensure_log_dir():
    os.makedirs("logs", exist_ok=True)
    os.makedirs("exports", exist_ok=True)
    os.makedirs("data", exist_ok=True)


def _get_active_region() -> str:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return f.read().strip()
    return DEFAULT_REGION_CONFIG


def _set_active_region(path: str):
    with open(STATE_FILE, "w") as f:
        f.write(path)


@click.group()
def cli():
    """Lead Aggregator: Property owner lead generation system."""
    _ensure_log_dir()


@cli.command("init-db")
def cmd_init_db():
    """Initialize the database (create all tables)."""
    engine = init_db()
    click.echo(f"Database initialized: {engine.url}")


@cli.command("set-region")
@click.option("--config", "-c", required=True, help="Path to region YAML config")
def cmd_set_region(config):
    """Set the active region for pipeline operations."""
    if not os.path.exists(config):
        click.echo(f"Error: Config file not found: {config}", err=True)
        sys.exit(1)
    _set_active_region(config)
    click.echo(f"Active region set to: {config}")


@cli.command("run-ingestion")
@click.option("--config", "-c", default=None, help="Region config (overrides active region)")
@click.option("--skip-sunbiz/--with-sunbiz", default=True, help="Skip Sunbiz lookups (default: skip)")
@click.option("--skip-enrichment/--with-enrichment", default=True, help="Skip enrichment (default: skip)")
def cmd_run_ingestion(config, skip_sunbiz, skip_enrichment):
    """Run the full ingestion pipeline for the active region."""
    config_path = config or _get_active_region()
    if not os.path.exists(config_path):
        click.echo(f"Error: Config not found: {config_path}", err=True)
        click.echo("Run: python cli.py set-region --config config/regions/fort_myers.yaml")
        sys.exit(1)

    click.echo(f"Running pipeline with config: {config_path}")
    click.echo(f"  Sunbiz: {'SKIP' if skip_sunbiz else 'ENABLED'}")
    click.echo(f"  Enrichment: {'SKIP' if skip_enrichment else 'ENABLED'}")

    pipe = Pipeline(config_path)
    records = pipe.run(skip_sunbiz=skip_sunbiz, skip_enrichment=skip_enrichment)
    click.echo(f"\nPipeline complete. {len(records)} leads processed.")


@cli.command("show-top-leads")
@click.option("--limit", "-n", default=20, help="Number of leads to show")
@click.option("--min-score", default=0, help="Minimum lead score filter")
@click.option("--type", "prop_type", default=None, help="Filter by property type")
@click.option("--absentee-only", is_flag=True, help="Show only absentee owners")
def cmd_show_top_leads(limit, min_score, prop_type, absentee_only):
    """Display top scored leads from the database."""
    session = get_session()

    query = (
        session.query(Property, Owner, LeadScore)
        .join(LeadScore, LeadScore.property_id == Property.id)
        .join(
            # Join through OwnerProperty junction
            Property.owner_links
        )
        .join(Owner)
        .filter(LeadScore.total_score >= min_score)
        .order_by(LeadScore.total_score.desc())
    )

    if prop_type:
        query = query.filter(Property.property_type.ilike(f"%{prop_type}%"))
    if absentee_only:
        query = query.filter(Property.is_absentee == True)

    results = query.limit(limit).all()

    if not results:
        click.echo("No leads found. Run 'python cli.py run-ingestion' first.")
        session.close()
        return

    table = []
    for prop, owner, score in results:
        table.append([
            score.total_score,
            (owner.full_name or "")[:35],
            (prop.site_address_line1 or "")[:30],
            prop.site_city or "",
            prop.property_type or "",
            f"${prop.assessed_value:,.0f}" if prop.assessed_value else "N/A",
            "Y" if prop.is_absentee else "N",
            owner.property_count or 1,
        ])

    headers = ["Score", "Owner", "Property Address", "City", "Type",
               "Assessed Val", "Absentee", "Props"]
    click.echo(tabulate(table, headers=headers, tablefmt="grid"))
    click.echo(f"\nShowing {len(results)} leads (min score: {min_score})")
    session.close()


@cli.command("export-leads")
@click.option("--format", "fmt", type=click.Choice(["csv", "json", "both"]), default="csv")
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--min-score", default=0, help="Minimum lead score to export")
@click.option("--limit", "-n", default=None, type=int, help="Max records to export")
def cmd_export_leads(fmt, output, min_score, limit):
    """Export leads to CSV and/or JSON."""
    config_path = _get_active_region()
    if not os.path.exists(config_path):
        click.echo("No active region. Run set-region first.", err=True)
        sys.exit(1)

    # Re-run pipeline to get fresh data (or load from DB)
    pipe = Pipeline(config_path)
    region_name = pipe.region_config.get("name", "Unknown")

    # Load from database instead of re-running
    session = get_session()
    slug = pipe.region_config.get("slug", "")
    region = session.query(Region).filter_by(slug=slug).first()

    if not region:
        click.echo("Region not found in DB. Run ingestion first.", err=True)
        session.close()
        sys.exit(1)

    from sqlalchemy.orm import joinedload

    props = (
        session.query(Property)
        .filter(Property.region_id == region.id)
        .join(LeadScore)
        .filter(LeadScore.total_score >= min_score)
        .order_by(LeadScore.total_score.desc())
        .all()
    )

    if limit:
        props = props[:limit]

    # Convert DB objects back to dicts for exporter
    records = []
    for prop in props:
        score = prop.lead_score
        owner = prop.owner_links[0].owner if prop.owner_links else None
        rec = {
            "parcel_id": prop.parcel_id,
            "site_addr": prop.site_address_line1,
            "site_city": prop.site_city,
            "site_state": prop.site_state,
            "site_zip": prop.site_zip,
            "property_type": prop.property_type,
            "land_use_code": prop.land_use_code,
            "assessed_value": float(prop.assessed_value) if prop.assessed_value else None,
            "taxable_value": float(prop.taxable_value) if prop.taxable_value else None,
            "last_sale_date": prop.last_sale_date,
            "last_sale_price": float(prop.last_sale_price) if prop.last_sale_price else None,
            "year_built": prop.year_built,
            "total_sqft": prop.total_sqft,
            "units": prop.units,
            "owner_name": owner.full_name if owner else "",
            "is_entity": owner.is_entity if owner else False,
            "owner_addr1": owner.mail_address_line1 if owner else "",
            "owner_city": owner.mail_city if owner else "",
            "owner_state": owner.mail_state if owner else "",
            "owner_zip": owner.mail_zip if owner else "",
            "is_absentee": prop.is_absentee,
            "is_multi_property_owner": owner.is_multi_property_owner if owner else False,
            "property_count": owner.property_count if owner else 1,
            "is_recently_purchased": prop.is_recently_purchased,
            "is_tax_delinquent": prop.is_tax_delinquent,
            "total_score": score.total_score if score else 0,
            "absentee_score": score.absentee_score if score else 0,
            "multi_property_score": score.multi_property_score if score else 0,
            "equity_score": score.equity_score if score else 0,
            "tax_delinquent_score": score.tax_delinquent_score if score else 0,
            "commercial_score": score.commercial_score if score else 0,
            "contact_reachable_score": score.contact_reachable_score if score else 0,
            "recent_purchase_score": score.recent_purchase_score if score else 0,
            "long_hold_score": score.long_hold_score if score else 0,
            "permit_score": score.permit_score if score else 0,
            "score_reasons": score.score_reasons if score else [],
            "source": prop.source,
            "sunbiz_doc_number": owner.sunbiz_doc_number if owner else None,
            "region_slug": slug,
        }
        records.append(rec)

    session.close()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt in ("csv", "both"):
        csv_path = output or f"exports/leads_{slug}_{timestamp}.csv"
        count = export_csv(records, csv_path, region_name)
        click.echo(f"Exported {count} leads to: {csv_path}")

    if fmt in ("json", "both"):
        json_path = output if fmt == "json" else f"exports/leads_{slug}_{timestamp}.json"
        count = export_json(records, json_path, region_name)
        click.echo(f"Exported {count} leads to: {json_path}")


@cli.command("show-stats")
def cmd_show_stats():
    """Show recent pipeline run statistics."""
    session = get_session()
    runs = session.query(RunLog).order_by(RunLog.started_at.desc()).limit(10).all()

    if not runs:
        click.echo("No pipeline runs found.")
        session.close()
        return

    table = []
    for run in runs:
        duration = ""
        if run.finished_at and run.started_at:
            duration = f"{(run.finished_at - run.started_at).total_seconds():.1f}s"
        table.append([
            run.region_slug,
            run.status,
            run.started_at.strftime("%Y-%m-%d %H:%M") if run.started_at else "",
            duration,
            run.records_ingested,
            run.records_scored,
            run.records_deduped,
            run.errors_count,
        ])

    headers = ["Region", "Status", "Started", "Duration", "Ingested",
               "Scored", "Deduped", "Errors"]
    click.echo(tabulate(table, headers=headers, tablefmt="grid"))
    session.close()


@cli.command("list-regions")
def cmd_list_regions():
    """List all configured regions."""
    session = get_session()
    regions = session.query(Region).all()
    if not regions:
        click.echo("No regions found. Run ingestion first.")
    else:
        table = []
        for r in regions:
            table.append([r.slug, r.name, r.county, r.state, "Active" if r.is_active else "Inactive"])
        click.echo(tabulate(table, headers=["Slug", "Name", "County", "State", "Status"], tablefmt="grid"))
    session.close()


if __name__ == "__main__":
    cli()
