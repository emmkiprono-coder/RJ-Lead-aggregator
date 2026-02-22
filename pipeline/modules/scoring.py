"""
Lead Scoring Module

Produces a 0-100 score for each property-owner pair with explainable reasons.

Score Components:
  - Absentee owner:           +15  (mailing addr != property addr)
  - Multi-property owner:     +2 per additional property (max +20)
  - High equity proxy:        +15  (assessed > 1.5x last sale, or hold > 10yr)
  - Tax delinquent:           +10
  - Commercial zoning:        +5
  - Contact reachable:        +10 email, +10 phone (based on confidence)
  - Recently purchased:       +5   (within 12 months)
  - Long hold period:         +10  (owned > 10 years)
  - Recent permits:           +5
  
  Total cap: 100
"""

import logging
from datetime import date, datetime
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Scoring weights (configurable)
WEIGHTS = {
    "absentee": 15,
    "multi_property_per_extra": 2,
    "multi_property_max": 20,
    "high_equity": 15,
    "tax_delinquent": 10,
    "commercial": 5,
    "email_reachable": 10,
    "phone_reachable": 10,
    "recently_purchased": 5,
    "long_hold": 10,
    "recent_permits": 5,
}


def score_lead(record: Dict[str, Any],
               contacts: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """
    Score a single lead record.
    
    Args:
        record: Property + owner record dict
        contacts: List of contact dicts with 'type' and 'confidence'
    
    Returns:
        Dict with total_score, component scores, and reasons list
    """
    scores = {}
    reasons = []
    contacts = contacts or []

    # 1. Absentee owner
    if record.get("is_absentee"):
        scores["absentee_score"] = WEIGHTS["absentee"]
        reasons.append(f"Absentee owner (mailing address differs from property): +{WEIGHTS['absentee']}")
    else:
        scores["absentee_score"] = 0

    # 2. Multi-property owner
    prop_count = record.get("property_count", 1) or 1
    if prop_count > 1:
        extra = min((prop_count - 1) * WEIGHTS["multi_property_per_extra"],
                     WEIGHTS["multi_property_max"])
        scores["multi_property_score"] = extra
        reasons.append(f"Multi-property owner ({prop_count} properties): +{extra}")
    else:
        scores["multi_property_score"] = 0

    # 3. High equity proxy
    assessed = record.get("assessed_value") or 0
    sale_price = record.get("last_sale_price") or 0
    equity_score = 0
    if assessed > 0 and sale_price > 0 and assessed > sale_price * 1.5:
        equity_score = WEIGHTS["high_equity"]
        ratio = round(assessed / sale_price, 2)
        reasons.append(f"High equity proxy (assessed/sale ratio: {ratio}x): +{WEIGHTS['high_equity']}")
    scores["equity_score"] = equity_score

    # 4. Tax delinquent
    if record.get("is_tax_delinquent"):
        scores["tax_delinquent_score"] = WEIGHTS["tax_delinquent"]
        reasons.append(f"Tax delinquent flag: +{WEIGHTS['tax_delinquent']}")
    else:
        scores["tax_delinquent_score"] = 0

    # 5. Commercial zoning
    prop_type = (record.get("property_type") or "").lower()
    if "commercial" in prop_type or "industrial" in prop_type:
        scores["commercial_score"] = WEIGHTS["commercial"]
        reasons.append(f"Commercial/industrial property: +{WEIGHTS['commercial']}")
    else:
        scores["commercial_score"] = 0

    # 6. Contact reachable
    email_conf = max((c.get("confidence", 0) for c in contacts if c.get("type") == "email"), default=0)
    phone_conf = max((c.get("confidence", 0) for c in contacts if c.get("type") == "phone"), default=0)
    contact_score = 0
    if email_conf >= 0.5:
        contact_score += WEIGHTS["email_reachable"]
        reasons.append(f"Email available (confidence: {email_conf:.0%}): +{WEIGHTS['email_reachable']}")
    if phone_conf >= 0.5:
        contact_score += WEIGHTS["phone_reachable"]
        reasons.append(f"Phone available (confidence: {phone_conf:.0%}): +{WEIGHTS['phone_reachable']}")
    scores["contact_reachable_score"] = contact_score

    # 7. Recently purchased
    if record.get("is_recently_purchased"):
        scores["recent_purchase_score"] = WEIGHTS["recently_purchased"]
        reasons.append(f"Recently purchased (within 12 months): +{WEIGHTS['recently_purchased']}")
    else:
        scores["recent_purchase_score"] = 0

    # 8. Long hold period
    sale_date = record.get("last_sale_date")
    long_hold_score = 0
    if sale_date:
        if isinstance(sale_date, str):
            try:
                sale_date = datetime.strptime(sale_date, "%Y-%m-%d").date()
            except ValueError:
                sale_date = None
        if sale_date and (date.today() - sale_date).days > 3650:  # > 10 years
            long_hold_score = WEIGHTS["long_hold"]
            years = round((date.today() - sale_date).days / 365.25, 1)
            reasons.append(f"Long hold period ({years} years): +{WEIGHTS['long_hold']}")
    scores["long_hold_score"] = long_hold_score

    # 9. Recent permits
    if record.get("has_recent_permits"):
        scores["permit_score"] = WEIGHTS["recent_permits"]
        reasons.append(f"Recent permits on record: +{WEIGHTS['recent_permits']}")
    else:
        scores["permit_score"] = 0

    # Total (capped at 100)
    total = min(sum(scores.values()), 100)
    scores["total_score"] = total
    scores["score_reasons"] = reasons

    return scores


def score_all_leads(records: List[Dict[str, Any]],
                    contacts_by_owner: Optional[Dict[str, List[Dict]]] = None
                    ) -> List[Dict[str, Any]]:
    """
    Score all records and return them sorted by score descending.
    
    Args:
        records: List of property records
        contacts_by_owner: Dict mapping owner_name -> list of contact dicts
    """
    contacts_by_owner = contacts_by_owner or {}

    for rec in records:
        owner_name = (rec.get("owner_name") or "").upper().strip()
        contacts = contacts_by_owner.get(owner_name, [])
        score_result = score_lead(rec, contacts)
        rec.update(score_result)

    # Sort by total_score descending
    records.sort(key=lambda r: r.get("total_score", 0), reverse=True)

    scored_count = sum(1 for r in records if r.get("total_score", 0) > 0)
    avg_score = (sum(r.get("total_score", 0) for r in records) / len(records)) if records else 0
    logger.info(f"Scored {len(records)} leads. {scored_count} with score > 0. Avg: {avg_score:.1f}")

    return records
