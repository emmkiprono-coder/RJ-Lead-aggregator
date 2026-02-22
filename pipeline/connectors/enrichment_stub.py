"""
Connector: Enrichment API Stub

This is a pluggable enrichment module for obtaining emails and phone numbers.
By default it is DISABLED and returns no data.

To use a real provider, implement BaseEnrichmentConnector with one of:
  - Melissa Data API (licensed, high quality)
  - SmartyStreets + FullContact
  - Clearbit (for business contacts)
  - BeenVerified API (licensed, not scraping)
  - Pipl API (licensed people search)
  - Your own data warehouse

Each provider module should:
  1. Accept owner name + address
  2. Return emails and phones with confidence scores
  3. Track source attribution
  4. Respect rate limits
  5. Handle API key from environment variables
"""

import os
import logging
from typing import Dict, Any, Optional

from connectors import BaseEnrichmentConnector

logger = logging.getLogger(__name__)


class EnrichmentStubConnector(BaseEnrichmentConnector):
    """
    Stub enrichment connector. Returns empty results.
    Replace with a real provider for production use.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.source_name = "enrichment_stub"
        self.api_key = os.environ.get(config.get("api_key_env", "ENRICHMENT_API_KEY"), "")

    def enrich_owner(self, owner_name: str, address: Optional[str] = None,
                     city: Optional[str] = None, state: Optional[str] = None,
                     zip_code: Optional[str] = None) -> Dict[str, Any]:
        """Stub: returns empty contacts. Replace with real API call."""
        logger.debug(f"Enrichment stub called for: {owner_name} (no-op)")
        return {
            "emails": [],
            "phones": [],
            "source": self.source_name,
        }


class MelissaDataConnector(BaseEnrichmentConnector):
    """
    Example: Melissa Data PersonatorConsumer API integration.
    Requires a licensed API key from melissa.com.
    
    API docs: https://www.melissa.com/developer/personator-consumer
    Endpoint: https://personator.melissadata.net/v3/WEB/ContactVerify/doContactVerify
    
    Set env: MELISSA_API_KEY=your_key_here
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.source_name = "melissa_data"
        self.api_key = os.environ.get("MELISSA_API_KEY", "")
        self.base_url = "https://personator.melissadata.net/v3/WEB/ContactVerify/doContactVerify"

    def enrich_owner(self, owner_name: str, address: Optional[str] = None,
                     city: Optional[str] = None, state: Optional[str] = None,
                     zip_code: Optional[str] = None) -> Dict[str, Any]:
        if not self.api_key:
            logger.warning("Melissa API key not set. Skipping enrichment.")
            return {"emails": [], "phones": [], "source": self.source_name}

        import requests

        # Split name (basic)
        parts = owner_name.split()
        first_name = parts[0] if parts else ""
        last_name = parts[-1] if len(parts) > 1 else ""

        params = {
            "id": self.api_key,
            "act": "Check,Verify,Append",
            "first": first_name,
            "last": last_name,
            "a1": address or "",
            "city": city or "",
            "state": state or "",
            "postal": zip_code or "",
            "ctry": "US",
            "cols": "GrpEmail,GrpPhone",
            "format": "json",
        }

        try:
            resp = requests.get(self.base_url, params=params, timeout=10)
            data = resp.json()
            records = data.get("Records", [{}])
            rec = records[0] if records else {}

            emails = []
            if rec.get("EmailAddress"):
                emails.append({
                    "value": rec["EmailAddress"],
                    "confidence": 0.7,
                    "source": "melissa_data",
                })

            phones = []
            if rec.get("Phone"):
                phones.append({
                    "value": rec["Phone"],
                    "confidence": 0.6,
                    "source": "melissa_data",
                })

            return {"emails": emails, "phones": phones, "source": "melissa_data"}

        except Exception as e:
            logger.warning(f"Melissa API error: {e}")
            return {"emails": [], "phones": [], "source": self.source_name}
