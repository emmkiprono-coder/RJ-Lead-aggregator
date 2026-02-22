"""
Exporter Module

Produces CRM-ready output in:
  1. CSV format (for import into any CRM)
  2. JSON format (structured payload for API integrations)

Includes:
  - Compliance headers/notes
  - Source attribution
  - Freshness timestamps
"""

import csv
import json
import logging
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# CSV columns in export order
CSV_COLUMNS = [
    "lead_score",
    "score_reasons",
    "parcel_id",
    "property_address",
    "property_city",
    "property_state",
    "property_zip",
    "property_type",
    "land_use_code",
    "assessed_value",
    "taxable_value",
    "last_sale_date",
    "last_sale_price",
    "year_built",
    "total_sqft",
    "units",
    "owner_name",
    "owner_type",
    "owner_mailing_address",
    "owner_mailing_city",
    "owner_mailing_state",
    "owner_mailing_zip",
    "is_absentee",
    "is_multi_property_owner",
    "property_count",
    "is_recently_purchased",
    "is_tax_delinquent",
    "emails",
    "email_confidence",
    "phones",
    "phone_confidence",
    "data_source",
    "ingested_at",
]

COMPLIANCE_HEADER = """# COMPLIANCE NOTICE
# This data is aggregated from public records and licensed data sources.
# CAN-SPAM: Do not send unsolicited commercial email without consent. Include unsubscribe mechanism.
# TCPA: Do not call/text numbers on the DNC list without express consent.
# Use this data responsibly and in compliance with all applicable laws.
# Generated: {timestamp}
# Region: {region}
"""


def _serialize_value(val: Any) -> str:
    """Convert a value to string for CSV export."""
    if val is None:
        return ""
    if isinstance(val, bool):
        return "Y" if val else "N"
    if isinstance(val, date):
        return val.isoformat()
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, list):
        return "; ".join(str(v) for v in val)
    if isinstance(val, float):
        if val == int(val):
            return str(int(val))
        return f"{val:.2f}"
    return str(val)


def record_to_csv_row(rec: Dict[str, Any]) -> Dict[str, str]:
    """Convert an internal record dict to a flat CSV row."""
    return {
        "lead_score": _serialize_value(rec.get("total_score", 0)),
        "score_reasons": _serialize_value(rec.get("score_reasons", [])),
        "parcel_id": _serialize_value(rec.get("parcel_id")),
        "property_address": _serialize_value(rec.get("site_addr")),
        "property_city": _serialize_value(rec.get("site_city")),
        "property_state": _serialize_value(rec.get("site_state")),
        "property_zip": _serialize_value(rec.get("site_zip")),
        "property_type": _serialize_value(rec.get("property_type")),
        "land_use_code": _serialize_value(rec.get("land_use_code")),
        "assessed_value": _serialize_value(rec.get("assessed_value")),
        "taxable_value": _serialize_value(rec.get("taxable_value")),
        "last_sale_date": _serialize_value(rec.get("last_sale_date")),
        "last_sale_price": _serialize_value(rec.get("last_sale_price")),
        "year_built": _serialize_value(rec.get("year_built")),
        "total_sqft": _serialize_value(rec.get("total_sqft")),
        "units": _serialize_value(rec.get("units")),
        "owner_name": _serialize_value(rec.get("owner_name")),
        "owner_type": "Entity" if rec.get("is_entity") else "Individual",
        "owner_mailing_address": _serialize_value(rec.get("owner_addr1")),
        "owner_mailing_city": _serialize_value(rec.get("owner_city")),
        "owner_mailing_state": _serialize_value(rec.get("owner_state")),
        "owner_mailing_zip": _serialize_value(rec.get("owner_zip")),
        "is_absentee": _serialize_value(rec.get("is_absentee")),
        "is_multi_property_owner": _serialize_value(rec.get("is_multi_property_owner")),
        "property_count": _serialize_value(rec.get("property_count", 1)),
        "is_recently_purchased": _serialize_value(rec.get("is_recently_purchased")),
        "is_tax_delinquent": _serialize_value(rec.get("is_tax_delinquent")),
        "emails": "",  # Filled by enrichment
        "email_confidence": "",
        "phones": "",
        "phone_confidence": "",
        "data_source": _serialize_value(rec.get("source")),
        "ingested_at": datetime.now().isoformat(),
    }


