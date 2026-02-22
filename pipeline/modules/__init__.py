"""
Normalization + Deduplication Module

Handles:
  1. USPS-style address normalization
  2. Owner name normalization
  3. Entity resolution (fuzzy matching to merge same owner across records)
  4. Property deduplication (same parcel from multiple sources)
"""

import re
import logging
from typing import List, Dict, Any, Tuple, Optional

try:
    import usaddress
    HAS_USADDRESS = True
except ImportError:
    HAS_USADDRESS = False

from rapidfuzz import fuzz, process

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Address normalization
# --------------------------------------------------------------------------

# USPS standard abbreviations
STREET_ABBREVS = {
    "AVENUE": "AVE", "AV": "AVE",
    "BOULEVARD": "BLVD", "BOUL": "BLVD",
    "CIRCLE": "CIR", "CRCL": "CIR",
    "COURT": "CT",
    "DRIVE": "DR",
    "EXPRESSWAY": "EXPY",
    "HIGHWAY": "HWY",
    "LANE": "LN",
    "PARKWAY": "PKWY", "PARKWY": "PKWY",
    "PLACE": "PL",
    "ROAD": "RD",
    "STREET": "ST", "STR": "ST",
    "TERRACE": "TER",
    "TRAIL": "TRL",
    "WAY": "WAY",
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
    "NORTHEAST": "NE", "NORTHWEST": "NW",
    "SOUTHEAST": "SE", "SOUTHWEST": "SW",
    "APARTMENT": "APT", "SUITE": "STE", "UNIT": "UNIT",
    "BUILDING": "BLDG", "FLOOR": "FL",
}

# State name to abbreviation
STATE_ABBREVS = {
    "FLORIDA": "FL", "ILLINOIS": "IL", "CALIFORNIA": "CA", "TEXAS": "TX",
    "NEW YORK": "NY", "OHIO": "OH", "GEORGIA": "GA", "NORTH CAROLINA": "NC",
    "WISCONSIN": "WI", "ALABAMA": "AL", "SOUTH CAROLINA": "SC",
}


def normalize_address(addr_line: str, city: str = "", state: str = "",
                       zip_code: str = "") -> str:
    """
    Normalize an address to USPS-like standard form.
    
    Steps:
      1. Uppercase
      2. Remove punctuation (except #)
      3. Standardize directionals and suffixes
      4. Standardize unit designators
      5. Normalize whitespace
      6. Append city/state/zip
    """
    if not addr_line:
        return ""

    result = addr_line.upper().strip()

    # Remove periods, commas (keep #)
    result = re.sub(r'[.,]', '', result)

    # Standardize multiple spaces
    result = re.sub(r'\s+', ' ', result)

    # Replace full words with USPS abbreviations
    words = result.split()
    normalized_words = []
    for w in words:
        normalized_words.append(STREET_ABBREVS.get(w, w))
    result = " ".join(normalized_words)

    # Normalize state
    state_upper = state.upper().strip() if state else ""
    state_abbrev = STATE_ABBREVS.get(state_upper, state_upper)
    if len(state_abbrev) > 2:
        state_abbrev = STATE_ABBREVS.get(state_abbrev, state_abbrev[:2])

    # Normalize zip (first 5 digits)
    zip_clean = re.sub(r'[^0-9]', '', str(zip_code or ""))[:5]

    # Build full normalized address
    parts = [result]
    if city:
        parts.append(city.upper().strip())
    if state_abbrev:
        parts.append(state_abbrev)
    if zip_clean:
        parts.append(zip_clean)

    return ", ".join(parts) if len(parts) > 1 else result


def normalize_address_line_only(addr_line: str) -> str:
    """Normalize just the street address line."""
    if not addr_line:
        return ""
    result = addr_line.upper().strip()
    result = re.sub(r'[.,]', '', result)
    result = re.sub(r'\s+', ' ', result)
    words = result.split()
    return " ".join(STREET_ABBREVS.get(w, w) for w in words)


# --------------------------------------------------------------------------
# Owner name normalization
# --------------------------------------------------------------------------

def normalize_owner_name(name: str) -> str:
    """
    Normalize an owner name for matching:
      - Uppercase
      - Remove punctuation
      - Standardize suffixes (JR, SR, III, etc.)
      - Remove common noise words
      - Handle "LASTNAME FIRSTNAME" format
    """
    if not name:
        return ""

    result = name.upper().strip()

    # Remove punctuation
    result = re.sub(r'[.,\-\'\"()]', ' ', result)

    # Standardize ET AL / ETAL
    result = re.sub(r'\bET\s*AL\b', 'ETAL', result)

    # Remove common noise
    result = re.sub(r'\b(TRUSTEE|AS TRUSTEE|TRS|TR)\b', 'TRUSTEE', result)
    result = re.sub(r'\b(CO-TRUSTEE|COTRUSTEE)\b', 'COTRUSTEE', result)

    # Normalize whitespace
    result = re.sub(r'\s+', ' ', result).strip()

    return result


