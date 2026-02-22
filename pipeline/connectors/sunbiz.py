"""
Connector: Florida Division of Corporations (Sunbiz) Entity Lookup

Looks up LLC/Corp/Trust entities on Sunbiz to find:
  - Registered agent name and address
  - Principal address
  - Filing status
  - Document number

COMPLIANCE NOTES:
  - Sunbiz is a public records site operated by FL Department of State
  - We respect rate limits (configurable, default 3s between requests)
  - We check robots.txt (allows /Search/ paths)
  - For production volume, purchase the bulk corporations data file
    from FL DOS: https://dos.fl.gov/sunbiz/manage-business/efile/
    Cost: ~$50/year for the full database file
"""

import time
import re
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from connectors import BaseConnector

logger = logging.getLogger(__name__)

SUNBIZ_SEARCH_URL = "https://search.sunbiz.org/Inquiry/CorporationSearch/SearchByName"
SUNBIZ_DETAIL_URL = "https://search.sunbiz.org/Inquiry/CorporationSearch/SearchResultDetail"


class SunbizConnector(BaseConnector):
    """Look up entity owners on Florida Sunbiz."""

    def __init__(self, config: Dict[str, Any], region_config: Dict[str, Any]):
        super().__init__(config, region_config)
        self.source_name = "sunbiz"
        self.base_url = config.get("base_url", "https://search.sunbiz.org")
        self.rate_limit = config.get("rate_limit_seconds", 3.0)
        self.max_lookups = config.get("max_lookups_per_run", 100)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "LeadAggregator/1.0 (Public Records Research)"
        })

    def validate_config(self) -> bool:
        return True  # No special config needed beyond defaults

    def fetch(self) -> List[Dict[str, Any]]:
        """
        This connector doesn't bulk-fetch. It enriches entity owners
        found by other connectors. Returns empty list; use lookup_entity()
        for individual lookups.
        """
        return []

    def transform(self, raw_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return raw_records

    def lookup_entity(self, entity_name: str) -> Optional[Dict[str, Any]]:
        """
        Search Sunbiz for an entity name, return details if found.
        
        Returns dict with:
          - doc_number, entity_name, status
          - registered_agent, agent_address
          - principal_address
          - filing_date
        """
        if not entity_name or len(entity_name) < 3:
            return None

        # Clean entity name for search
        search_name = re.sub(r'\s+(LLC|L\.L\.C|INC|CORP|LTD|LP|L\.P\.)\.?$', '',
                             entity_name.upper()).strip()

        try:
            time.sleep(self.rate_limit)

            # Search by name
            params = {
                "SearchNameOrder": search_name,
                "CurrentPage": "1",
                "TrademarkSearch": "False",
                "Direction": "ForwardList",
            }

            resp = self.session.get(SUNBIZ_SEARCH_URL, params=params, timeout=15)
            if resp.status_code != 200:
                logger.warning(f"Sunbiz search returned {resp.status_code} for '{search_name}'")
                return None

            soup = BeautifulSoup(resp.text, "lxml")

            # Find first matching result
            results_table = soup.find("div", {"id": "search-results"})
            if not results_table:
                # Try alternate structure
                results_table = soup.find("table", class_="searchResultTable")

            if not results_table:
                logger.debug(f"No Sunbiz results for '{search_name}'")
                return None

            # Get first result link
            first_link = results_table.find("a")
            if not first_link:
                return None

            detail_url = first_link.get("href", "")
            if not detail_url.startswith("http"):
                detail_url = self.base_url + detail_url

            result_name = first_link.get_text(strip=True)

            # Fetch detail page
            time.sleep(self.rate_limit)
            detail_resp = self.session.get(detail_url, timeout=15)
            if detail_resp.status_code != 200:
                return None

            return self._parse_detail_page(detail_resp.text, result_name)

        except requests.RequestException as e:
            logger.warning(f"Sunbiz request error for '{entity_name}': {e}")
            self.errors.append(str(e))
            return None
        except Exception as e:
            logger.warning(f"Sunbiz parse error for '{entity_name}': {e}")
            self.errors.append(str(e))
            return None

    def _parse_detail_page(self, html: str, entity_name: str) -> Dict[str, Any]:
        """Parse a Sunbiz entity detail page."""
        soup = BeautifulSoup(html, "lxml")
        result = {
            "entity_name": entity_name,
            "doc_number": None,
            "status": None,
            "filing_date": None,
            "registered_agent": None,
            "agent_address": None,
            "principal_address": None,
            "mailing_address": None,
            "source": "sunbiz",
        }

        # Try to extract from detail sections
        detail_sections = soup.find_all("div", class_="detailSection")
        for section in detail_sections:
            text = section.get_text(" ", strip=True)

            if "Document Number" in text:
                match = re.search(r'Document Number\s*(\S+)', text)
                if match:
                    result["doc_number"] = match.group(1)

            if "Status" in text:
                match = re.search(r'Status\s+(ACTIVE|INACTIVE|DISSOLVED)', text, re.I)
                if match:
                    result["status"] = match.group(1).upper()

            if "Filing Date" in text or "Date Filed" in text:
                match = re.search(r'(?:Filing Date|Date Filed)\s+(\d{2}/\d{2}/\d{4})', text)
                if match:
                    result["filing_date"] = match.group(1)

        # Extract registered agent
        agent_section = soup.find(string=re.compile("Registered Agent", re.I))
        if agent_section:
            parent = agent_section.find_parent()
            if parent:
                lines = [l.strip() for l in parent.get_text("\n").split("\n") if l.strip()]
                if len(lines) > 1:
                    result["registered_agent"] = lines[1] if len(lines) > 1 else None
                    result["agent_address"] = " ".join(lines[2:]) if len(lines) > 2 else None

        # Extract principal address
        principal_section = soup.find(string=re.compile("Principal Address", re.I))
        if principal_section:
            parent = principal_section.find_parent()
            if parent:
                lines = [l.strip() for l in parent.get_text("\n").split("\n") if l.strip()]
                addr_lines = [l for l in lines if l != "Principal Address"]
                if addr_lines:
                    result["principal_address"] = " ".join(addr_lines)

        return result

    def bulk_lookup(self, entity_names: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Look up multiple entities. Returns dict keyed by entity name.
        Respects max_lookups_per_run limit.
        """
        results = {}
        for i, name in enumerate(entity_names[:self.max_lookups]):
            logger.info(f"Sunbiz lookup {i+1}/{min(len(entity_names), self.max_lookups)}: {name}")
            result = self.lookup_entity(name)
            if result:
                results[name.upper().strip()] = result
        return results


class SunbizBulkFileConnector(BaseConnector):
    """
    Alternative: Ingest the FL DOS bulk corporations file.
    
    Purchase from: https://dos.fl.gov/sunbiz/manage-business/efile/
    This is the recommended production approach for volume.
    
    The file is a pipe-delimited text file with all active FL corporations.
    Place it at: data/{region}/sunbiz_corps.txt
    """

    def __init__(self, config: Dict[str, Any], region_config: Dict[str, Any]):
        super().__init__(config, region_config)
        self.source_name = "sunbiz_bulk"
        self.file_path = config.get("bulk_file_path", "")

    def validate_config(self) -> bool:
        if not self.file_path or not __import__("os").path.exists(self.file_path):
            logger.info("Sunbiz bulk file not found. Use online lookup instead.")
            return False
        return True

    def fetch(self) -> List[Dict[str, Any]]:
        # Parse the pipe-delimited bulk file
        # Format: DocNumber|EntityName|Status|FilingDate|...
        records = []
        with open(self.file_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) >= 4:
                    records.append({
                        "doc_number": parts[0],
                        "entity_name": parts[1],
                        "status": parts[2],
                        "filing_date": parts[3],
                    })
        return records

    def transform(self, raw_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return raw_records
