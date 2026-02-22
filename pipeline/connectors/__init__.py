"""
Base connector interface. All data source connectors must implement this.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime


class BaseConnector(ABC):
    """Abstract base class for all data source connectors."""

    def __init__(self, config: Dict[str, Any], region_config: Dict[str, Any]):
        self.config = config
        self.region_config = region_config
        self.source_name = self.__class__.__name__
        self.records_fetched = 0
        self.errors = []

    @abstractmethod
    def validate_config(self) -> bool:
        """Check that required config/files/credentials exist."""
        pass

    @abstractmethod
    def fetch(self) -> List[Dict[str, Any]]:
        """Fetch raw records from the source. Returns list of dicts."""
        pass

    @abstractmethod
    def transform(self, raw_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Transform raw records into the standard internal schema."""
        pass

    def run(self) -> List[Dict[str, Any]]:
        """Full extract-transform pipeline for this connector."""
        if not self.validate_config():
            raise ValueError(f"{self.source_name}: config validation failed")
        raw = self.fetch()
        self.records_fetched = len(raw)
        transformed = self.transform(raw)
        return transformed

    def get_stats(self) -> Dict[str, Any]:
        return {
            "source": self.source_name,
            "records_fetched": self.records_fetched,
            "errors": len(self.errors),
        }


class BaseEnrichmentConnector(ABC):
    """Interface for enrichment providers (email/phone lookup)."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.source_name = self.__class__.__name__

    @abstractmethod
    def enrich_owner(self, owner_name: str, address: Optional[str] = None,
                     city: Optional[str] = None, state: Optional[str] = None,
                     zip_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Look up contact info for an owner.
        Returns:
          {
            "emails": [{"value": "x@y.com", "confidence": 0.85, "source": "..."}],
            "phones": [{"value": "+12345678901", "confidence": 0.7, "source": "..."}],
          }
        """
        pass
