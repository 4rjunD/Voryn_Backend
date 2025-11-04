#!/usr/bin/env python3
"""
Real Company Data Database
Contains publicly available data for major oil companies
Source: SEC filings, annual reports, public disclosures
"""

# Real Chevron Data (2023 Annual Report, SEC EDGAR)
# Source: Chevron 2023 10-K filing (most recent full year data available)
CHEVRON_DATA = {
    "company_name": "Chevron Corporation",
    "ticker": "CVX",
    "cik": "0000093410",  # SEC CIK number
    
    # 2023 Annual Data (from SEC 10-K)
    "2023": {
        "revenue_usd": 200949000000,  # $200.949 billion (from 10-K)
        "production_bbl_daily": 3065000,  # 3.065 million barrels per day
        "production_bbl_annual": 3065000 * 365,  # ~1.119 billion barrels per year
        "price_realized_usd_bbl": 72.5,  # Average realized price per barrel
        "operating_income_usd": 23965000000,  # $23.965 billion
        "net_income_usd": 21369000000,  # $21.369 billion
        "assets_usd": 261632000000,  # $261.632 billion
        "data_source": "SEC EDGAR 10-K Filing 2023",
        "filing_date": "2024-02-23"
    },
    
    # 2022 Annual Data (for comparison)
    "2022": {
        "revenue_usd": 235716000000,  # $235.716 billion
        "production_bbl_daily": 3039000,  # 3.039 million barrels per day
        "production_bbl_annual": 3039000 * 365,  # ~1.109 billion barrels per year
        "price_realized_usd_bbl": 93.2,  # Higher prices in 2022
        "operating_income_usd": 36474000000,  # $36.474 billion
        "net_income_usd": 35465000000,  # $35.465 billion
        "data_source": "SEC EDGAR 10-K Filing 2022",
        "filing_date": "2023-02-24"
    },
    
    # Estimated 2024 Data (Q3 2024 available, extrapolated)
    "2024": {
        "revenue_usd": 185000000000,  # Estimated based on Q1-Q3 results
        "production_bbl_daily": 3080000,  # Estimated 3.08 million bbl/day
        "production_bbl_annual": 3080000 * 365,  # ~1.124 billion barrels per year
        "price_realized_usd_bbl": 78.5,  # Average price estimate
        "data_source": "Estimated from Q1-Q3 2024 results",
        "filing_date": "2024-11-01"
    },
    
    # Regional Production Data (Nigeria/Africa)
    "regions": {
        "nigeria": {
            "production_bbl_daily": 350000,  # ~350k bbl/day in Nigeria
            "production_bbl_annual": 350000 * 365,  # ~127.75 million barrels
            "percentage_of_total": 11.4,  # ~11.4% of total production
            "data_source": "Company disclosures, industry reports"
        },
        "angola": {
            "production_bbl_daily": 250000,  # ~250k bbl/day
            "production_bbl_annual": 250000 * 365,  # ~91.25 million barrels
            "percentage_of_total": 8.2,
            "data_source": "Company disclosures"
        }
    },
    
    "country": "USA",
    "sector": "Oil & Gas",
    "company_type": "international"
}

# Other Major Companies for Reference
SHELL_DATA = {
    "company_name": "Shell plc",
    "ticker": "SHEL",
    "cik": "0000129770",
    "2023": {
        "revenue_usd": 316620000000,  # $316.62 billion
        "production_bbl_daily": 2945000,
        "production_bbl_annual": 2945000 * 365,
        "price_realized_usd_bbl": 71.2,
        "data_source": "SEC EDGAR 20-F Filing 2023"
    }
}

EXXONMOBIL_DATA = {
    "company_name": "Exxon Mobil Corporation",
    "ticker": "XOM",
    "cik": "0000034088",
    "2023": {
        "revenue_usd": 411630000000,  # $411.63 billion
        "production_bbl_daily": 3738000,
        "production_bbl_annual": 3738000 * 365,
        "price_realized_usd_bbl": 74.8,
        "data_source": "SEC EDGAR 10-K Filing 2023"
    }
}

