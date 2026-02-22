"""
Connector: County Property Appraiser / Assessor Parcel CSV

Ingests bulk parcel data exported from the county property appraiser.
For Lee County (Fort Myers), data is downloaded from:
  https://www.leepa.org/Reports/GISData.aspx

This connector reads the CSV, applies column mapping from the region
config, and outputs standardized property + owner records.
"""

import os
import csv
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, date
import pandas as pd

from connectors import BaseConnector

logger = logging.getLogger(__name__)


# Common Lee County DOR (Department of Revenue) codes to property types
DOR_CODE_MAP = {
    "00": "vacant",
    "01": "residential_single_family",
    "02": "residential_mobile_home",
    "03": "residential_multi_family",
    "04": "residential_condo",
    "05": "residential_coop",
    "06": "residential_retirement",
    "07": "residential_misc",
    "08": "residential_multi_family",
    "09": "residential_undefined",
    "10": "commercial_vacant",
    "11": "commercial_store",
    "12": "commercial_mixed_use",
    "14": "commercial_supermarket",
    "16": "commercial_community_shop",
    "17": "commercial_office_1story",
    "18": "commercial_office_multi",
    "19": "commercial_professional",
    "20": "commercial_shopping_center",
    "21": "commercial_restaurant",
    "23": "commercial_financial",
    "27": "commercial_auto",
    "39": "commercial_hotel_motel",
    "48": "commercial_warehouse",
    "71": "institutional_church",
    "72": "institutional_private_school",
    "80": "institutional_hospital",
    "86": "government_county",
}


def classify_property_type(dor_code: str) -> str:
    """Map DOR code to a simplified property type."""
    if not dor_code:
        return "unknown"
    code = str(dor_code).zfill(2)[:2]
    mapped = DOR_CODE_MAP.get(code, None)
    if mapped:
        return mapped
    code_int = int(code) if code.isdigit() else -1
    if 0 <= code_int <= 9:
        return "residential"
    elif 10 <= code_int <= 39:
        return "commercial"
    elif 40 <= code_int <= 49:
        return "industrial"
    elif 50 <= code_int <= 69:
        return "agricultural"
    elif 70 <= code_int <= 79:
        return "institutional"
    elif 80 <= code_int <= 89:
        return "government"
    return "other"


def is_entity_name(name: str) -> bool:
    """Detect if an owner name is a business entity vs. individual."""
    if not name:
        return False
    indicators = [
        " LLC", " L.L.C", " INC", " CORP", " LTD", " LP", " L.P.",
        " TRUST", " TRUSTEE", " ETAL", " ET AL", " PARTNERSHIP",
        " ASSOC", " ASSOCIATION", " FOUNDATION", " ESTATE",
        " COMPANY", " CO.", " GROUP", " HOLDINGS", " VENTURES",
        " PROPERTIES", " REALTY", " INVESTMENTS", " CAPITAL",
        " MANAGEMENT", " MGMT", " ENTERPRISES", " DEVELOPMENT",
        " HOA", " HOMEOWNERS",
    ]
    upper = name.upper()
    return any(ind in upper for ind in indicators)


def parse_sale_date(val: Any) -> Optional[date]:
    """Try to parse various date formats from assessor data."""
    if pd.isna(val) or val is None or str(val).strip() == "":
        return None
    s = str(val).strip()
    for fmt in ["%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%Y%m%d", "%m/%d/%y"]:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def safe_float(val: Any) -> Optional[float]:
    if pd.isna(val) or val is None:
        return None
    try:
        return float(str(val).replace(",", "").replace("$", "").strip())
    except (ValueError, TypeError):
        return None


def safe_int(val: Any) -> Optional[int]:
    f = safe_float(val)
    return int(f) if f is not None else None