def split_owner_name(name: str) -> Dict[str, str]:
    """
    Split owner name into components.
    Handles formats:
      - "LASTNAME FIRSTNAME MI"
      - "FIRSTNAME LASTNAME"
      - "LASTNAME, FIRSTNAME"
      - "ENTITY NAME LLC"
    """
    result = {"full_name": name, "first_name": "", "last_name": ""}

    if not name:
        return result

    clean = name.strip()

    # Check if entity
    entity_indicators = [
        "LLC", "L.L.C", "INC", "CORP", "LTD", "LP", "L.P.",
        "TRUST", "PARTNERSHIP", "ASSOC", "FOUNDATION", "ESTATE",
        "COMPANY", "CO.", "GROUP", "HOLDINGS", "HOA",
    ]
    upper = clean.upper()
    if any(ind in upper for ind in entity_indicators):
        result["last_name"] = clean
        return result

    # Try comma-separated: "LASTNAME, FIRSTNAME"
    if "," in clean:
        parts = clean.split(",", 1)
        result["last_name"] = parts[0].strip()
        result["first_name"] = parts[1].strip().split()[0] if parts[1].strip() else ""
        return result

    # Try "LASTNAME FIRSTNAME" (assessor format, all caps)
    parts = clean.split()
    if len(parts) >= 2:
        # Heuristic: if all caps, assume LASTNAME FIRSTNAME format
        if clean == clean.upper():
            result["last_name"] = parts[0]
            result["first_name"] = parts[1]
        else:
            result["first_name"] = parts[0]
            result["last_name"] = parts[-1]
    elif len(parts) == 1:
        result["last_name"] = parts[0]

    return result


# --------------------------------------------------------------------------
# Entity Resolution / Deduplication
# --------------------------------------------------------------------------

class EntityResolver:
    """
    Resolves and deduplicates owner entities across records.
    
    Strategy:
      1. Exact normalized name match (cheap, high confidence)
      2. Fuzzy name match with address confirmation (moderate confidence)
      3. Within-parcel dedup (same parcel_id from multiple sources)
    """

    def __init__(self, fuzzy_threshold: int = 88):
        self.fuzzy_threshold = fuzzy_threshold
        self.name_index: Dict[str, int] = {}  # normalized_name -> group_id
        self.groups: Dict[int, List[Dict]] = {}
        self.next_group_id = 0

    def resolve_owners(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group records by owner identity. Returns records with added
        'owner_group_id' and 'property_count' fields.
        """
        logger.info(f"Resolving entities across {len(records)} records...")

        # Phase 1: Exact name matching
        for rec in records:
            norm_name = normalize_owner_name(rec.get("owner_name", ""))
            rec["name_normalized"] = norm_name

            if norm_name in self.name_index:
                group_id = self.name_index[norm_name]
                rec["owner_group_id"] = group_id
                self.groups[group_id].append(rec)
            else:
                group_id = self.next_group_id
                self.next_group_id += 1
                self.name_index[norm_name] = group_id
                self.groups[group_id] = [rec]
                rec["owner_group_id"] = group_id

        # Phase 2: Fuzzy matching to merge near-duplicates
        names = list(self.name_index.keys())
        merged = set()

        for i, name_a in enumerate(names):
            if name_a in merged:
                continue
            for name_b in names[i+1:]:
                if name_b in merged:
                    continue
                score = fuzz.token_sort_ratio(name_a, name_b)
                if score >= self.fuzzy_threshold:
                    # Additional check: same mailing address?
                    group_a = self.groups[self.name_index[name_a]]
                    group_b = self.groups[self.name_index[name_b]]
                    if self._addresses_match(group_a[0], group_b[0]):
                        # Merge group_b into group_a
                        target_id = self.name_index[name_a]
                        source_id = self.name_index[name_b]
                        for rec in self.groups[source_id]:
                            rec["owner_group_id"] = target_id
                        self.groups[target_id].extend(self.groups[source_id])
                        del self.groups[source_id]
                        self.name_index[name_b] = target_id
                        merged.add(name_b)

        # Update property counts
        for group_id, group_records in self.groups.items():
            unique_parcels = set(r.get("parcel_id") for r in group_records)
            count = len(unique_parcels)
            for rec in group_records:
                rec["property_count"] = count
                rec["is_multi_property_owner"] = count > 1

        total_groups = len(self.groups)
        logger.info(f"Entity resolution: {len(records)} records -> {total_groups} unique owners")

        return records

    def _addresses_match(self, rec_a: Dict, rec_b: Dict) -> bool:
        """Check if two records have matching mailing addresses."""
        addr_a = normalize_address_line_only(rec_a.get("owner_addr1", ""))
        addr_b = normalize_address_line_only(rec_b.get("owner_addr1", ""))
        city_a = (rec_a.get("owner_city", "") or "").upper().strip()
        city_b = (rec_b.get("owner_city", "") or "").upper().strip()

        if not addr_a or not addr_b:
            return False

        return (
            fuzz.ratio(addr_a, addr_b) >= 90 and
            city_a == city_b
        )


def dedupe_properties(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Deduplicate properties by parcel_id. If same parcel from multiple
    sources, merge (prefer more complete record).
    """
    parcel_map: Dict[str, Dict] = {}

    for rec in records:
        pid = rec.get("parcel_id", "")
        if not pid:
            continue

        if pid not in parcel_map:
            parcel_map[pid] = rec
        else:
            # Merge: fill in missing fields from new record
            existing = parcel_map[pid]
            for key, val in rec.items():
                if key == "raw_data":
                    continue
                if val is not None and (existing.get(key) is None or existing.get(key) == ""):
                    existing[key] = val

    deduped = list(parcel_map.values())
    removed = len(records) - len(deduped)
    if removed > 0:
        logger.info(f"Property dedup: removed {removed} duplicate parcels")

    return deduped