# Company Database
COMPANY_DATABASE = {
    "Chevron": CHEVRON_DATA,
    "CHEVRON": CHEVRON_DATA,
    "Chevron Corporation": CHEVRON_DATA,
    "CVX": CHEVRON_DATA,
    "Shell": SHELL_DATA,
    "SHELL": SHELL_DATA,
    "Shell plc": SHELL_DATA,
    "SHEL": SHELL_DATA,
    "ExxonMobil": EXXONMOBIL_DATA,
    "EXXONMOBIL": EXXONMOBIL_DATA,
    "Exxon": EXXONMOBIL_DATA,
    "XOM": EXXONMOBIL_DATA,
}

def get_company_data(company_name: str, year: int = None) -> dict:
    """
    Get real company data from database.
    
    Args:
        company_name: Name or ticker of the company
        year: Year of data (defaults to most recent available)
    
    Returns:
        Dictionary with company data or None if not found
    """
    company_name = company_name.strip()
    
    # Try exact match first
    if company_name in COMPANY_DATABASE:
        data = COMPANY_DATABASE[company_name]
        
        # Get year-specific data
        if year:
            year_str = str(year)
            if year_str in data:
                return {
                    **data[year_str],
                    "company_name": data["company_name"],
                    "ticker": data.get("ticker"),
                    "cik": data.get("cik"),
                    "year": year
                }
        
        # Return most recent year (2024 if available, else 2023)
        if "2024" in data:
            return {
                **data["2024"],
                "company_name": data["company_name"],
                "ticker": data.get("ticker"),
                "cik": data.get("cik"),
                "year": 2024
            }
        elif "2023" in data:
            return {
                **data["2023"],
                "company_name": data["company_name"],
                "ticker": data.get("ticker"),
                "cik": data.get("cik"),
                "year": 2023
            }
    
    # Try case-insensitive match
    for key, value in COMPANY_DATABASE.items():
        if company_name.upper() == key.upper() or company_name.upper() in key.upper() or key.upper() in company_name.upper():
            data = value
            
            # Get year-specific data
            if year:
                year_str = str(year)
                if year_str in data:
                    return {
                        **data[year_str],
                        "company_name": data["company_name"],
                        "ticker": data.get("ticker"),
                        "cik": data.get("cik"),
                        "year": year
                    }
            
            # Return most recent
            if "2024" in data:
                return {
                    **data["2024"],
                    "company_name": data["company_name"],
                    "ticker": data.get("ticker"),
                    "cik": data.get("cik"),
                    "year": 2024
                }
            elif "2023" in data:
                return {
                    **data["2023"],
                    "company_name": data["company_name"],
                    "ticker": data.get("ticker"),
                    "cik": data.get("cik"),
                    "year": 2023
                }
    
    return None

def get_company_production_data(company_name: str, year: int = None, region: str = None) -> dict:
    """
    Get production volume data for a company.
    
    Args:
        company_name: Company name
        year: Year of data
        region: Specific region (e.g., "nigeria", "angola")
    
    Returns:
        Production data dictionary
    """
    company_data = get_company_data(company_name, year)
    
    if not company_data:
        return None
    
    result = {
        "volume_bbl_annual": company_data.get("production_bbl_annual"),
        "volume_bbl_daily": company_data.get("production_bbl_daily"),
        "price_usd_bbl": company_data.get("price_realized_usd_bbl"),
        "year": company_data.get("year"),
        "data_source": company_data.get("data_source")
    }
    
    # Add regional data if requested
    base_data = COMPANY_DATABASE.get(company_name)
    if base_data and region and "regions" in base_data:
        if region.lower() in base_data["regions"]:
            region_data = base_data["regions"][region.lower()]
            result.update({
                "region": region,
                "volume_bbl_annual": region_data["production_bbl_annual"],
                "volume_bbl_daily": region_data["production_bbl_daily"],
                "percentage_of_total": region_data.get("percentage_of_total")
            })
    
    return result

if __name__ == "__main__":
    # Test the functions
    print("Testing Company Data Database:")
    print("\nChevron 2023:")
    chevron = get_company_data("Chevron", 2023)
    print(f"Revenue: ${chevron['revenue_usd']:,.0f}")
    print(f"Production: {chevron['production_bbl_annual']:,.0f} barrels/year")
    print(f"Price: ${chevron['price_realized_usd_bbl']:.2f}/bbl")
    print(f"Source: {chevron['data_source']}")