class ParcelCSVConnector(BaseConnector):
    """Ingest county assessor parcel data from CSV."""

    def __init__(self, config: Dict[str, Any], region_config: Dict[str, Any]):
        super().__init__(config, region_config)
        self.source_name = "parcel_csv"
        self.file_path = config.get("file_path", "")
        self.column_mapping = config.get("column_mapping", {})

    def validate_config(self) -> bool:
        if not self.file_path:
            logger.error("No file_path configured for parcel CSV connector")
            return False
        if not os.path.exists(self.file_path):
            logger.warning(
                f"Parcel CSV file not found: {self.file_path}. "
                f"Will generate sample data for demo."
            )
            return True  # We'll generate sample data
        return True

    def _generate_sample_data(self) -> List[Dict[str, Any]]:
        """Generate realistic sample data for Fort Myers demo."""
        logger.info("Generating sample parcel data for demo...")
        samples = [
            {"STRAP": "01-44-25-08-00001.0010", "OWN_NAME": "SMITH JOHN R",
             "OWN_ADDR1": "123 MAPLE DR", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33901",
             "SITUS_ADDR": "123 MAPLE DR", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33901",
             "DOR_CODE": "01", "JV": 285000, "TV": 260000, "SALE_DATE": "03/15/2019",
             "SALE_PRICE": 210000, "YEAR_BUILT": 1998, "TOT_LVG_AR": 1850, "UNITS": 1},
            {"STRAP": "01-44-25-08-00001.0020", "OWN_NAME": "GARCIA MARIA L",
             "OWN_ADDR1": "456 OAK BLVD", "OWN_CITY": "NAPLES", "OWN_STATE": "FL", "OWN_ZIP": "34102",
             "SITUS_ADDR": "789 PALM AVE", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33901",
             "DOR_CODE": "01", "JV": 345000, "TV": 310000, "SALE_DATE": "06/20/2015",
             "SALE_PRICE": 195000, "YEAR_BUILT": 1985, "TOT_LVG_AR": 2200, "UNITS": 1},
            {"STRAP": "02-44-25-09-00003.0010", "OWN_NAME": "GULF COAST PROPERTIES LLC",
             "OWN_ADDR1": "2200 FIRST ST STE 300", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33901",
             "SITUS_ADDR": "1500 COLONIAL BLVD", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33907",
             "DOR_CODE": "17", "JV": 1250000, "TV": 1100000, "SALE_DATE": "11/05/2020",
             "SALE_PRICE": 980000, "YEAR_BUILT": 2005, "TOT_LVG_AR": 8500, "UNITS": 1},
            {"STRAP": "02-44-25-09-00003.0020", "OWN_NAME": "GULF COAST PROPERTIES LLC",
             "OWN_ADDR1": "2200 FIRST ST STE 300", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33901",
             "SITUS_ADDR": "1520 COLONIAL BLVD", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33907",
             "DOR_CODE": "48", "JV": 890000, "TV": 820000, "SALE_DATE": "11/05/2020",
             "SALE_PRICE": 720000, "YEAR_BUILT": 2001, "TOT_LVG_AR": 12000, "UNITS": 1},
            {"STRAP": "03-44-25-10-00005.0010", "OWN_NAME": "JOHNSON WILLIAM T & JOHNSON CAROL A",
             "OWN_ADDR1": "9800 GLADIOLUS DR", "OWN_CITY": "CHICAGO", "OWN_STATE": "IL", "OWN_ZIP": "60614",
             "SITUS_ADDR": "9800 GLADIOLUS DR", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33908",
             "DOR_CODE": "04", "JV": 410000, "TV": 370000, "SALE_DATE": "08/12/2012",
             "SALE_PRICE": 175000, "YEAR_BUILT": 2007, "TOT_LVG_AR": 1600, "UNITS": 1},
            {"STRAP": "04-44-25-11-00006.0010", "OWN_NAME": "SUNSHINE INVESTMENT GROUP LLC",
             "OWN_ADDR1": "PO BOX 5001", "OWN_CITY": "MIAMI", "OWN_STATE": "FL", "OWN_ZIP": "33101",
             "SITUS_ADDR": "4400 CLEVELAND AVE", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33901",
             "DOR_CODE": "20", "JV": 3200000, "TV": 2950000, "SALE_DATE": "02/28/2018",
             "SALE_PRICE": 2400000, "YEAR_BUILT": 1995, "TOT_LVG_AR": 25000, "UNITS": 8},
            {"STRAP": "04-44-25-11-00006.0020", "OWN_NAME": "SUNSHINE INVESTMENT GROUP LLC",
             "OWN_ADDR1": "PO BOX 5001", "OWN_CITY": "MIAMI", "OWN_STATE": "FL", "OWN_ZIP": "33101",
             "SITUS_ADDR": "4410 CLEVELAND AVE", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33901",
             "DOR_CODE": "21", "JV": 580000, "TV": 540000, "SALE_DATE": "02/28/2018",
             "SALE_PRICE": 450000, "YEAR_BUILT": 1990, "TOT_LVG_AR": 3200, "UNITS": 1},
            {"STRAP": "04-44-25-11-00006.0030", "OWN_NAME": "SUNSHINE INVESTMENT GROUP LLC",
             "OWN_ADDR1": "PO BOX 5001", "OWN_CITY": "MIAMI", "OWN_STATE": "FL", "OWN_ZIP": "33101",
             "SITUS_ADDR": "4420 CLEVELAND AVE", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33901",
             "DOR_CODE": "08", "JV": 920000, "TV": 860000, "SALE_DATE": "09/15/2024",
             "SALE_PRICE": 850000, "YEAR_BUILT": 2010, "TOT_LVG_AR": 6800, "UNITS": 12},
            {"STRAP": "05-44-25-12-00007.0010", "OWN_NAME": "NGUYEN THI P",
             "OWN_ADDR1": "302 SE 47TH TER", "OWN_CITY": "CAPE CORAL", "OWN_STATE": "FL", "OWN_ZIP": "33904",
             "SITUS_ADDR": "302 SE 47TH TER", "SITUS_CITY": "CAPE CORAL", "SITUS_STATE": "FL", "SITUS_ZIP": "33904",
             "DOR_CODE": "01", "JV": 195000, "TV": 180000, "SALE_DATE": "01/05/2025",
             "SALE_PRICE": 215000, "YEAR_BUILT": 2003, "TOT_LVG_AR": 1450, "UNITS": 1},
            {"STRAP": "05-44-25-12-00008.0010", "OWN_NAME": "MARTINEZ ROBERTO",
             "OWN_ADDR1": "8877 DANIELS PKWY APT 204", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33912",
             "SITUS_ADDR": "8877 DANIELS PKWY APT 204", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33912",
             "DOR_CODE": "04", "JV": 165000, "TV": 150000, "SALE_DATE": "07/22/2021",
             "SALE_PRICE": 135000, "YEAR_BUILT": 2015, "TOT_LVG_AR": 950, "UNITS": 1},
            {"STRAP": "06-44-25-13-00009.0010", "OWN_NAME": "LEE COUNTY LAND TRUST 2019-A",
             "OWN_ADDR1": "C/O TRUSTEE SERVICES INC", "OWN_ADDR2": "100 MAIN ST", "OWN_CITY": "FORT LAUDERDALE",
             "OWN_STATE": "FL", "OWN_ZIP": "33301",
             "SITUS_ADDR": "2750 WINKLER AVE", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33916",
             "DOR_CODE": "03", "JV": 1800000, "TV": 1650000, "SALE_DATE": "04/10/2019",
             "SALE_PRICE": 1500000, "YEAR_BUILT": 2000, "TOT_LVG_AR": 15000, "UNITS": 24},
            {"STRAP": "06-44-25-13-00010.0010", "OWN_NAME": "WILSON ROBERT E",
             "OWN_ADDR1": "55 W MONROE ST APT 3200", "OWN_CITY": "CHICAGO", "OWN_STATE": "IL", "OWN_ZIP": "60603",
             "SITUS_ADDR": "1010 PONDELLA RD", "SITUS_CITY": "NORTH FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33903",
             "DOR_CODE": "01", "JV": 225000, "TV": 200000, "SALE_DATE": "12/01/2010",
             "SALE_PRICE": 89000, "YEAR_BUILT": 1982, "TOT_LVG_AR": 1350, "UNITS": 1},
            {"STRAP": "07-44-25-14-00011.0010", "OWN_NAME": "CHEN DAVID & CHEN LISA",
             "OWN_ADDR1": "1234 MCGREGOR BLVD", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33919",
             "SITUS_ADDR": "1234 MCGREGOR BLVD", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33919",
             "DOR_CODE": "01", "JV": 520000, "TV": 480000, "SALE_DATE": "05/15/2016",
             "SALE_PRICE": 385000, "YEAR_BUILT": 1975, "TOT_LVG_AR": 2800, "UNITS": 1},
            {"STRAP": "07-44-25-14-00012.0010", "OWN_NAME": "BROWN PATRICIA A ETAL",
             "OWN_ADDR1": "7700 COLLEGE PKWY", "OWN_CITY": "FORT MYERS", "OWN_STATE": "FL", "OWN_ZIP": "33907",
             "SITUS_ADDR": "7700 COLLEGE PKWY", "SITUS_CITY": "FORT MYERS", "SITUS_STATE": "FL", "SITUS_ZIP": "33907",
             "DOR_CODE": "11", "JV": 675000, "TV": 620000, "SALE_DATE": "09/30/2008",
             "SALE_PRICE": 550000, "YEAR_BUILT": 1988, "TOT_LVG_AR": 4200, "UNITS": 1},
            {"STRAP": "08-44-25-15-00013.0010", "OWN_NAME": "ADAMS JAMES M",
             "OWN_ADDR1": "445 BAYSHORE DR", "OWN_CITY": "FORT MYERS BEACH", "OWN_STATE": "FL", "OWN_ZIP": "33931",
             "SITUS_ADDR": "445 BAYSHORE DR", "SITUS_CITY": "FORT MYERS BEACH", "SITUS_STATE": "FL", "SITUS_ZIP": "33931",
             "DOR_CODE": "01", "JV": 890000, "TV": 810000, "SALE_DATE": "03/01/2017",
             "SALE_PRICE": 650000, "YEAR_BUILT": 2006, "TOT_LVG_AR": 2100, "UNITS": 1},
        ]
        return samples

    def fetch(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.file_path):
            return self._generate_sample_data()

        logger.info(f"Reading parcel CSV: {self.file_path}")
        records = []
        try:
            df = pd.read_csv(self.file_path, dtype=str, low_memory=False)
            records = df.to_dict("records")
            logger.info(f"Read {len(records)} records from CSV")
        except Exception as e:
            logger.error(f"Error reading CSV: {e}")
            self.errors.append(str(e))
        return records

    def transform(self, raw_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Transform raw assessor records into standardized format."""
        results = []
        cm = self.column_mapping

        for raw in raw_records:
            try:
                # Use column mapping or fall back to the raw key
                def get(key: str) -> Any:
                    mapped_col = cm.get(key, key)
                    return raw.get(mapped_col, raw.get(key))

                parcel_id = str(get("parcel_id") or "").strip()
                if not parcel_id:
                    continue

                dor_code = str(get("property_type") or "").strip()
                prop_type = classify_property_type(dor_code)

                # Determine absentee status
                site_addr = str(get("site_addr") or "").upper().strip()
                mail_addr = str(get("owner_addr1") or "").upper().strip()
                mail_city = str(get("owner_city") or "").upper().strip()
                site_city = str(get("site_city") or "").upper().strip()
                mail_state = str(get("owner_state") or "").upper().strip()
                site_state = str(get("site_state") or "").upper().strip()

                is_absentee = (
                    mail_addr != site_addr or
                    mail_city != site_city or
                    mail_state != site_state
                )

                sale_date = parse_sale_date(get("last_sale_date"))
                is_recent = False
                if sale_date:
                    days_since = (date.today() - sale_date).days
                    is_recent = days_since <= 365

                record = {
                    "parcel_id": parcel_id,
                    "owner_name": str(get("owner_name") or "").strip(),
                    "owner_addr1": str(get("owner_addr1") or "").strip(),
                    "owner_addr2": str(get("owner_addr2") or raw.get("OWN_ADDR2", "") or "").strip(),
                    "owner_city": str(get("owner_city") or "").strip(),
                    "owner_state": str(get("owner_state") or "").strip(),
                    "owner_zip": str(get("owner_zip") or "").strip(),
                    "site_addr": str(get("site_addr") or "").strip(),
                    "site_city": str(get("site_city") or "").strip(),
                    "site_state": str(get("site_state") or "").strip(),
                    "site_zip": str(get("site_zip") or "").strip(),
                    "property_type": prop_type,
                    "land_use_code": dor_code,
                    "assessed_value": safe_float(get("assessed_value")),
                    "taxable_value": safe_float(get("taxable_value")),
                    "last_sale_date": sale_date,
                    "last_sale_price": safe_float(get("last_sale_price")),
                    "year_built": safe_int(get("year_built")),
                    "total_sqft": safe_int(get("total_sqft")),
                    "units": safe_int(get("units")),
                    "is_absentee": is_absentee,
                    "is_recently_purchased": is_recent,
                    "is_entity": is_entity_name(str(get("owner_name") or "")),
                    "source": "lee_county_parcels",
                    "raw_data": raw,
                }
                results.append(record)
            except Exception as e:
                logger.warning(f"Error transforming record: {e}")
                self.errors.append(str(e))

        logger.info(f"Transformed {len(results)} parcel records")
        return results