def record_to_crm_json(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Convert an internal record to CRM-ready JSON payload."""
    return {
        "lead": {
            "score": rec.get("total_score", 0),
            "score_breakdown": {
                "absentee": rec.get("absentee_score", 0),
                "multi_property": rec.get("multi_property_score", 0),
                "equity": rec.get("equity_score", 0),
                "tax_delinquent": rec.get("tax_delinquent_score", 0),
                "commercial": rec.get("commercial_score", 0),
                "contact_reachable": rec.get("contact_reachable_score", 0),
                "recent_purchase": rec.get("recent_purchase_score", 0),
                "long_hold": rec.get("long_hold_score", 0),
                "permits": rec.get("permit_score", 0),
            },
            "score_reasons": rec.get("score_reasons", []),
        },
        "property": {
            "parcel_id": rec.get("parcel_id"),
            "address": {
                "line1": rec.get("site_addr"),
                "city": rec.get("site_city"),
                "state": rec.get("site_state"),
                "zip": rec.get("site_zip"),
            },
            "type": rec.get("property_type"),
            "land_use_code": rec.get("land_use_code"),
            "assessed_value": rec.get("assessed_value"),
            "taxable_value": rec.get("taxable_value"),
            "last_sale": {
                "date": str(rec.get("last_sale_date", "")),
                "price": rec.get("last_sale_price"),
            },
            "year_built": rec.get("year_built"),
            "total_sqft": rec.get("total_sqft"),
            "units": rec.get("units"),
        },
        "owner": {
            "name": rec.get("owner_name"),
            "type": "entity" if rec.get("is_entity") else "individual",
            "mailing_address": {
                "line1": rec.get("owner_addr1"),
                "line2": rec.get("owner_addr2", ""),
                "city": rec.get("owner_city"),
                "state": rec.get("owner_state"),
                "zip": rec.get("owner_zip"),
            },
            "property_count": rec.get("property_count", 1),
            "sunbiz_doc_number": rec.get("sunbiz_doc_number"),
        },
        "contacts": {
            "emails": [],  # Filled by enrichment
            "phones": [],
        },
        "flags": {
            "is_absentee": rec.get("is_absentee", False),
            "is_multi_property_owner": rec.get("is_multi_property_owner", False),
            "is_investor": rec.get("is_investor", False),
            "is_recently_purchased": rec.get("is_recently_purchased", False),
            "is_tax_delinquent": rec.get("is_tax_delinquent", False),
            "has_recent_permits": rec.get("has_recent_permits", False),
        },
        "metadata": {
            "source": rec.get("source"),
            "ingested_at": datetime.now().isoformat(),
            "region": rec.get("region_slug", ""),
        },
        "compliance": {
            "can_spam_note": "Emails from public records. Obtain consent before commercial email.",
            "tcpa_note": "Check DNC registry. Obtain express consent before calling/texting.",
        },
    }


def export_csv(records: List[Dict[str, Any]], output_path: str,
               region_name: str = "Unknown") -> int:
    """Export leads to CSV file."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        # Write compliance header as comments
        header = COMPLIANCE_HEADER.format(
            timestamp=datetime.now().isoformat(),
            region=region_name,
        )
        f.write(header)

        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for rec in records:
            row = record_to_csv_row(rec)
            writer.writerow(row)

    logger.info(f"Exported {len(records)} leads to CSV: {output_path}")
    return len(records)


def export_json(records: List[Dict[str, Any]], output_path: str,
                region_name: str = "Unknown") -> int:
    """Export leads to JSON (CRM import format)."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "metadata": {
            "export_timestamp": datetime.now().isoformat(),
            "region": region_name,
            "total_leads": len(records),
            "compliance": {
                "can_spam": "Emails from public records / licensed sources. Include unsubscribe.",
                "tcpa": "Check DNC registry. Obtain express consent before calling/texting.",
            },
        },
        "leads": [record_to_crm_json(rec) for rec in records],
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)

    logger.info(f"Exported {len(records)} leads to JSON: {output_path}")
    return len(records)
